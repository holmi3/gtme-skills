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



class TestW6W7L6FetchPages(unittest.TestCase):
    def test_gzip_decompressed_and_offsite_redirect_blocked_and_deduped(self):
        import gzip
        import http.server
        import threading

        offsite_hits = []
        main_hits = []

        class OffsiteHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                offsite_hits.append(self.path)
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<html><body>offsite secret</body></html>")
            def log_message(self, *a):
                pass

        offsite_srv = http.server.HTTPServer(("127.0.0.1", 0), OffsiteHandler)
        offsite_port = offsite_srv.server_address[1]
        threading.Thread(target=offsite_srv.serve_forever, daemon=True).start()

        long_body = ("<html><title>Test Co</title><body><p>" + "Public B2B software details for testing. " * 12 + "</p></body></html>").encode("utf-8")
        gz_body = gzip.compress(long_body)

        class MainHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                main_hits.append(self.path)
                if self.path == "/robots.txt":
                    self.send_response(404)
                    self.end_headers()
                elif self.path == "/gz":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Encoding", "gzip")
                    self.end_headers()
                    self.wfile.write(gz_body)
                elif self.path == "/go-other":
                    self.send_response(302)
                    self.send_header("Location", f"http://127.0.0.1:{offsite_port}/landed")
                    self.end_headers()
                elif self.path in ("/product", "/product-analytics", "/product-analytics/"):
                    if self.path == "/product":
                        self.send_response(302)
                        self.send_header("Location", "/product-analytics")
                        self.end_headers()
                    else:
                        self.send_response(200)
                        self.send_header("Content-Type", "text/html; charset=utf-8")
                        self.end_headers()
                        self.wfile.write(long_body)
                else:
                    self.send_response(404)
                    self.end_headers()
            def log_message(self, *a):
                pass

        main_srv = http.server.HTTPServer(("127.0.0.1", 0), MainHandler)
        main_port = main_srv.server_address[1]
        threading.Thread(target=main_srv.serve_forever, daemon=True).start()

        try:
            with tempfile.TemporaryDirectory() as td:
                out_dir = Path(td) / "pages"
                res = run_py(
                    TAM_SCRIPTS / "fetch_pages.py",
                    "--domain", f"http://127.0.0.1:{main_port}",
                    "--paths", "/gz,/go-other,/product,/product-analytics,/product-analytics/",
                    "--out", out_dir,
                    "--delay", "1",
                )
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                # W6: gzip decompressed cleanly
                gz_txt = (out_dir / f"127.0.0.1:{main_port}" / "gz.txt").read_text(encoding="utf-8")
                self.assertIn("Public B2B software details", gz_txt)
                self.assertNotIn("\x00", gz_txt)
                # L6: offsite redirect target was NEVER requested
                self.assertEqual(offsite_hits, [])
                index_txt = (out_dir / "index.csv").read_text(encoding="utf-8")
                self.assertIn(f"redirect_offsite:127.0.0.1:{offsite_port}", index_txt)
                # W7: product + product-analytics + product-analytics/ saved & counted ONCE
                saved_files = list((out_dir / f"127.0.0.1:{main_port}").glob("*.txt"))
                self.assertEqual(len(saved_files), 2)  # gz.txt and product-analytics.txt
                self.assertIn("done: 2 pages", res.stdout)
                self.assertEqual(index_txt.count("product-analytics,ok"), 1)
        finally:
            main_srv.shutdown(); main_srv.server_close()
            offsite_srv.shutdown(); offsite_srv.server_close()



class TestW8L1AsOfDateAndReproducibleExample(unittest.TestCase):
    def test_scored_on_uses_as_of_date(self):
        with tempfile.TemporaryDirectory() as td:
            acc = Path(td) / "accounts.csv"
            shutil.copyfile(TAM_EXAMPLE / "input" / "accounts.csv", acc)
            res = run_py(
                TAM_SCRIPTS / "score.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--file", acc,
                "--as-of", "2026-01-15",
                "--write",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            with open(acc, newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertTrue(all(r["S1-scored_on"] == "2026-01-15" for r in rows))



class TestS3Utf8BomHandling(unittest.TestCase):
    def test_bom_csv_works_across_tam_scripts(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            bom = "\ufeff"
            acc = td / "accounts.csv"
            acc.write_text(bom + (TAM_EXAMPLE / "input" / "accounts.csv").read_text(encoding="utf-8"), encoding="utf-8")
            ext = td / "extractions.csv"
            ext.write_text(bom + (TAM_EXAMPLE / "input" / "extractions.csv").read_text(encoding="utf-8"), encoding="utf-8")
            ev = td / "evidence.csv"
            rep = td / "report.csv"
            r1 = run_py(
                TAM_SCRIPTS / "apply_evidence.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--extractions", ext,
                "--pages", TAM_EXAMPLE / "input" / "pages",
                "--accounts", acc,
                "--evidence-out", ev,
                "--report", rep,
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertIn("9 kept, 4 rejected", r1.stdout)
            r2 = run_py(
                TAM_SCRIPTS / "score.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--file", acc,
                "--as-of", "2026-01-15",
                "--write",
            )
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertIn("hot 6, warm 8, cold 8, research 3, out 3", r2.stdout)
            facts = td / "facts.jsonl"
            r3 = run_py(
                TAM_SCRIPTS / "brief_facts.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--file", acc,
                "--evidence", ev,
                "--out", facts,
            )
            self.assertEqual(r3.returncode, 0, r3.stderr)
            briefs = td / "briefs.csv"
            briefs.write_text(bom + (TAM_EXAMPLE / "briefs.csv").read_text(encoding="utf-8"), encoding="utf-8")
            r4 = run_py(
                TAM_SCRIPTS / "check_briefs.py",
                "--model", TAM_EXAMPLE / "model_v3.json",
                "--facts", facts,
                "--briefs", briefs,
            )
            self.assertEqual(r4.returncode, 0, r4.stdout + r4.stderr)



class TestD1CheckRowsCamelCase(unittest.TestCase):
    def test_camelcase_company_matches_sentence_case_page(self):
        sys.path.insert(0, str(REPO / "skills" / "tam-builder" / "sample"))
        import check_rows
        self.assertEqual(check_rows.about("Docusign announced a new product today.", "DocuSign"), "name")
        self.assertIsNone(check_rows.about("Hit your target every quarter.", "Target"))



class TestD2L5FetchPathsAndExampleHint(unittest.TestCase):
    def test_comma_in_path_not_split(self):
        import http.server
        import threading

        seen_paths = []
        body = ("<html><body><p>" + "Asana Inc public profile text for comma path test. " * 10 + "</p></body></html>").encode("utf-8")

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen_paths.append(self.path)
                if self.path == "/robots.txt":
                    self.send_response(404); self.end_headers()
                elif self.path == "/wiki/Asana,_Inc.":
                    self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body)
                else:
                    self.send_response(404); self.end_headers()
            def log_message(self, *a):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as td:
                res = run_py(
                    TAM_SCRIPTS / "fetch_pages.py",
                    "--domain", f"http://127.0.0.1:{port}",
                    "--paths", "/wiki/Asana,_Inc.",
                    "--out", Path(td) / "pages",
                    "--delay", "1",
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertIn("/wiki/Asana,_Inc.", seen_paths)
                self.assertNotIn("/wiki/Asana", seen_paths)
        finally:
            srv.shutdown(); srv.server_close()

    def test_example_domain_hint_does_not_blame_network(self):
        with tempfile.TemporaryDirectory() as td:
            res = run_py(
                TAM_SCRIPTS / "fetch_pages.py",
                "--domain", "brightpath-crm.example",
                "--paths", "/",
                "--out", Path(td) / "pages",
                "--timeout", "2",
            )
            self.assertEqual(res.returncode, 0)
            self.assertIn("RFC 2606", res.stderr)
            self.assertNotIn("cannot reach the web", res.stderr)



class TestD3MalformedAndEmptyInputs(unittest.TestCase):
    def test_score_empty_and_missing_and_latin1_no_traceback(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            # header-only CSV
            hdr = (TAM_EXAMPLE / "input" / "accounts.csv").read_text(encoding="utf-8").splitlines()[0]
            empty_csv = td / "empty.csv"
            empty_csv.write_text(hdr + "\n", encoding="utf-8")
            r1 = run_py(TAM_SCRIPTS / "score.py", "--model", TAM_EXAMPLE / "model_v3.json", "--file", empty_csv)
            self.assertNotEqual(r1.returncode, 0)
            self.assertNotIn("Traceback", r1.stderr)
            self.assertIn("no account rows", r1.stderr)
            # missing file
            r2 = run_py(TAM_SCRIPTS / "score.py", "--model", TAM_EXAMPLE / "model_v3.json", "--file", td / "nope.csv")
            self.assertNotEqual(r2.returncode, 0)
            self.assertNotIn("Traceback", r2.stderr)
            # latin-1 bytes
            bad_csv = td / "latin1.csv"
            bad_csv.write_bytes((hdr + "\na.example,Caf\xe9,US\n").encode("latin-1"))
            r3 = run_py(TAM_SCRIPTS / "score.py", "--model", TAM_EXAMPLE / "model_v3.json", "--file", bad_csv)
            self.assertNotEqual(r3.returncode, 0)
            self.assertNotIn("Traceback", r3.stderr)
            self.assertIn("UTF-8", r3.stderr)

    def test_lint_missing_file_no_traceback(self):
        r = run_py(
            REPO / "skills" / "organic-outreach" / "skills" / "copy-review" / "scripts" / "lint.py",
            "--channel", "dm", "/nonexistent/draft.txt",
        )
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("file not found", r.stderr)

    def test_voice_corpus_header_only_fails_cleanly_and_latin1_decodes(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            exp = td / "exp"
            exp.mkdir()
            (exp / "Profile.csv").write_text("First Name,Last Name\nSam,Tester\n", encoding="utf-8")
            (exp / "messages.csv").write_text("CONVERSATION ID,FROM,TO,DATE,SUBJECT,CONTENT,FOLDER,IS MESSAGE DRAFT\n", encoding="utf-8")
            r1 = run_py(OUTREACH_SCRIPTS / "voice_corpus.py", "all", exp, "--data", td / "d1")
            self.assertNotEqual(r1.returncode, 0)
            self.assertIn("no messages found", r1.stderr)
            # Latin-1 row decodes accented name without replacement chars
            (exp / "messages.csv").write_bytes(
                b"CONVERSATION ID,FROM,TO,DATE,SUBJECT,CONTENT,FOLDER,IS MESSAGE DRAFT\n"
                b"c1,Sam Tester,Zo\xe9 M\xfcller,2026-01-10 10:00:00 UTC,,Quick note on your post about revops tooling.,INBOX,No\n"
            )
            r2 = run_py(OUTREACH_SCRIPTS / "voice_corpus.py", "all", exp, "--data", td / "d2")
            self.assertEqual(r2.returncode, 0, r2.stderr)
            names = (td / "d2" / "names_to_mask.txt").read_text(encoding="utf-8")
            self.assertIn("Zo\xe9", names)
            self.assertNotIn("\ufffd", names)




class TestRound2InternalNegationAndNumberBoundary(TestW3QuoteVerification):
    PAGE = (
        "Negtest is a team of 300 people.\n"
        "We are not hiring support engineers this year.\n"
        "The role is not fully remote, forever; you work onsite.\n"
        "We do not use an older helpdesk.\n"
        "Our support team is not remote.\n"
    )

    def _rows(self, td, rows):
        res, rep = self._run_apply(Path(td), self.PAGE, rows)
        self.assertEqual(res.returncode, 0, res.stderr)
        return rep

    @staticmethod
    def _row(field, value, quote):
        return {"domain": "negate.example", "field": field, "value": value, "quote": quote,
                "url": "https://negate.example/careers", "confidence": "high", "event_date": ""}

    def test_quote_containing_negation_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            rep = self._rows(td, [
                self._row("rival_tool", "legacy_helpdesk", "We do not use an older helpdesk."),
                self._row("work_mode", "remote", "Our support team is not remote."),
                self._row("work_mode", "remote", "The role is not fully remote, forever"),
                self._row("new_support_leader", "yes", "We are not hiring support engineers this year."),
            ])
            for r in rep:
                self.assertTrue(r["status"].startswith("rejected:"), (r["quote"], r["status"]))
                self.assertIn("negation", r["status"])

    def test_number_must_match_whole_number(self):
        with tempfile.TemporaryDirectory() as td:
            rep = self._rows(td, [
                self._row("employees", "30", "Negtest is a team of 300 people."),
                self._row("employees", "300", "Negtest is a team of 300 people."),
            ])
            self.assertEqual(rep[0]["status"], "rejected: the number is not in the quote")
            self.assertFalse(rep[1]["status"].startswith("rejected"), rep[1]["status"])



class TestRound2SampleKitBomErrorsAndMasking(unittest.TestCase):
    SAMPLE = REPO / "skills" / "tam-builder" / "sample"
    EX = SAMPLE / "example"

    @staticmethod
    def _bom_copy(src, dst):
        dst.write_bytes(b"\xef\xbb\xbf" + Path(src).read_bytes())
        return dst

    def test_sample_kit_accepts_utf8_bom_json(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            f = {n: self._bom_copy(self.EX / n, td / n) for n in
                 ("accounts_in.json", "accounts.json", "rules.json", "customers.json", "page.json", "customer_test.json")}
            r1 = run_py(self.SAMPLE / "rank_sample.py", "--rules", f["rules.json"], "--accounts", f["accounts_in.json"],
                        "--out", td / "out.json")
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertIn("48 ranked", r1.stdout)
            r2 = run_py(REPO / "skills" / "tam-builder" / "page" / "from_sample.py", "--accounts", f["accounts.json"],
                        "--rules", f["rules.json"], "--page", f["page.json"], "--test", f["customer_test.json"],
                        "--out", td / "data.json")
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertTrue((td / "data.json").exists())
            # customer_test.py reads its JSON inputs before it looks for saved pages; a BOM must not stop it there.
            r3 = run_py(self.SAMPLE / "customer_test.py", "--customers", f["customers.json"], "--accounts",
                        f["accounts_in.json"], "--rules", f["rules.json"], "--pages", td / "nopages",
                        "--seller", "cordlark.example", "--out", td / "ct.json")
            self.assertNotIn("Traceback", r3.stderr)
            self.assertNotIn("BOM", r3.stderr)

    def test_missing_empty_and_malformed_inputs_fail_without_traceback(self):
        E = TAM_EXAMPLE
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            empty = td / "empty.json"
            empty.write_text("", encoding="utf-8")
            obj = td / "obj.json"
            obj.write_text("{}", encoding="utf-8")
            latin1 = td / "latin1.csv"
            latin1.write_bytes(b"\xff\xfe abc")
            missing = td / "missing"
            cases = [
                [TAM_SCRIPTS / "check_briefs.py", "--model", E / "model_v3.json", "--facts", E / "output" / "facts.jsonl",
                 "--briefs", missing],
                [TAM_SCRIPTS / "check_briefs.py", "--model", E / "model_v3.json", "--facts", missing,
                 "--briefs", E / "briefs.csv"],
                [TAM_SCRIPTS / "apply_evidence.py", "--model", E / "model_v3.json", "--extractions", missing,
                 "--pages", E / "input" / "pages", "--accounts", E / "input" / "accounts.csv",
                 "--evidence-out", td / "ev.csv", "--report", td / "rep.csv"],
                [TAM_SCRIPTS / "apply_evidence.py", "--model", E / "model_v3.json", "--extractions", latin1,
                 "--pages", E / "input" / "pages", "--accounts", E / "input" / "accounts.csv",
                 "--evidence-out", td / "ev.csv", "--report", td / "rep.csv"],
                [self.SAMPLE / "check_rows.py", "--accounts", missing, "--pages", E / "input" / "pages"],
                [self.SAMPLE / "check_rows.py", "--accounts", empty, "--pages", E / "input" / "pages"],
                [self.SAMPLE / "check_rows.py", "--accounts", obj, "--pages", E / "input" / "pages"],
                [self.SAMPLE / "check_rows.py", "--accounts", self.EX / "accounts.json", "--pages", missing],
            ]
            for c in cases:
                res = run_py(*c)
                self.assertNotEqual(res.returncode, 0, c)
                self.assertNotIn("Traceback", res.stderr, (c, res.stderr))
                self.assertIn("error:", res.stderr, (c, res.stderr))

    def test_sync_mirror_help(self):
        sh = REPO / "skills" / "organic-outreach" / "skills" / "outreach-learning-loop" / "references" / "sync-mirror.sh"
        for flag in ("--help", "-h"):
            res = subprocess.run(["bash", str(sh), flag], text=True, capture_output=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("Usage:", res.stdout)

    def test_voice_corpus_masks_accented_and_pasted_greeting_names(self):
        S = OUTREACH_SCRIPTS / "voice_corpus.py"
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            exp = td / "exp"
            exp.mkdir()
            (exp / "Profile.csv").write_text("First Name,Last Name\nSam,Rivera\n", encoding="utf-8")
            cols = ["CONVERSATION ID", "FROM", "TO", "DATE", "SUBJECT", "CONTENT", "FOLDER", "IS MESSAGE DRAFT"]
            with open(exp / "messages.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(cols)
                w.writerow(["c1", "Sam Rivera", "Zoe Papadopoulos", "2026-01-10 10:00:00 UTC", "",
                            "Hey Zo\u00eb, loved the caf\u00e9 chat with Jos\u00e9 \u00c1lvarez. Happy to share notes.", "INBOX", "No"])
            r = run_py(S, "all", exp, "--data", td / "d1")
            self.assertEqual(r.returncode, 0, r.stderr)
            kept = (td / "d1" / "clean" / "kept.jsonl").read_text(encoding="utf-8")
            for name in ("Zo\u00eb", "Jos\u00e9", "\u00c1lvarez"):
                self.assertNotIn(name, kept)
            self.assertIn("caf\u00e9", kept)
            pasted = td / "pasted.txt"
            pasted.write_text("Hi Priya, saw your post on routing and wanted to ask one question.\n\n"
                              "Hey Zo\u00eb, loved the caf\u00e9 chat, happy to share the notes.\n", encoding="utf-8")
            self.assertEqual(run_py(S, "text", pasted, "--data", td / "d2").returncode, 0)
            self.assertEqual(run_py(S, "scrub", "--data", td / "d2").returncode, 0)
            kept2 = (td / "d2" / "clean" / "kept.jsonl").read_text(encoding="utf-8")
            self.assertNotIn("Priya", kept2)
            self.assertNotIn("Zo\u00eb", kept2)
            self.assertIn("Hi [NAME]", kept2)

if __name__ == "__main__":
    unittest.main()
