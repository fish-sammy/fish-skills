#!/usr/bin/env python3
"""Rank historical PR evidence into an ignored, explicit collection configuration.

Usage: python3 scripts/rank_prs.py --metadata-index PATH --prior-selection PATH
All account identities, rankings, and API responses remain in ignored cache paths.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import re
import subprocess
import threading

from collect_evidence import before, dump, eligible, instant, substantive


BEHAVIOR = re.compile(r"\b(?:fix|bug|error|fail\w*|panic|revert|validat\w*|secur\w*|auth\w*|race|state|recover\w*|retry|retries|timeout|overflow|underflow|signature|threshold|proof|nonce|replay|permission|invariant|atomic|consensus|sign\w*|transaction|transfer|withdraw\w*|deposit|mint|burn|escrow)\b", re.I)
INTERFACE = re.compile(r"\b(?:api|interface|schema|event|message|contract|query|handler|route|parameter|argument|serialization|encoding|decoding|migration|refactor|implement\w*|support|add|remove)\b", re.I)
MAINTENANCE = re.compile(r"^(?:(?:chore|build|ci|docs)(?:\([^)]*\))?:\s*)?(?:bump\b|release\b|version\b|update dependencies\b|format(?:ting)?\b|merge\b)", re.I)
NONCODE = re.compile(r"(?:^|/)(?:\.github|docs?|vendor|node_modules)(?:/|$)|(?:\.lock|\.md|\.mdx|\.txt|\.rst|\.json|\.ya?ml|\.toml|\.sum|\.mod|\.svg|\.png|\.jpg|\.snap)$|(?:^|/)(?:LICENSE|NOTICE|Makefile)$", re.I)
TEST = re.compile(r"(?:^|[/_.-])(?:tests?|spec|integration|e2e)(?:[/_.-]|$)|_test\.", re.I)
TOPICS = {
    "safety-errors": re.compile(r"\b(?:error|fail\w*|panic|validat\w*|secur\w*|auth\w*|race|overflow|replay|permission|invariant)\b", re.I),
    "state-settlement": re.compile(r"\b(?:state|transfer|withdraw\w*|deposit|mint|burn|escrow|settle\w*|transaction|nonce)\b", re.I),
    "protocol-signing": re.compile(r"\b(?:sign\w*|threshold|proof|consensus|keygen|key|validator)\b", re.I),
    "interface-design": INTERFACE,
}


def identity(row):
    return f"{row['repo']}#{row['number']}"


class Cache:
    def __init__(self, root):
        self.root = root
        self.lock = threading.Lock()
        self.hits = 0
        self.fetches = 0
        self.pages = 0
        self.remaining = json.loads(subprocess.run(
            ["gh", "api", "rate_limit"], check=True, text=True,
            capture_output=True, timeout=60).stdout)["resources"]["core"]["remaining"]

    def get(self, directory, name, endpoint, paginated=False):
        path = directory / name
        if path.exists():
            with self.lock:
                self.hits += 1
            return json.loads(path.read_text())
        with self.lock:
            if self.remaining - self.pages - self.fetches < 100:
                raise RuntimeError("REST budget reserve reached; rerun with cache after rate reset")
            self.fetches += 1
        command = ["gh", "api", endpoint]
        if paginated:
            command += ["--paginate", "--slurp"]
        result = subprocess.run(command, check=True, text=True, capture_output=True, timeout=180)
        value = json.loads(result.stdout)
        if paginated:
            if not isinstance(value, list) or not all(isinstance(page, list) for page in value):
                raise ValueError("Paginated endpoint did not return complete array pages")
            with self.lock:
                self.pages += max(0, len(value) - 1)
            value = [row for page in value for row in page]
        dump(path, value)
        return value


def weights_and_quotas(repositories, target):
    weights = {row["name"]: math.sqrt(1 + row["commits"]) for row in repositories}
    quotas = dict.fromkeys(weights, 0)
    total = sum(weights.values())
    for _ in range(target):
        choices = [name for name in weights if quotas[name] < 40]
        if not choices:
            raise ValueError("Repository cap cannot accommodate requested role count")
        best = max(choices, key=lambda name: weights[name] * target / total - quotas[name])
        quotas[best] += 1
    return weights, quotas


def metadata_priority(row):
    title = row["title"]
    return (4 * bool(BEHAVIOR.search(title)) + 2 * bool(INTERFACE.search(title))
            - 4 * bool(MAINTENANCE.search(title)) + min(row.get("comments", 0), 5))


def candidate_order(rows):
    # Round-robin years avoids spending the bounded fetch pool on only one era.
    years = {}
    for row in rows:
        years.setdefault(row["created_at"][:4], []).append(row)
    for group in years.values():
        group.sort(key=lambda row: (-metadata_priority(row), identity(row)))
    ordered = []
    while any(years.values()):
        for year in sorted(years):
            if years[year]:
                ordered.append(years[year].pop(0))
    return ordered


def inspect(row, account, cutoff, cache):
    repo, number = row["repo"], row["number"]
    result = {"id": identity(row), "repository": repo, "number": number,
              "kind": "authored" if row["author"].casefold() == account.casefold() else "review-led"}
    directory = cache.root / repo / str(number)
    endpoint = f"repos/{repo}/pulls/{number}"
    pr = cache.get(directory, "pr.json", endpoint)
    author = pr["user"]["login"]
    if (author.casefold() == account.casefold()) != (result["kind"] == "authored"):
        return {**result, "rejection": "indexed/API author mismatch"}
    if pr["user"].get("type") == "Bot" or author.endswith("[bot]"):
        return {**result, "rejection": "bot author"}
    if not all(before(pr.get(field), cutoff) for field in ("created_at", "merged_at")):
        return {**result, "rejection": "not merged before cutoff"}
    if pr["changed_files"] > 300:
        return {**result, "rejection": "historical snapshot scope: raw diff exceeds REST 300-file cap"}
    feedback = []
    for name, url, timestamp, kind in (
        ("reviews.json", endpoint + "/reviews?per_page=100", "submitted_at", "review"),
        ("issuecomments.json", f"repos/{repo}/issues/{number}/comments?per_page=100", "created_at", "issue-comment"),
        ("inlinecomments.json", endpoint + "/comments?per_page=100", "created_at", "inline-comment"),
    ):
        rows = cache.get(directory, name, url, True)
        expected = pr.get({"issue-comment": "comments", "inline-comment": "review_comments"}.get(kind, ""))
        if expected is not None and len(rows) != expected:
            return {**result, "rejection": "incomplete discussion list"}
        feedback.extend({"kind": kind, "date": item[timestamp], "characters": len(item["body"]),
                         "url": item.get("html_url"), "commit_id": item.get("original_commit_id") or item.get("commit_id")}
                        for item in rows if eligible(item, timestamp, account, cutoff) and substantive(item.get("body")))
    if result["kind"] == "review-led" and not feedback:
        return {**result, "rejection": "no substantive dated account feedback"}
    commits = cache.get(directory, "commits.json", endpoint + "/commits?per_page=100", True)
    if len(commits) != pr["commits"] or not commits or commits[-1]["sha"] != pr["head"]["sha"]:
        return {**result, "rejection": "incomplete commit list or mismatched head"}
    if any(not before(c["commit"][role]["date"], cutoff) for c in commits for role in ("author", "committer")):
        return {**result, "rejection": "post-cutoff code commit"}
    immutable = not before(pr["updated_at"], cutoff)
    if immutable:
        comparison = cache.get(directory, "historical-compare.json", f"repos/{repo}/compare/{pr['base']['sha']}...{pr['head']['sha']}")
        compared_commits = [comparison["base_commit"], *comparison["commits"]]
        if (len(comparison.get("files", [])) >= 300
                or comparison["total_commits"] != len(comparison["commits"])
                or any(not before(c["commit"][role]["date"], cutoff) for c in compared_commits for role in ("author", "committer"))):
            return {**result, "rejection": "truncated or post-cutoff immutable comparison"}
        files = comparison.get("files", [])
    else:
        files = cache.get(directory, "files.json", endpoint + "/files?per_page=100", True)
    if len(files) != pr["changed_files"]:
        return {**result, "rejection": "truncated changed-file API"}
    code = [item for item in files if not NONCODE.search(item["filename"])]
    if not code:
        return {**result, "rejection": "no implementation files; documentation/configuration/maintenance only"}
    subject = commits[0]["commit"]["message"].splitlines()[0] if immutable else pr["title"]
    description = bool(result["kind"] == "authored" and not immutable and substantive(pr.get("body")))
    behavior = bool(BEHAVIOR.search(subject))
    interface = bool(INTERFACE.search(subject))
    tests = any(TEST.search(item["filename"]) for item in files)
    if MAINTENANCE.search(subject) and not behavior and not interface:
        return {**result, "rejection": "maintenance-only historical subject"}
    components = {"substantive_feedback": 6 * min(len(feedback), 4),
                  "dated_authored_explanation": 10 * description,
                  "behavioral_change": 10 * behavior, "interface_change": 5 * interface,
                  "tests_changed": 6 * tests, "implementation_changed": 6}
    topic = next((name for name, pattern in TOPICS.items() if pattern.search(subject)), "implementation")
    return {**result, "score": sum(components.values()), "components": components,
            "subject": subject, "topic": topic, "merged_at": pr["merged_at"],
            "year": pr["merged_at"][:4], "feedback": feedback,
            "feedback_count": len(feedback), "authored_explanation": description,
            "code_files": len(code), "test_files": sum(bool(TEST.search(item["filename"])) for item in files),
            "snapshot": "immutable comparison" if immutable else "pre-cutoff PR metadata"}


def choose(rows, count):
    selected, topics, years = [], Counter(), Counter()
    remaining = list(rows)
    while remaining and len(selected) < count:
        row = min(remaining, key=lambda item: (
            -(item["score"] + 4 / (1 + topics[item["topic"]]) + 4 / (1 + years[item["year"]])), item["id"]))
        selected.append(row)
        topics[row["topic"]] += 1
        years[row["year"]] += 1
        remaining.remove(row)
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata-index", type=Path, required=True)
    parser.add_argument("--prior-selection", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(".cache/evidence-expanded/config.json"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    resolve = lambda path: (path if path.is_absolute() else root / path).resolve()
    output = resolve(args.output)
    index = json.loads(resolve(args.metadata_index).read_text())
    prior = json.loads(resolve(args.prior_selection).read_text())
    if not output.parent.is_relative_to(root / ".cache"):
        raise ValueError("Private output must stay under repository .cache")
    private = root / ".cache"
    private.mkdir(mode=0o700, exist_ok=True)
    private.chmod(0o700)
    account, cutoff = index["account"], index["cutoff"]
    if instant(cutoff) > instant("2026-01-01T00:00:00Z"):
        raise ValueError("Historical cutoff cannot be later than the approved boundary")
    repositories = index["repositories"]
    if len({row["name"] for row in repositories}) != len(repositories):
        raise ValueError("Repository ranking contains duplicates")
    for repository in repositories:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository["name"]):
            raise ValueError("Invalid repository name")
    weights, initial = weights_and_quotas(repositories, 100)
    indexed = {(row["repo"], row["number"]): row for search in index["searches"]
               for row in search["items"] if row.get("isPr") and row["repo"] in weights}
    if any(type(row["number"]) is not int or row["number"] < 1 for row in indexed.values()):
        raise ValueError("PR numbers must be positive integers")
    pools = {}
    for kind in ("authored", "review-led"):
        for repo in weights:
            pools[kind, repo] = candidate_order([row for row in indexed.values()
                if row["repo"] == repo and (row["author"].casefold() == account.casefold()) == (kind == "authored")
                and before(row["created_at"], cutoff)])
    cache = Cache(root / ".cache/evidence/raw")
    report = {"policy": {"repo_weight": "sqrt(1 + indexed authored commits)", "per_role_cap": 40,
              "initial_quota": "largest deficit from weighted ideal; stable repository-order ties",
              "reallocation": "remaining eligible repositories in ranked order",
              "candidate_budget": "initial max(8, 3*quota) per repository/role, then expand on shortfall",
              "diversity": "up to four points each for underrepresented topics and merge years",
              "interpretation": "feedback is a quality signal, not automatically a personal preference",
              "limitations": "lexical ranking; bounded candidate screening, not a claim of globally best PRs"},
              "weights": weights, "initial_quotas": initial, "candidates": []}
    eligible_rows = {key: [] for key in pools}
    examined = Counter()
    quotas = {}
    with ThreadPoolExecutor(max_workers=4) as executor:
        def fetch(key, needed, initial_pass=False):
            pool = pools[key]
            while pool and (initial_pass or len(eligible_rows[key]) < needed):
                size = max(8, 3 * needed) if initial_pass else max(4, 2 * (needed - len(eligible_rows[key])))
                batch, pools[key] = pool[:size], pool[size:]
                pool = pools[key]
                outcomes = list(executor.map(lambda row: inspect(row, account, cutoff, cache), batch))
                report["candidates"].extend(outcomes)
                examined[key] += len(outcomes)
                eligible_rows[key].extend(row for row in outcomes if "rejection" not in row)
                if initial_pass:
                    break
        for kind in ("authored", "review-led"):
            quotas[kind] = {}
            for repo in weights:
                key = kind, repo
                if initial[repo]:
                    fetch(key, initial[repo], True)
                    fetch(key, initial[repo])
                quotas[kind][repo] = min(initial[repo], len(eligible_rows[key]))
            shortfall = 100 - sum(quotas[kind].values())
            for repo in weights:
                if not shortfall:
                    break
                key = kind, repo
                target = min(40, quotas[kind][repo] + shortfall)
                fetch(key, target)
                added = min(target, len(eligible_rows[key])) - quotas[kind][repo]
                quotas[kind][repo] += added
                shortfall -= added
            report.setdefault("shortfalls", {})[kind] = shortfall
    selected = [row for kind in quotas for repo in weights
                for row in choose(eligible_rows[kind, repo], quotas[kind][repo])]
    report.update({"allocations": quotas, "examined": {f"{kind}:{repo}": count for (kind, repo), count in examined.items()},
                   "unexamined": {f"{kind}:{repo}": len(pool) for (kind, repo), pool in pools.items()},
                   "selected": selected, "counts": dict(Counter(row["kind"] for row in selected)),
                   "quality_distribution": {kind: {"scores": dict(Counter(row["score"] for row in selected if row["kind"] == kind)),
                       "topics": dict(Counter(row["topic"] for row in selected if row["kind"] == kind)),
                       "years": dict(Counter(row["year"] for row in selected if row["kind"] == kind)),
                       "with_feedback": sum(row["feedback_count"] > 0 for row in selected if row["kind"] == kind),
                       "with_tests": sum(row["test_files"] > 0 for row in selected if row["kind"] == kind),
                       "with_authored_explanation": sum(row["authored_explanation"] for row in selected if row["kind"] == kind)} for kind in quotas},
                   "api": {"cache_hits": cache.hits, "fetch_commands": cache.fetches,
                           "additional_pages": cache.pages, "initial_core_remaining": cache.remaining}})
    dump(output.parent / "candidate-ranking.json", report)
    if any(report["shortfalls"].values()):
        raise ValueError(f"Quality eligibility shortfall; exhausted remaining candidates: {report['shortfalls']}")
    if len(selected) != 200 or len({row["id"] for row in selected}) != 200:
        raise ValueError("Selection must contain exactly 200 distinct whole PRs")
    scope = {"account": account, "cutoff": cutoff, "sampleLimit": 200,
             "expectedCounts": {"authored": 100, "review-led": 100}, "holdoutPerKind": 10,
             "holdoutExcluded": sorted(row["id"] for row in prior),
             "metadata_index": str(resolve(args.metadata_index).relative_to(root)),
             "cacheDir": str(output.parent.relative_to(root)), "rawCacheDir": ".cache/evidence/raw",
             "cases": [{key: row[key] for key in ("repository", "number", "kind", "score", "components", "topic")} for row in selected]}
    if len(scope["holdoutExcluded"]) != 20 or len(set(scope["holdoutExcluded"])) != 20:
        raise ValueError("Prior selection must contain exactly twenty distinct holdout exclusions")
    dump(output, scope)
    print(json.dumps({key: report[key] for key in ("counts", "allocations", "quality_distribution", "api", "shortfalls")}, indent=2))


if __name__ == "__main__":
    main()
