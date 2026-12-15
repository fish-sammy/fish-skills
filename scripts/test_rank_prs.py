#!/usr/bin/env python3
"""Offline checks for repository balance, PR quality, and private output paths."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

from rank_prs import choose, inspect, weights_and_quotas
from test_evidence import collection_fixture


class RankingTests(unittest.TestCase):
    def test_high_activity_repo_cannot_monopolize_role_sample(self):
        repositories = [{"name": "study/main", "commits": 1000000}]
        repositories += [{"name": f"study/other-{n}", "commits": 1} for n in range(3)]
        _, quotas = weights_and_quotas(repositories, 100)
        self.assertEqual(sum(quotas.values()), 100)
        self.assertEqual(quotas["study/main"], 40)
        self.assertTrue(all(count <= 40 for count in quotas.values()))

    def test_quality_wins_and_equal_quality_allows_topic_diversity(self):
        rows = [
            {"id": "a", "score": 40, "topic": "errors", "year": "2024"},
            {"id": "b", "score": 10, "topic": "errors", "year": "2024"},
            {"id": "c", "score": 40, "topic": "interfaces", "year": "2023"},
        ]
        result = choose(rows, 2)
        self.assertEqual({row["id"] for row in result}, {"a", "c"})
        self.assertEqual(len({row["topic"] for row in result}), 2)
        self.assertEqual(choose(rows, 2), result)

    def test_authorship_case_and_offset_dates_match_collector_semantics(self):
        _, _, payloads = collection_fixture("authored")
        payloads["pr.json"]["user"]["login"] = "RESEARCHER"
        payloads["pr.json"]["created_at"] = "2026-01-01T00:59:58+01:00"
        payloads["pr.json"]["merged_at"] = "2026-01-01T00:59:59+01:00"
        cache = Mock(root=Path("/unused"))
        cache.get.side_effect = lambda directory, name, *args: payloads[name]
        row = {"repo": "example/project", "number": 1, "author": "Researcher"}
        result = inspect(row, "researcher", "2026-01-01T00:00:00Z", cache)
        self.assertNotIn("rejection", result)
        self.assertEqual(result["kind"], "authored")

    def test_private_output_rejects_parent_directory_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            metadata = Path(directory) / "metadata.json"
            prior = Path(directory) / "prior.json"
            metadata.write_text(json.dumps({}))
            prior.write_text(json.dumps([]))
            for output in (".cache/../../private-output.json", ".cache"):
                with self.subTest(output=output):
                    result = subprocess.run(
                        [sys.executable, str(Path(__file__).with_name("rank_prs.py")),
                         "--metadata-index", str(metadata), "--prior-selection", str(prior),
                         "--output", output],
                        capture_output=True, text=True, timeout=10,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Private output must stay under repository .cache", result.stderr)


if __name__ == "__main__":
    unittest.main()
