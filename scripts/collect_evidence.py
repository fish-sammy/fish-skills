#!/usr/bin/env python3
"""Collect a configured, bounded PR evidence sample using stdlib and authenticated gh.

Usage: python3 scripts/collect_evidence.py --config PATH
All responses, manifests and corpora stay in configured ignored cache directories.
Unsafe cases fail explicitly; replacements require a new selector configuration.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import threading
import unicodedata


KINDS = ("authored", "review-led")
MAX_SAMPLE = 200
TRIVIAL = re.compile(r"^(?:(?:lgtm|approv(?:e|ed)|thanks?|thank you|looks good(?: to me)?|nice|done|ok(?:ay)?|great|ship it)[\s,.!;:+-]*)+$", re.I)
API_COUNTS = Counter()
API_LOCK = threading.Lock()
SECRET = re.compile(r"(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]+|-----BEGIN [^-]*PRIVATE KEY-----[\s\S]*?-----END [^-]*PRIVATE KEY-----|\b(?:sk|AKIA)[-_A-Za-z0-9]{20,})")


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    temporary.replace(path)


def instant(value):
    date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if date.tzinfo is None:
        raise ValueError("Evidence timestamps must include a timezone")
    return date


def before(value, cutoff):
    return bool(value) and instant(value) < instant(cutoff)


def substantive(text):
    text = re.sub(r"<!--[\s\S]*?-->", "", text or "")
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if re.match(r"^(?:/[\w-]+(?:\s|$)|(?:@[A-Za-z0-9_-]+|bors)\s+(?:merge|retest|rerun|rebase|retry|bors|dependabot|r[+-])(?:\s|$))", line, re.I):
            continue
        line = re.sub(r"^(?:#{1,6}\s+|[-*]\s*\[[ xX]\]\s*)", "", line).strip()
        if not line or re.fullmatch(r"(?:summary|description|test(?:ing|s| plan)?|checklist|documentation|n/a|none|todo|what changed|why|how tested)[:. ]*", line, re.I):
            continue
        lines.append(line)
    text = re.sub(r":[A-Za-z0-9_+-]+:", "", " ".join(lines))
    text = "".join(char for char in text if not unicodedata.category(char).startswith(("S", "M")))
    text = re.sub(r"https?://\S+|@[A-Za-z0-9_-]+", "", text)
    text = text.strip(" \t\r\n.,!;:+-")
    return bool(re.search(r"[A-Za-z0-9]", text)) and not TRIVIAL.fullmatch(text)


def validate_scope(scope):
    cap = scope["sampleLimit"]
    expected = scope["expectedCounts"]
    holdout = scope["holdoutPerKind"]
    if type(cap) is not int or not 1 <= cap <= MAX_SAMPLE:
        raise ValueError(f"sampleLimit must be between 1 and {MAX_SAMPLE}")
    if (set(expected) != set(KINDS)
            or any(type(n) is not int or n < 1 for n in expected.values())
            or sum(expected.values()) != cap or len(scope["cases"]) != cap):
        raise ValueError("Configured cases and expected role counts must equal sampleLimit")
    if type(holdout) is not int or holdout < 0 or any(holdout >= n for n in expected.values()):
        raise ValueError("holdoutPerKind must leave derivation cases in every role")
    if instant(scope["cutoff"]) > instant("2026-01-01T00:00:00Z"):
        raise ValueError("Evidence cutoff cannot extend into 2026")
    if not isinstance(scope.get("holdoutExcluded", []), list):
        raise ValueError("holdoutExcluded must list whole PR identities")
    return expected, holdout


def local_paths(root, scope):
    cache = (root / scope["cacheDir"]).resolve()
    raw = (root / scope.get("rawCacheDir", str(cache / "raw"))).resolve()
    private = (root / ".cache").resolve()
    if not cache.is_relative_to(private) or not raw.is_relative_to(private):
        raise ValueError("Evidence cache paths must remain inside ignored .cache")
    return cache, raw


def gh(cache, name, endpoint, paginated=False, diff=False):
    path = cache / name
    with API_LOCK:
        API_COUNTS["cached" if path.exists() else "fetch_attempts"] += 1
    if path.exists():
        return path.read_text() if diff else json.loads(path.read_text())
    command = ["gh", "api", endpoint]
    if paginated:
        command += ["--paginate", "--slurp"]
    if diff:
        command += ["--header", "Accept: application/vnd.github.diff"]
    result = subprocess.run(command, check=True, text=True, capture_output=True, timeout=180)
    with API_LOCK:
        API_COUNTS["fetched"] += 1
    if diff:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(result.stdout)
        return result.stdout
    value = json.loads(result.stdout)
    if paginated:
        if not isinstance(value, list) or any(not isinstance(page, list) for page in value):
            raise ValueError(f"Unexpected pagination response for {endpoint}")
        value = [row for page in value for row in page]
    dump(path, value)
    return value


def eligible(row, timestamp, account, cutoff):
    date = row.get(timestamp)
    user = row.get("user") or {}
    return (user.get("login", "").casefold() == account.casefold()
            and user.get("type") != "Bot" and not user.get("login", "").endswith("[bot]")
            and before(date, cutoff) and before(row.get("updated_at") or date, cutoff))


def clean(text):
    text = SECRET.sub("[REDACTED]", text or "")
    return re.sub(r"https?://[^\s<>]*[?][^\s<>]*", "[URL query redacted]", text)


def split_cases(cases, holdout_per_kind, excluded=()):
    # Exclude previously inspected PRs before deterministic whole-PR assignment.
    heldout = set()
    excluded = set(excluded)
    for kind in KINDS:
        keys = [row["id"] for row in cases if row["kind"] == kind and row["id"] not in excluded]
        if len(keys) < holdout_per_kind:
            raise ValueError(f"Insufficient fresh {kind} cases for configured holdout")
        heldout.update(sorted(keys, key=lambda key: hashlib.sha256(key.encode()).hexdigest())[:holdout_per_kind])
    return [{**row, "holdout": row["id"] in heldout} for row in cases]


def select(index, scope):
    expected, holdout = validate_scope(scope)
    indexed = {(row["repo"], row["number"]): row
               for search in index["searches"] for row in search["items"] if row.get("isPr")}
    selected = []
    for candidate in scope["cases"]:
        repo, number, kind = candidate["repository"], candidate["number"], candidate["kind"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or type(number) is not int or number < 1:
            raise ValueError("Invalid repository or PR identity in local configuration")
        if kind not in KINDS:
            raise ValueError("Contribution kind must be authored or review-led")
        row = indexed.get((repo, number))
        if row is None:
            raise ValueError(f"Candidate absent from metadata index: {repo}#{number}")
        if not before(row["created_at"], scope["cutoff"]):
            raise ValueError(f"Post-cutoff candidate: {repo}#{number}")
        if (row["author"].casefold() == scope["account"].casefold()) != (kind == "authored"):
            raise ValueError(f"Incorrect contribution attribution: {repo}#{number}")
        if row["author"].endswith("[bot]"):
            raise ValueError(f"Bot candidate: {repo}#{number}")
        selected.append({"id": f"{repo}#{number}", "repository": repo, "number": number,
                         "kind": kind, "url": row["url"]})
    if len({row["id"].casefold() for row in selected}) != len(selected):
        raise ValueError("Selected cases must be distinct whole PRs")
    if Counter(row["kind"] for row in selected) != expected:
        raise ValueError("Selected contribution role counts differ from expectedCounts")
    if any(count > 40 for count in Counter((row["repository"].casefold(), row["kind"]) for row in selected).values()):
        raise ValueError("Expanded sample exceeds forty PRs per repository and role")
    return split_cases(selected, holdout, scope.get("holdoutExcluded", []))


def excerpt(row, kind, date, account):
    body = clean(row.get("body", "")).strip()
    if not substantive(body):
        return None
    # Tiny text excerpts preserve attribution, source, and explicit truncation.
    limit = 1200 if kind == "pr-description" else 800
    return {"kind": kind, "url": row["html_url"], "date": date,
            "updated_at": row.get("updated_at", date), "author": account,
            "text": body[:limit], "truncated": len(body) > limit,
            **({"path": row["path"]} if row.get("path") else {}),
            **({"commit_id": row.get("original_commit_id") or row["commit_id"]} if row.get("commit_id") else {})}


def review_input(case, pr, sources, directory, cutoff):
    if not case["holdout"] or case["kind"] != "review-led":
        return None
    dated = [row for row in sources if row["kind"] in ("review", "inline-comment") and row.get("commit_id")]
    if not dated:
        return {"suitable": False, "reason": "No dated substantive review with a commit identity"}
    first = dated[0]
    sha = first["commit_id"]
    repo = case["repository"]
    commit = gh(directory, "review-commit.json", f"repos/{repo}/commits/{sha}")
    if any(not before(commit["commit"][role]["date"], cutoff) or instant(commit["commit"][role]["date"]) > instant(first["date"]) for role in ("author", "committer")):
        return {"suitable": False, "reason": "Review commit is not a pre-review, pre-cutoff snapshot"}
    comparison = f"repos/{repo}/compare/{pr['base']['sha']}...{sha}"
    compared = gh(directory, "review-compare.json", comparison)
    patch = gh(directory, "review-compare.diff", comparison, diff=True)
    if (len(compared.get("commits", [])) != compared.get("total_commits")
            or len(compared.get("files", [])) >= 300):
        return {"suitable": False, "reason": "Comparison API pagination or changed-file cap prevents a complete snapshot"}
    if not compared.get("files") or not patch.startswith("diff --git "):
        return {"suitable": False, "reason": "No clean review-time comparison available"}
    if any(not before(c["commit"][role]["date"], cutoff) for c in [compared["base_commit"], *compared["commits"]] for role in ("author", "committer")):
        return {"suitable": False, "reason": "Comparison contains post-cutoff commits"}
    # Inputs contain code only; answers and review URLs stay in sealed corpus.
    files = [row for row in compared["files"] if row.get("patch") and not row["filename"].endswith((".lock", ".md"))]
    budget = 12000
    snippets = []
    for row in files[:3]:
        text = clean(row["patch"])[:min(5000, budget)]
        if not text:
            break
        snippets.append({"path": row["filename"], "patch_excerpt": text,
                         "truncated": len(row["patch"]) > len(text)})
        budget -= len(text)
    payload = {"suitable": bool(snippets), "basis": "PR base compared to commit attached to first substantive account review",
               "commit_sha": sha, "commit_date": commit["commit"]["committer"]["date"],
               "review_date": first["date"], "snippets": snippets,
               "limitation": "Partial diff excerpts omit surrounding code; cannot prove review findings are observable"}
    dump(directory / "benchmark-input.json", payload)
    return payload


def collect(case, scope, cache):
    repo, number = case["repository"], case["number"]
    raw = Path(scope["rawCacheDir"]) if scope.get("rawCacheDir") else cache / "raw"
    directory = raw / repo / str(number)
    endpoint = f"repos/{repo}/pulls/{number}"
    pr = gh(directory, "pr.json", endpoint)
    cutoff, account = scope["cutoff"], scope["account"]
    # A pre-cutoff creation date does not establish a historical diff snapshot.
    if not pr.get("merged_at") or any(not before(pr[field], cutoff) for field in ("created_at", "merged_at")):
        raise ValueError(f"No safe pre-cutoff merged snapshot for {case['id']}; no replacement fetched")
    if (pr["user"]["login"].casefold() == account.casefold()) != (case["kind"] == "authored"):
        raise ValueError(f"API author differs from indexed attribution: {case['id']}")
    commits = gh(directory, "commits.json", endpoint + "/commits?per_page=100", paginated=True)
    if len(commits) != pr["commits"] or not commits or commits[-1]["sha"] != pr["head"]["sha"]:
        raise ValueError(f"Incomplete historical commit list: {case['id']}")
    for commit in commits:
        if any(not before(commit["commit"][role]["date"], cutoff) for role in ("author", "committer")):
            raise ValueError(f"Post-cutoff commit: {case['id']}")
    reviews = gh(directory, "reviews.json", endpoint + "/reviews?per_page=100", paginated=True)
    comments = gh(directory, "issuecomments.json", f"repos/{repo}/issues/{number}/comments?per_page=100", paginated=True)
    inline = gh(directory, "inlinecomments.json", endpoint + "/comments?per_page=100", paginated=True)
    if (("comments" in pr and len(comments) != pr["comments"])
            or ("review_comments" in pr and len(inline) != pr["review_comments"])):
        raise ValueError(f"Incomplete paginated discussion: {case['id']}")
    immutable = not before(pr["updated_at"], cutoff)
    if immutable:
        comparison = f"repos/{repo}/compare/{pr['base']['sha']}...{pr['head']['sha']}"
        compared = gh(directory, "historical-compare.json", comparison)
        if len(compared.get("commits", [])) != compared.get("total_commits") or len(compared.get("files", [])) >= 300:
            raise ValueError(f"Incomplete historical comparison or API file cap: {case['id']}")
        historical_commits = [compared["base_commit"], *compared["commits"]]
        if any(not before(c["commit"][role]["date"], cutoff) for c in historical_commits for role in ("author", "committer")):
            raise ValueError(f"Cannot establish historical comparison: {case['id']}")
        files = compared.get("files", [])
        diff = gh(directory, "historical-compare.diff", comparison, diff=True)
    else:
        files = gh(directory, "files.json", endpoint + "/files?per_page=100", paginated=True)
        diff = gh(directory, "changes.diff", endpoint, diff=True)
    if len(files) != pr["changed_files"]:
        raise ValueError(f"Incomplete changed-file list: {case['id']}")
    if not diff.startswith("diff --git "):
        raise ValueError(f"Missing PR diff: {case['id']}")
    sources = []
    if case["kind"] == "authored" and not immutable:
        source = excerpt(pr, "pr-description", pr["updated_at"], account)
        if source:
            sources.append(source)
    for rows, kind, timestamp in ((reviews, "review", "submitted_at"),
                                  (comments, "issue-comment", "created_at"),
                                  (inline, "inline-comment", "created_at")):
        for row in rows:
            if eligible(row, timestamp, account, cutoff):
                source = excerpt(row, kind, row[timestamp], account)
                if source:
                    sources.append(source)
    sources.sort(key=lambda row: (row["date"], row["url"]))
    if case["kind"] == "review-led" and not sources:
        raise ValueError(f"No substantive pre-cutoff account feedback for {case['id']}; approval-only or edited feedback cannot count")
    benchmark = review_input(case, pr, sources, directory, cutoff)
    gaps = []
    if any(row["kind"] == "review" for row in sources):
        gaps.append("Review API has no historical edit timestamp; submitted date cannot prove body existed unchanged before cutoff")
    if not sources:
        gaps.append("No substantive account rationale; implementation evidence only")
    if immutable:
        gaps.append("Mutable PR title/description discarded; historical commit subject and immutable comparison used")
    title = commits[0]["commit"]["message"].splitlines()[0] if immutable else pr["title"]
    summaries = []
    for file in files:
        # Structure only: no source statements, file contents, or patch bodies.
        patch = file.get("patch", "")
        symbols = sorted(set(re.findall(r"(?:\b(?:fn|func|function|class|struct|enum)\s+)([A-Za-z_][A-Za-z_0-9]*)", patch)))[:12]
        summaries.append({"path": file["filename"], "status": file["status"],
                          "additions": file["additions"], "deletions": file["deletions"],
                          "symbols": symbols, "patch_available": "patch" in file})
    return {**case, "title": clean(title), "author": pr["user"]["login"],
            "created_at": pr["created_at"], "merged_at": pr["merged_at"],
            "snapshot": {"head_sha": pr["head"]["sha"], "base_sha": pr["base"]["sha"],
                         "merged_at": pr["merged_at"], "updated_at": pr["updated_at"],
                         "immutable_comparison": immutable,
                         "code_date": commits[-1]["commit"]["committer"]["date"],
                         "basis": "Immutable base...head comparison and pre-cutoff commits" if immutable else "PR merged and last updated before cutoff; every PR commit dated before cutoff"},
            "implementation_attribution": "authored PR, not proof of sole line authorship" if case["kind"] == "authored" else "team implementation; only configured account review/comment text attributable to user",
            "historical_code_summary": {"subject": clean(title), "basis": "historical PR changed-file metadata and declaration names, not current HEAD", "files": summaries},
            "commits": [{"url": c["html_url"], "sha": c["sha"],
                         "author": (c.get("author") or {}).get("login"),
                         "committer": (c.get("committer") or {}).get("login"),
                         "authored_at": c["commit"]["author"]["date"],
                         "committed_at": c["commit"]["committer"]["date"]} for c in commits],
            "sources": sources, "gaps": gaps, "benchmark": benchmark}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="Ignored local selection and scope")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    scope = json.loads((root / args.config).read_text())
    index = json.loads((root / scope["metadata_index"]).read_text())
    if index["cutoff"] != scope["cutoff"] or index["account"] != scope["account"]:
        raise ValueError("Metadata index does not match approved scope")
    cache, raw = local_paths(root, scope)
    scope = {**scope, "rawCacheDir": str(raw)}
    selected = select(index, scope)
    started = datetime.now(timezone.utc).isoformat()
    private = root / ".cache"
    private.mkdir(mode=0o700, exist_ok=True)
    private.chmod(0o700)
    cache.mkdir(parents=True, exist_ok=True)
    cache.chmod(0o700)
    raw.mkdir(parents=True, exist_ok=True)
    raw.chmod(0o700)
    # Persist the holdout split before reading substantive evidence.
    dump(cache / "selection.json", selected)
    corpus, rejected = [], []
    def collect_one(case):
        try:
            return collect(case, scope, cache), None
        except (ValueError, KeyError, subprocess.SubprocessError) as error:
            detail = clean(getattr(error, "stderr", "") or "").strip()
            return None, {"id": case["id"], "kind": case["kind"],
                          "reason": str(error), **({"api_error": detail} if detail else {})}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for row, rejection in pool.map(collect_one, selected):
            if rejection:
                rejected.append(rejection)
            else:
                corpus.append(row)
    receipt = {"started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
               "api_responses": dict(API_COUNTS), "selected": len(selected),
               "accepted": len(corpus), "rejected": rejected,
               "api_counter_basis": "Response cache reads and gh command attempts/successes; paginated commands can make multiple HTTP requests"}
    dump(cache / "runtime.json", receipt)
    dump(cache / "rejects.json", rejected)
    if rejected:
        print(json.dumps(receipt, indent=2))
        raise SystemExit("Collection rejected cases; selector must review exact rejects before replacement")
    for partition, heldout in (("derivation", False), ("heldout", True)):
        path = cache / f"corpus/{partition}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".jsonl.tmp")
        temporary.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in corpus if row["holdout"] == heldout))
        temporary.replace(path)
    expected, holdout = validate_scope(scope)
    manifest = {"account": scope["account"], "cutoff": scope["cutoff"],
                "sample_limit": scope["sampleLimit"], "expected_counts": expected,
                "holdout_per_kind": holdout, "runtime": receipt,
                "selection": "Explicit configured cases; unsafe candidates fail without automatic replacement",
                "split": "SHA256 whole-PR identity; configured fresh holdouts per role, assigned before content fetch",
                "limitations": ["Curated sample, not exhaustive or statistically representative",
                                "Review API exposes submitted_at but no complete historical body edit versions",
                                "Issue and inline comments edited at or after cutoff are excluded",
                                "Authored PRs may contain team commits; commit identities retained locally",
                                "Structural summaries establish scope, not behavioral correctness",
                                "Compare API caps changed files at 300; incomplete snapshots fail"],
                "cases": [{key: row[key] for key in ("id", "repository", "number", "kind", "url", "title", "author", "created_at", "merged_at", "holdout", "gaps")} for row in corpus]}
    dump(cache / "manifest.json", manifest)
    print(json.dumps({**receipt, "counts": dict(Counter(row["kind"] for row in corpus)),
                      "derivation": sum(not row["holdout"] for row in corpus),
                      "heldout": sum(row["holdout"] for row in corpus),
                      "corpus": str(cache / "corpus")}, indent=2))


if __name__ == "__main__":
    main()
