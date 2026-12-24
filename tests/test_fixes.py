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



class TestW2BriefNumbers(unittest.TestCase):
    def _run_with_mutation(self, old, new):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = (TAM_EXAMPLE / "briefs.csv").read_text(encoding="utf-8")
            self.assertIn(old, src)
            briefs_path = td / "briefs.csv"
            briefs_path.write_text(src.replace(old, new, 1), encoding="utf-8")
            return run_py(
                TAM_SCRIPTS / "check_briefs.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--facts", TAM_EXAMPLE / "output" / "facts.jsonl",
                "--briefs", briefs_path,
            )

    def test_example_briefs_pass(self):
        res = run_py(
            TAM_SCRIPTS / "check_briefs.py",
            "--model", TAM_EXAMPLE / "model_v3.json",
            "--facts", TAM_EXAMPLE / "output" / "facts.jsonl",
            "--briefs", TAM_EXAMPLE / "briefs.csv",
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("0 failures", res.stdout)

    def test_swapped_numbers_fail(self):
        res = self._run_with_mutation(
            "with 640 staff, 85 of them in support",
            "with 85 staff, 640 of them in support",
        )
        self.assertNotEqual(res.returncode, 0, res.stdout)

    def test_spelled_out_number_fails(self):
        res = self._run_with_mutation(
            "with 640 staff, 85 of them in support",
            "with nine hundred staff, 85 of them in support",
        )
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertIn("nine hundred", res.stdout)

    def test_date_colliding_number_fails(self):
        res = self._run_with_mutation(
            "working remotely.",
            "working remotely and 12 offices.",
        )
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertIn("12", res.stdout)



class TestW3QuoteVerification(unittest.TestCase):
    def _run_apply(self, td, page_text, extractions_rows):
        pages_dir = td / "pages" / "negate.example"
        pages_dir.mkdir(parents=True)
        (pages_dir / "careers.txt").write_text(
            "URL: https://negate.example/careers\nREAD: 2026-01-10\n\n" + page_text,
            encoding="utf-8",
        )
        acc = td / "accounts.csv"
        shutil.copyfile(TAM_EXAMPLE / "input" / "accounts.csv", acc)
        ext = td / "extractions.csv"
        cols = ["domain", "field", "value", "quote", "url", "confidence", "event_date"]
        with open(ext, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(extractions_rows)
        rep = td / "report.csv"
        ev = td / "evidence.csv"
        res = run_py(
            TAM_SCRIPTS / "apply_evidence.py",
            "--model", TAM_EXAMPLE / "model_v3.json",
            "--extractions", ext,
            "--pages", td / "pages",
            "--accounts", acc,
            "--evidence-out", ev,
            "--report", rep,
        )
        with open(rep, newline="", encoding="utf-8") as f:
            report_rows = list(csv.DictReader(f))
        return res, report_rows

    def test_mid_word_quote_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            res, rep = self._run_apply(
                Path(td),
                "Experience administering our helpdesk and its macros is a plus.",
                [{
                    "domain": "negate.example", "field": "rival_tool", "value": "legacy_helpdesk",
                    "quote": "xperience administering our helpdesk",
                    "url": "https://negate.example/careers", "confidence": "high", "event_date": "",
                }],
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue(rep[0]["status"].startswith("rejected:"), rep[0]["status"])
            self.assertIn("mid-word", rep[0]["status"])

    def test_preceding_negation_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            res, rep = self._run_apply(
                Path(td),
                "We are not hiring any support staff this year.",
                [{
                    "domain": "negate.example", "field": "new_support_leader", "value": "yes",
                    "quote": "hiring any support staff this year",
                    "url": "https://negate.example/careers", "confidence": "high", "event_date": "",
                }],
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue(rep[0]["status"].startswith("rejected:"), rep[0]["status"])
            self.assertIn("negated", rep[0]["status"])

    def test_example_extractions_still_match_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            acc = td / "accounts.csv"
            shutil.copyfile(TAM_EXAMPLE / "input" / "accounts.csv", acc)
            res = run_py(
                TAM_SCRIPTS / "apply_evidence.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--extractions", TAM_EXAMPLE / "input" / "extractions.csv",
                "--pages", TAM_EXAMPLE / "input" / "pages",
                "--accounts", acc,
                "--evidence-out", td / "ev.csv",
                "--report", td / "rep.csv",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            # Example has 13 lines: 9 kept and 4 rejected
            self.assertIn("9 kept, 4 rejected", res.stdout)



class TestW4W5PersonalDataAndProfileLinks(unittest.TestCase):
    def _mutate_brief(self, old, new):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = (TAM_EXAMPLE / "briefs.csv").read_text(encoding="utf-8")
            briefs_path = td / "briefs.csv"
            briefs_path.write_text(src.replace(old, new, 1), encoding="utf-8")
            return run_py(
                TAM_SCRIPTS / "check_briefs.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--facts", TAM_EXAMPLE / "output" / "facts.jsonl",
                "--briefs", briefs_path,
            )

    def test_bare_profile_link_fails_check_briefs(self):
        res = self._mutate_brief(
            "Start with the VP of Support",
            "See linkedin.com/in/janedoe-demo and start with the VP of Support",
        )
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertIn("URL or email", res.stdout)

    def test_person_name_fails_check_briefs(self):
        res = self._mutate_brief(
            "Start with the VP of Support",
            "Ask Jane Doe first; start with the VP of Support",
        )
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertIn("Jane Doe", res.stdout)

    def test_voice_corpus_masks_bare_profile_links(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            exp = td / "export"
            exp.mkdir()
            (exp / "Profile.csv").write_text("First Name,Last Name\nSam,Tester\n", encoding="utf-8")
            (exp / "messages.csv").write_text(
                "CONVERSATION ID,FROM,TO,DATE,SUBJECT,CONTENT,FOLDER,IS MESSAGE DRAFT\n"
                "c1,Sam Tester,Zoe Mueller,2026-01-10 10:00:00 UTC,,Hey Zoe check linkedin.com/in/zoe-mueller-demo and x.com/zoedemo when you have a minute.,INBOX,No\n",
                encoding="utf-8",
            )
            data_dir = td / "data"
            res = run_py(
                OUTREACH_SCRIPTS / "voice_corpus.py",
                "all", exp, "--data", data_dir,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            kept = (data_dir / "clean" / "kept.jsonl").read_text(encoding="utf-8")
            self.assertNotIn("linkedin.com/in/zoe-mueller-demo", kept)
            self.assertNotIn("x.com/zoedemo", kept)
            self.assertIn("[URL]", kept)


if __name__ == "__main__":
    unittest.main()
