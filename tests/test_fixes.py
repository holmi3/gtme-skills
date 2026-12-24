#!/usr/bin/env python3
"""Regression tests for stranger-test fixes. Standard library only."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TAM_SCRIPTS = REPO / "skills" / "tam-builder" / "scripts"
TAM_EXAMPLE = REPO / "skills" / "tam-builder" / "example"
OUTREACH_SCRIPTS = REPO / "skills" / "organic-outreach" / "scripts"


def run_py(script, *args, cwd=None):
    return subprocess.run(
        [sys.executable, str(script), *map(str, args)],
        cwd=cwd or REPO,
        text=True,
        capture_output=True,
    )


class TestW1MissingScoringColumns(unittest.TestCase):
    def test_renamed_column_fails_loudly(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = (TAM_EXAMPLE / "input" / "accounts.csv").read_text(encoding="utf-8")
            renamed = src.replace(",employees,", ",employee_count,", 1)
            csv_path = td / "typo.csv"
            csv_path.write_text(renamed, encoding="utf-8")
            res = run_py(
                TAM_SCRIPTS / "score.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--file", csv_path,
                "--as-of", "2026-01-15",
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("employees", res.stderr + res.stdout)

    def test_missing_multiple_columns_lists_all(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            with open(TAM_EXAMPLE / "input" / "accounts.csv", newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            keep = [c for c in rows[0] if c not in ("employees", "segment")]
            csv_path = td / "dropped.csv"
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=keep, extrasaction="ignore")
                w.writeheader()
                w.writerows(rows)
            res = run_py(
                TAM_SCRIPTS / "score.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--file", csv_path,
                "--as-of", "2026-01-15",
            )
            self.assertNotEqual(res.returncode, 0)
            msg = res.stderr + res.stdout
            self.assertIn("employees", msg)
            self.assertIn("segment", msg)

    def test_valid_file_still_scores_identically(self):
        res = run_py(
            TAM_SCRIPTS / "score.py",
            "--model", TAM_EXAMPLE / "model_v3.json",
            "--file", TAM_EXAMPLE / "output" / "accounts.csv",
            "--as-of", "2026-01-15",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("bands: hot 6, warm 8, cold 8, research 3, out 3", res.stdout)


if __name__ == "__main__":
    unittest.main()
