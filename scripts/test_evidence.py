#!/usr/bin/env python3
"""Offline behavioral tests; run explicitly after integration."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from collect_evidence import collect, eligible, select, substantive


ACCOUNT = "researcher"
CUTOFF = "2026-01-01T00:00:00Z"
BEFORE = "2025-12-31T23:59:59Z"


def selection_fixture():
    cases = [{"repository": "example/project", "number": n,
              "kind": "authored" if n <= 3 else "review-led"} for n in range(1, 7)]
    index = {"account": ACCOUNT, "cutoff": CUTOFF, "searches": [{"items": [
        {"repo": c["repository"], "number": c["number"], "isPr": True,
         "created_at": BEFORE, "title": "Fix version parser error handling",
         "author": ACCOUNT if c["kind"] == "authored" else "teammate",
         "url": f"https://example.invalid/pull/{c['number']}"} for c in cases]}]}
    scope = {"account": ACCOUNT, "cutoff": CUTOFF, "sampleLimit": 6,
             "expectedCounts": {"authored": 3, "review-led": 3},
             "holdoutPerKind": 1, "holdoutExcluded": [], "cases": cases}
    return index, scope


def collection_fixture(kind="review-led"):
    commit = {"sha": "head", "html_url": "https://example.invalid/commit/head",
              "author": {"login": "teammate"}, "committer": {"login": "teammate"},
              "commit": {"author": {"date": BEFORE}, "committer": {"date": BEFORE},
                         "message": "Fix parser error propagation"}}
    pr = {"user": {"login": ACCOUNT if kind == "authored" else "teammate"},
          "created_at": BEFORE, "merged_at": BEFORE, "updated_at": BEFORE,
          "head": {"sha": "head"}, "base": {"sha": "base"}, "commits": 1,
          "changed_files": 1, "title": "Fix parser", "body": "Propagate parser errors instead of dropping them.",
          "html_url": "https://example.invalid/pull/1"}
    comment = {"user": {"login": ACCOUNT}, "created_at": BEFORE, "updated_at": BEFORE,
               "html_url": "https://example.invalid/comment/1", "body": "Return the error instead of swallowing it."}
    file = {"filename": "parser.py", "status": "modified", "additions": 1,
            "deletions": 1, "patch": "@@ -1 +1 @@\n-pass\n+raise error"}
    payloads = {"pr.json": pr, "commits.json": [commit], "reviews.json": [],
                "issuecomments.json": [comment], "inlinecomments.json": [],
                "files.json": [file], "changes.diff": "diff --git a/parser.py b/parser.py\n"}
    case = {"id": "example/project#1", "repository": "example/project", "number": 1,
            "kind": kind, "holdout": False, "url": pr["html_url"]}
    return case, {"account": ACCOUNT, "cutoff": CUTOFF}, payloads


class SelectionTests(unittest.TestCase):
    def test_exact_roles_and_unique_prs(self):
        index, scope = selection_fixture()
        self.assertEqual(len(select(index, scope)), 6)
        wrong = deepcopy(scope)
        wrong["expectedCounts"] = {"authored": 4, "review-led": 2}
        with self.assertRaises(ValueError):
            select(index, wrong)
        duplicate = deepcopy(scope)
        duplicate["cases"][1] = duplicate["cases"][0]
        with self.assertRaises(ValueError):
            select(index, duplicate)

    def test_sample_cap_rejects_oversized_scope(self):
        index, scope = selection_fixture()
        scope["sampleLimit"] = 201
        with self.assertRaises(ValueError):
            select(index, scope)

    def test_holdout_exclusion_applies_before_hash_selection(self):
        index, scope = selection_fixture()
        first = select(index, scope)
        excluded = [row["id"] for row in first if row["holdout"]]
        scope["holdoutExcluded"] = excluded
        second = select(index, scope)
        self.assertEqual(sum(row["holdout"] for row in second), 2)
        self.assertFalse(set(excluded) & {row["id"] for row in second if row["holdout"]})
        scope["holdoutExcluded"] = [row["id"] for row in first]
        with self.assertRaises(ValueError):
            select(index, scope)

    def test_cutoff_is_exclusive_for_selection(self):
        index, scope = selection_fixture()
        index["searches"][0]["items"][0]["created_at"] = CUTOFF
        with self.assertRaises(ValueError):
            select(index, scope)

    def test_expanded_sample_has_exact_100_per_role_and_10_holdouts_each(self):
        index, scope = selection_fixture()
        template = index["searches"][0]["items"][0]
        cases, metadata = [], []
        for repository in range(5):
            for number in range(1, 41):
                kind = "authored" if number <= 20 else "review-led"
                repo = f"example/project-{repository}"
                cases.append({"repository": repo, "number": number, "kind": kind})
                metadata.append({**template, "repo": repo, "number": number,
                                 "author": ACCOUNT if kind == "authored" else "teammate"})
        scope.update(cases=cases, sampleLimit=200, expectedCounts={"authored": 100, "review-led": 100},
                     holdoutPerKind=10)
        index["searches"][0]["items"] = metadata
        selected = select(index, scope)
        self.assertEqual(len(selected), 200)
        self.assertEqual(sum(row["holdout"] and row["kind"] == "authored" for row in selected), 10)
        self.assertEqual(sum(row["holdout"] and row["kind"] == "review-led" for row in selected), 10)


class FeedbackTests(unittest.TestCase):
    def test_trivial_feedback_does_not_become_rationale(self):
        for text in ("", "Approved!", "LGTM, thanks!", "👍 🚀", ":+1:",
                     "/retest", "@automation merge", "<!-- Please describe the change -->\n## Summary\n- [ ] Tests"):
            with self.subTest(text=text):
                self.assertFalse(substantive(text))
        for text in ("Use `Result`.", "Why does this retry after cancellation?", "Return the error instead.",
                     "- [ ] Propagate cancellation errors.", "## Return errors instead of swallowing them"):
            self.assertTrue(substantive(text))

    def test_cutoff_and_later_edits_are_excluded(self):
        row = {"user": {"login": ACCOUNT}, "created_at": BEFORE}
        self.assertTrue(eligible(row, "created_at", ACCOUNT, CUTOFF))
        self.assertFalse(eligible({**row, "created_at": CUTOFF}, "created_at", ACCOUNT, CUTOFF))
        self.assertFalse(eligible({**row, "updated_at": "2026-01-02T00:00:00Z"}, "created_at", ACCOUNT, CUTOFF))
        self.assertFalse(eligible({**row, "user": {"login": ACCOUNT, "type": "Bot"}}, "created_at", ACCOUNT, CUTOFF))

    def test_review_led_requires_actual_substantive_feedback(self):
        case, scope, payloads = collection_fixture()
        with tempfile.TemporaryDirectory() as directory:
            with patch("collect_evidence.gh", side_effect=lambda cache, name, *a, **k: deepcopy(payloads[name])):
                row = collect(case, scope, Path(directory))
                self.assertEqual(row["sources"][0]["text"], "Return the error instead of swallowing it.")
                payloads["issuecomments.json"][0]["body"] = "Approved!"
                with self.assertRaisesRegex(ValueError, "substantive"):
                    collect(case, scope, Path(directory))

    def test_postcutoff_comment_cannot_qualify_reviewed_pr(self):
        case, scope, payloads = collection_fixture()
        payloads["issuecomments.json"][0]["updated_at"] = CUTOFF
        with tempfile.TemporaryDirectory() as directory:
            with patch("collect_evidence.gh", side_effect=lambda cache, name, *a, **k: deepcopy(payloads[name])):
                with self.assertRaisesRegex(ValueError, "substantive"):
                    collect(case, scope, Path(directory))

    def test_postcutoff_code_is_rejected(self):
        case, scope, payloads = collection_fixture()
        payloads["commits.json"][0]["commit"]["committer"]["date"] = CUTOFF
        with tempfile.TemporaryDirectory() as directory:
            with patch("collect_evidence.gh", side_effect=lambda cache, name, *a, **k: deepcopy(payloads[name])):
                with self.assertRaisesRegex(ValueError, "commit"):
                    collect(case, scope, Path(directory))

    def test_incomplete_commit_pages_are_rejected(self):
        case, scope, payloads = collection_fixture()
        payloads["pr.json"]["commits"] = 2
        with tempfile.TemporaryDirectory() as directory:
            with patch("collect_evidence.gh", side_effect=lambda cache, name, *a, **k: deepcopy(payloads[name])):
                with self.assertRaisesRegex(ValueError, "Incomplete"):
                    collect(case, scope, Path(directory))

    def test_postcutoff_metadata_uses_immutable_code_not_edited_description(self):
        case, scope, payloads = collection_fixture("authored")
        payloads["pr.json"]["updated_at"] = CUTOFF
        payloads["pr.json"]["body"] = "This future rationale must not enter the corpus."
        payloads["historical-compare.json"] = {
            "base_commit": deepcopy(payloads["commits.json"][0]),
            "commits": deepcopy(payloads["commits.json"]), "total_commits": 1,
            "files": deepcopy(payloads["files.json"])}
        payloads["historical-compare.diff"] = payloads["changes.diff"]
        with tempfile.TemporaryDirectory() as directory:
            with patch("collect_evidence.gh", side_effect=lambda cache, name, *a, **k: deepcopy(payloads[name])):
                row = collect(case, scope, Path(directory))
                self.assertTrue(row["snapshot"]["immutable_comparison"])
                self.assertEqual(row["title"], "Fix parser error propagation")
                self.assertFalse(any(source["kind"] == "pr-description" for source in row["sources"]))
                payloads["historical-compare.json"]["total_commits"] = 2
                with self.assertRaisesRegex(ValueError, "Incomplete"):
                    collect(case, scope, Path(directory))

    def test_incomplete_discussion_pages_are_rejected(self):
        case, scope, payloads = collection_fixture()
        payloads["pr.json"]["comments"] = 2
        with tempfile.TemporaryDirectory() as directory:
            with patch("collect_evidence.gh", side_effect=lambda cache, name, *a, **k: deepcopy(payloads[name])):
                with self.assertRaisesRegex(ValueError, "Incomplete paginated discussion"):
                    collect(case, scope, Path(directory))


class CheckerTests(unittest.TestCase):
    def test_checker_rejects_role_tampering_and_duplicate_corpus_cases(self):
        from check_evidence import check

        index, scope = selection_fixture()
        scope.update(cacheDir=".cache/expanded", rawCacheDir=".cache/raw",
                     metadata_index=".cache/index.json")
        selected = select(index, scope)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache = root / scope["cacheDir"]
            cache.mkdir(parents=True)
            (root / scope["metadata_index"]).write_text(json.dumps(index))
            corpus = []
            for selected_case in selected:
                _, collection_scope, payloads = collection_fixture(selected_case["kind"])
                payloads["pr.json"]["html_url"] = selected_case["url"]
                extra = deepcopy(payloads["issuecomments.json"][0])
                extra.update(html_url="https://example.invalid/comment/2",
                             body="Preserve the error context for callers.")
                payloads["issuecomments.json"].append(extra)
                with patch("collect_evidence.gh", side_effect=lambda cache, name, *a, **k: deepcopy(payloads[name])):
                    corpus.append(collect(selected_case, collection_scope, cache))
                raw = root / scope["rawCacheDir"] / selected_case["repository"] / str(selected_case["number"])
                raw.mkdir(parents=True)
                for filename, value in payloads.items():
                    if filename.endswith(".json"):
                        (raw / filename).write_text(json.dumps(value))
            manifest = {"account": ACCOUNT, "cutoff": CUTOFF, "sample_limit": 6, "cases": corpus}
            (cache / "manifest.json").write_text(json.dumps(manifest))
            paths = {}
            for partition, heldout in (("derivation", False), ("heldout", True)):
                paths[partition] = cache / f"corpus/{partition}.jsonl"
                paths[partition].parent.mkdir(exist_ok=True)
                paths[partition].write_text("".join(json.dumps(row) + "\n" for row in corpus if row["holdout"] == heldout))
            self.assertEqual(check(root, scope), {
                "cases": 6, "counts": {"authored": 3, "review-led": 3}, "derivation": 4, "heldout": 2})
            original = paths["derivation"].read_text()
            for kind in ("authored", "review-led"):
                rows = [json.loads(line) for line in original.splitlines()]
                target = next(row for row in rows if row["kind"] == kind)
                target["sources"] = target["sources"][:-1]
                paths["derivation"].write_text("".join(json.dumps(row) + "\n" for row in rows))
                with self.subTest(dropped_source_from=kind), self.assertRaises(AssertionError):
                    check(root, scope)
            rows = [json.loads(line) for line in original.splitlines()]
            rows[0]["kind"] = "review-led"
            paths["derivation"].write_text("".join(json.dumps(row) + "\n" for row in rows))
            with self.assertRaises(AssertionError):
                check(root, scope)
            paths["derivation"].write_text(original + original.splitlines()[0] + "\n")
            with self.assertRaises(AssertionError):
                check(root, scope)


if __name__ == "__main__":
    unittest.main()
