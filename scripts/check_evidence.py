#!/usr/bin/env python3
"""Validate a local corpus: python3 scripts/check_evidence.py --config PATH."""
import argparse
from collections import Counter
import json
from pathlib import Path

from collect_evidence import before, clean, eligible, excerpt, local_paths, select, substantive, validate_scope


def check(root, config):
    expected, holdout = validate_scope(config)
    cache, raw = local_paths(root, config)
    manifest_path = cache / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    index = json.loads((root / config["metadata_index"]).read_text())
    assert manifest["account"] == config["account"] == index["account"]
    assert manifest["cutoff"] == config["cutoff"] == index["cutoff"]
    selected = select(index, config)
    cases = manifest["cases"]
    expected_by_id = {row["id"]: row for row in selected}
    assert len(cases) == len(expected_by_id) == config["sampleLimit"]
    assert len({row["id"].casefold() for row in cases}) == config["sampleLimit"]
    assert {row["id"] for row in cases} == set(expected_by_id)
    assert Counter(row["kind"] for row in cases) == expected
    assert manifest["sample_limit"] == config["sampleLimit"]
    cutoff = config["cutoff"]
    manifest_by_id = {row["id"]: row for row in cases}
    all_rows = []
    partitions = {}
    for partition, heldout in (("derivation", False), ("heldout", True)):
        path = cache / f"corpus/{partition}.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        all_rows.extend(rows)
        partitions[partition] = {row["id"] for row in rows}
        assert len(rows) == len(partitions[partition])
        assert Counter(row["kind"] for row in rows) == {
            kind: holdout if heldout else count - holdout for kind, count in expected.items()}
        for row in rows:
            selected_case = expected_by_id[row["id"]]
            assert all(row[key] == selected_case[key] for key in ("repository", "number", "kind", "holdout", "url"))
            directory = raw / row["repository"] / str(row["number"])
            pr = json.loads((directory / "pr.json").read_text())
            commits = json.loads((directory / "commits.json").read_text())
            assert pr["user"]["login"] == row["author"]
            assert len(commits) == pr["commits"] == len(row["commits"])
            assert commits[-1]["sha"] == pr["head"]["sha"]
            assert all(pr[key] == row[key] for key in ("created_at", "merged_at"))
            assert row["snapshot"]["updated_at"] == pr["updated_at"]
            for original, compact in zip(commits, row["commits"]):
                assert original["sha"] == compact["sha"]
                assert original["commit"]["author"]["date"] == compact["authored_at"]
                assert original["commit"]["committer"]["date"] == compact["committed_at"]
            assert row["snapshot"]["base_sha"] == pr["base"]["sha"]
            assert row["snapshot"]["head_sha"] == pr["head"]["sha"]
            if row["snapshot"]["immutable_comparison"]:
                compared = json.loads((directory / "historical-compare.json").read_text())
                assert len(compared["commits"]) == compared["total_commits"]
                assert len(compared["files"]) == pr["changed_files"] < 300
                for commit in [compared["base_commit"], *compared["commits"]]:
                    assert all(before(commit["commit"][role]["date"], cutoff) for role in ("author", "committer"))
            else:
                assert len(json.loads((directory / "files.json").read_text())) == pr["changed_files"]
            raw_sources = []
            if row["kind"] == "authored" and before(pr["updated_at"], cutoff):
                raw_sources.append(excerpt(pr, "pr-description", pr["updated_at"], config["account"]))
            for filename, kind, timestamp in (("reviews.json", "review", "submitted_at"),
                                               ("issuecomments.json", "issue-comment", "created_at"),
                                               ("inlinecomments.json", "inline-comment", "created_at")):
                discussion = json.loads((directory / filename).read_text())
                for source in discussion:
                    if eligible(source, timestamp, config["account"], cutoff):
                        raw_sources.append(excerpt(source, kind, source[timestamp], config["account"]))
            raw_sources = sorted((source for source in raw_sources if source is not None),
                                 key=lambda source: (source["date"], source["url"]))
            assert row["sources"] == raw_sources
            assert all(row[key] == manifest_by_id[row["id"]][key]
                       for key in ("repository", "number", "kind", "holdout", "author", "created_at", "merged_at"))
            assert row["holdout"] == heldout
            assert (row["author"].casefold() == config["account"].casefold()) == (row["kind"] == "authored")
            assert before(row["created_at"], cutoff) and before(row["merged_at"], cutoff)
            snapshot = row["snapshot"]
            assert before(snapshot["merged_at"], cutoff)
            assert before(snapshot["updated_at"], cutoff) or snapshot["immutable_comparison"]
            assert before(snapshot["code_date"], cutoff)
            assert snapshot["head_sha"] == row["commits"][-1]["sha"]
            for source in row["sources"]:
                assert before(source["date"], cutoff)
                assert source["author"].casefold() == config["account"].casefold()
                assert before(source.get("updated_at") or source["date"], cutoff)
                assert substantive(source["text"]) and clean(source["text"]) == source["text"]
                if snapshot["immutable_comparison"]:
                    assert source["kind"] != "pr-description"
            if row["kind"] == "review-led":
                assert any(source["kind"] in ("review", "inline-comment", "issue-comment")
                           for source in row["sources"])
            for commit in row["commits"]:
                assert before(commit["authored_at"], cutoff)
                assert before(commit["committed_at"], cutoff)
            benchmark = row.get("benchmark")
            if benchmark and benchmark["suitable"]:
                assert before(benchmark["commit_date"], cutoff)
                assert before(benchmark["review_date"], cutoff)
                assert benchmark["commit_date"] <= benchmark["review_date"]
                assert sum(len(item["patch_excerpt"]) for item in benchmark["snippets"]) <= 12000
    assert not partitions["derivation"] & partitions["heldout"]
    assert partitions["derivation"] | partitions["heldout"] == set(expected_by_id)
    assert len(all_rows) == config["sampleLimit"]
    assert not partitions["heldout"] & set(config.get("holdoutExcluded", []))
    return {"cases": len(all_rows), "counts": expected,
            "derivation": len(partitions["derivation"]), "heldout": len(partitions["heldout"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / args.config).read_text())
    print(json.dumps(check(root, config), indent=2))


if __name__ == "__main__":
    main()
