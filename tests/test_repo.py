"""Unit checks for the committed sweep artifacts (stdlib only)."""

from __future__ import annotations

import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import validate_results  # noqa: E402


class SweepArtifactsTest(unittest.TestCase):
    def test_committed_artifacts_validate(self) -> None:
        self.assertEqual(validate_results.validate(), [])

    def test_csv_baselines_and_balance(self) -> None:
        header, rows = validate_results.load_rows(ROOT / "autosplit-sweep-results.csv")
        self.assertEqual(header, validate_results.EXPECTED_HEADER)
        points = {
            (row["metric"], int(row["share_fast_pct"])): float(row["ms_per_token"])
            for row in rows
        }
        self.assertEqual(len(points), 16)
        tg_fast, tg_slow = points[("tg", 100)], points[("tg", 0)]
        pp_fast, pp_slow = points[("pp", 100)], points[("pp", 0)]
        self.assertAlmostEqual(tg_fast, 21.89, places=2)
        self.assertAlmostEqual(tg_slow, 37.90, places=2)
        self.assertAlmostEqual(pp_fast, 3.80, places=2)
        self.assertAlmostEqual(pp_slow, 13.29, places=2)
        self.assertAlmostEqual(tg_slow / (tg_fast + tg_slow) * 100, 63.4, delta=0.15)
        self.assertAlmostEqual(pp_slow / (pp_fast + pp_slow) * 100, 77.8, delta=0.15)
        # For single-stream generation (tg) no split beats the fastest single node.
        for (metric, share), ms in points.items():
            if metric == "tg" and share not in (0, 100):
                self.assertGreater(ms, tg_fast)

    def test_required_files_exist(self) -> None:
        for name in (
            "README.md",
            "LICENSE",
            "requirements.txt",
            "autosplit-sweep-results.csv",
            "autosplit-sweep.png",
            "autosplit-notes.md",
            "autosplit-chart.py",
            "parse_final.py",
            "compare_finalize.py",
            "sweep.ps1",
            "sweep2.ps1",
            "sweep3.ps1",
            "sweep4.ps1",
        ):
            self.assertTrue((ROOT / name).exists(), f"missing {name}")
        self.assertTrue((ROOT / "LICENSE").read_text(encoding="utf-8").startswith("MIT License"))


if __name__ == "__main__":
    unittest.main()
