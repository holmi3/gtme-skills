#!/usr/bin/env python3
"""Tests for the scripts in skills/. Standard library only: python3 tests/test_scripts.py"""
import csv
import json
import os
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


class MissingScoringColumns(unittest.TestCase):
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


class BriefNumbers(unittest.TestCase):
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

    def test_true_wording_passes(self):
        staff, roles, start = "with 640 staff, 85 of them in support", "it has 6 open support roles", "Start with the VP"
        for old, new in [
            (staff, "with a support team of 85 within a company of 640"),
            (staff, "with 640 people, and 85 people answer tickets"),
            (staff, "with 640 staff, 85 staff in support"),
            (roles, "it is hiring 6 more people for 6 open support roles"),
            (roles, "it is recruiting 6 agents"),
            (roles, "it is adding 6 support agents"),
            (roles, "it has 6 open support roles, the last posted 2025-12-02"),
            (roles, "it raised money in the last twelve months"),
            (start, "In the first hundred days, start with the VP"),
            (start, "Start with Help Desk migration, then the VP"),
            (start, "Open with Monday Morning volume, then the VP"),
        ]:
            res = self._run_with_mutation(old, new)
            self.assertEqual(res.returncode, 0, (new, res.stdout))

    def test_wrong_label_on_a_number_fails(self):
        for new in ("it has 85 open support roles", "it has a staff of 85", "it has twelve support agents"):
            self.assertNotEqual(self._run_with_mutation("it has 6 open support roles", new).returncode, 0, new)

    def test_number_in_the_company_name_passes(self):
        with tempfile.TemporaryDirectory() as td:
            out = []
            for name in ("output/facts.jsonl", "briefs.csv"):
                f = Path(td) / Path(name).name
                f.write_text((TAM_EXAMPLE / name).read_text(encoding="utf-8").replace("Brightpath CRM", "Studio54"), encoding="utf-8")
                out.append(f)
            res = run_py(TAM_SCRIPTS / "check_briefs.py", "--model", TAM_EXAMPLE / "model_v3.json",
                         "--facts", out[0], "--briefs", out[1])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_day_and_month_from_a_pack_date_pass(self):
        old, facts = "posted in December 2025", TAM_EXAMPLE / "output" / "facts.jsonl"
        with tempfile.TemporaryDirectory() as td:
            pack = Path(td) / "facts.jsonl"
            pack.write_text(facts.read_text(encoding="utf-8").replace("2025-12-02", "2025-12-18"), encoding="utf-8")
            for new, code in [("posted on December 18, 2025", 0), ("posted on 18 Dec 2025", 0), ("posted on December 19, 2025", 1)]:
                briefs = Path(td) / "briefs.csv"
                briefs.write_text((TAM_EXAMPLE / "briefs.csv").read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
                res = run_py(TAM_SCRIPTS / "check_briefs.py", "--model", TAM_EXAMPLE / "model_v3.json",
                             "--facts", pack, "--briefs", briefs)
                self.assertEqual(res.returncode, code, (new, res.stdout + res.stderr))

    def test_date_colliding_number_fails(self):
        res = self._run_with_mutation(
            "working remotely.",
            "working remotely and 12 offices.",
        )
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertIn("12", res.stdout)


class QuoteCase(unittest.TestCase):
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


class QuoteOnThePage(QuoteCase):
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


class NamesAndProfileLinks(unittest.TestCase):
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

    def test_person_after_a_plain_start_fails_check_briefs(self):
        for new in ("Start with Jane Doe, the VP of Support", "Call Jane Doe and then the VP of Support",
                    "Start with Jane Doe (the VP of Support)"):
            self.assertIn("Jane Doe", self._mutate_brief("Start with the VP of Support", new).stdout)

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


class FetchPages(unittest.TestCase):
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
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b"User-agent: *\nDisallow: /private/")
                elif self.path == "/gz":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Encoding", "gzip")
                    self.end_headers()
                    self.wfile.write(gz_body)
                elif self.path == "/to-private":
                    self.send_response(302)
                    self.send_header("Location", "/private/x")
                    self.end_headers()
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
                    "--paths", "/gz,/go-other,/to-private,/product,/product-analytics,/product-analytics/",
                    "--out", out_dir,
                    "--delay", "1",
                )
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertNotIn("/private/x", main_hits)  # robots.txt also holds for where a redirect leads
                # gzip decompressed cleanly
                gz_txt = (out_dir / f"127.0.0.1:{main_port}" / "gz.txt").read_text(encoding="utf-8")
                self.assertIn("Public B2B software details", gz_txt)
                self.assertNotIn("\x00", gz_txt)
                # offsite redirect target was NEVER requested
                self.assertEqual(offsite_hits, [])
                index_txt = (out_dir / "index.csv").read_text(encoding="utf-8")
                self.assertIn(f"redirect_offsite:127.0.0.1:{offsite_port}", index_txt)
                # product + product-analytics + product-analytics/ saved & counted ONCE
                saved_files = list((out_dir / f"127.0.0.1:{main_port}").glob("*.txt"))
                self.assertEqual(len(saved_files), 2)  # gz.txt and product-analytics.txt
                self.assertIn("done: 2 pages", res.stdout)
                self.assertEqual(index_txt.count("product-analytics,ok"), 1)
        finally:
            main_srv.shutdown(); main_srv.server_close()
            offsite_srv.shutdown(); offsite_srv.server_close()


class AsOfDate(unittest.TestCase):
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


class ByteOrderMark(unittest.TestCase):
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


class CompanyNameCase(unittest.TestCase):
    def test_camelcase_company_matches_sentence_case_page(self):
        sys.path.insert(0, str(REPO / "skills" / "tam-builder" / "sample"))
        import check_rows
        self.assertEqual(check_rows.about("Docusign announced a new product today.", "DocuSign"), "name")
        self.assertIsNone(check_rows.about("Hit your target every quarter.", "Target"))


class RankedSampleNegation(unittest.TestCase):
    def test_quote_after_a_not(self):
        sys.path.insert(0, str(REPO / "skills" / "tam-builder" / "sample"))
        import check_rows
        self.assertEqual(check_rows.negated(["open a new hub"], ["it will not open a new hub."]), "open a new hub")
        self.assertIsNone(check_rows.negated(["open a new hub"], ["it will not open a new hub. later: we open a new hub."]))

    def test_true_quotes_pass(self):
        sys.path.insert(0, str(REPO / "skills" / "tam-builder" / "sample"))
        import check_rows
        for page, quote in [("a not-for-profit grocer will open nine sites", "a not-for-profit grocer will open nine sites"),
                            ("no plan changes for the nine sites", "no plan changes for the nine sites"),
                            ("it isn't just opening stores", "isn't just opening stores"), ("it has not only nine stores", "only nine stores"),
                            ("it will open nine sites without closing any", "open nine sites without closing any")]:
            self.assertIsNone(check_rows.negated([quote], [page]), quote)

    def test_built_in_checks_pass(self):
        res = run_py(REPO / "skills" / "tam-builder" / "sample" / "check_rows.py", "--check")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)


class FetchPathsAndExampleHint(unittest.TestCase):
    def test_comma_in_path_not_split(self):
        import http.server
        import threading

        seen_paths = []
        body = ("<html><body><p>" + "Cordlark Inc public profile text for comma path test. " * 10 + "</p></body></html>").encode("utf-8")

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen_paths.append(self.path)
                if self.path == "/robots.txt":
                    self.send_response(404); self.end_headers()
                elif self.path == "/wiki/Cordlark,_Inc.":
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
                    "--path", "/wiki/Cordlark,_Inc.",
                    "--out", Path(td) / "pages",
                    "--delay", "1",
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertIn("/wiki/Cordlark,_Inc.", seen_paths)
                self.assertNotIn("/wiki/Cordlark", seen_paths)
                run_py(TAM_SCRIPTS / "fetch_pages.py", "--domain", f"http://127.0.0.1:{port}", "--paths", "/careers, about",
                       "--out", Path(td) / "pages", "--delay", "1")
                self.assertIn("/careers", seen_paths)
                self.assertIn("/about", seen_paths)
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


class BadInputs(unittest.TestCase):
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


class QuoteNegationAndNumbers(QuoteCase):
    PAGE = (
        "Negtest is a team of 300 people.\n"
        "We are not hiring support engineers this year.\n"
        "The role is not fully remote, forever; you work onsite.\n"
        "We do not use an older helpdesk.\n"
        "Our support team is not remote.\n"
        "There is no support SLA for this plan.\n"
        "Not only do we run an older helpdesk, we built it.\n"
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
                self._row("public_sla", "yes", "There is no support SLA for this plan."),
                self._row("new_support_leader", "yes", "We are not hiring support engineers this year."),
            ])
            for r in rep:
                self.assertTrue(r["status"].startswith("rejected:"), (r["quote"], r["status"]))
                self.assertIn("negation", r["status"])

    def test_not_only_is_not_a_negation(self):
        with tempfile.TemporaryDirectory() as td:
            rep = self._rows(td, [self._row("rival_tool", "legacy_helpdesk", "Not only do we run an older helpdesk")])
            self.assertTrue(rep[0]["status"].startswith("kept"), rep[0]["status"])

    def test_number_must_match_whole_number(self):
        with tempfile.TemporaryDirectory() as td:
            rep = self._rows(td, [
                self._row("employees", "30", "Negtest is a team of 300 people."),
                self._row("employees", "300", "Negtest is a team of 300 people."),
            ])
            self.assertEqual(rep[0]["status"], "rejected: the number is not in the quote")
            self.assertFalse(rep[1]["status"].startswith("rejected"), rep[1]["status"])


class SampleKitInputs(unittest.TestCase):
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


class NameMasking(unittest.TestCase):
    """What people are called goes; everything else about how you write stays, or the voice profile learns [NAME]."""

    def setUp(self):
        sys.path.insert(0, str(OUTREACH_SCRIPTS))
        import voice_corpus
        self.addCleanup(sys.path.remove, str(OUTREACH_SCRIPTS))
        self.mask = lambda text, *names: voice_corpus.mask(text, names, ["Sam Rivera", "Sam", "Rivera"])

    def test_names_on_the_list(self):
        for text, name, want in [
            ("Thanks Zo\u00eb, Muller sent it.", "Zoe M\u00fcller", "Thanks [NAME], [NAME] sent it."),
            ("Zoe\u0308 wrote back.", "Zoe Papas", "[NAME] wrote back."),              # accent as its own character
            ("Met Bo Li at the event.", "Bo Li", "Met [NAME] at the event."),          # both parts too short to mask alone
            ("Amy Wong, and again Wong. O\u2019Neil too.", "Amy Wong, PhD", "[NAME] [NAME], and again [NAME]. O\u2019Neil too."),
            ("Ask O\u2019Neil about it.", "Pat O'Neil", "Ask [NAME] about it."),
            ("I will mark it done, Will.", "Will Mark", "I will mark it done, [NAME]."),
            ("\uace0\ubbfc\uc11c met \uae40\ubbfc\uc218", "\uae40\ubbfc\uc218", "\uace0\ubbfc\uc11c met [NAME]"),
            ("\u4f60\u597d\u738b\u4f1f\uff0c\u8c22\u8c22", "\u738b\u4f1f", "\u4f60\u597d[NAME]\uff0c\u8c22\u8c22"),       # no space around the name
            ("Thanks Priya, will do. Ask Oakes.", "PRIYA OAKES", "Thanks [NAME], will do. Ask [NAME]."),   # as the export spells it
            ("Thanks Priya, will do. Ask Oakes.", "priya oakes", "Thanks [NAME], will do. Ask [NAME]."),
            ("Great chat Bob, thanks.", 'Robert "Bob" Oakes', "Great chat [NAME], thanks."),
            ("Great chat Bob, thanks.", "Robert \u201cBob\u201d Oakes", "Great chat [NAME], thanks."),
            ("Thanks Anne. Anne-Marie, one more.", "Anne-Marie Oakes", "Thanks [NAME]. [NAME], one more."),
            ("Thanks Lukasz and Soren.", "\u0141ukasz S\u00f8ren", "Thanks [NAME] and [NAME]."),
        ]:
            self.assertEqual(self.mask(text, name), want)

    def test_name_after_a_greeting(self):
        for text, want in [
            ("Hi Priya, saw your post", "Hi [NAME], saw your post"),
            ("hey Zo\u00eb, loved it", "hey [NAME], loved it"),
            ("Hello \u00c9lodie Jean-Baptiste,\nthanks", "Hello [NAME],\nthanks"),
            ("Hey Dana\nI noticed your team is hiring", "Hey [NAME]\nI noticed your team is hiring"),
            ("Hey Dana Thanks for connecting", "Hey [NAME] Thanks for connecting"),
            ("Hey Hope, quick one", "Hey [NAME], quick one"),
            ("Hi Dr. Patel, thanks", "Hi Dr. [NAME], thanks"),
            ("Hi Priya and Dana, quick one", "Hi [NAME] and [NAME], quick one"),
            ("Hi Priya Oakes & Dana Cole, quick one", "Hi [NAME] & [NAME], quick one"),
            ("Hi Priya van der Oakes, quick one", "Hi [NAME], quick one"),
            ("Hi Priya and team, quick one", "Hi [NAME] and team, quick one"),
            ("Hi, Priya! Saw your post", "Hi, [NAME]! Saw your post"),
            ("Good morning, Priya. Saw your post", "Good morning, [NAME]. Saw your post"),
            ("Hi there Priya, saw your post", "Hi there [NAME], saw your post"),
            ("Thanks Priya! See you there", "Thanks [NAME]! See you there"),
            ("Happy Friday Priya, saw your post", "Happy Friday [NAME], saw your post"),
            ("- Hi Priya, saw your post", "- Hi [NAME], saw your post"),
            ('"Hi Priya, saw your post"', '"Hi [NAME], saw your post"'),
            ("Priya,\nSaw your post", "[NAME],\nSaw your post"),
            ("Subject: routing\nPriya Oakes -\nSaw your post", "Subject: routing\n[NAME] -\nSaw your post"),
            ("Subject: idea for Priya\nHi Priya,\nThe Oakes team is new. Talk soon Priya", "Subject: idea for [NAME]\nHi [NAME],\nThe Oakes team is new. Talk soon [NAME]"),
            ("Hi Priya I'm Sam, nice to meet you. I'm new", "Hi [NAME] I'm Sam, nice to meet you. I'm new"),
        ]:
            self.assertEqual(self.mask(text), want)

    def test_first_name_that_is_also_a_day_or_an_opener(self):
        for text, want in [
            ("Hi Sunday, saw your post", "Hi [NAME], saw your post"),
            ("Hi Sunday Oakes, saw your post", "Hi [NAME], saw your post"),
            ("Hi Sunday saw your post", "Hi [NAME] saw your post"),
            ("Hi Best, saw your post", "Hi [NAME], saw your post"),
            ("Hi Dr. Last saw your post", "Hi Dr. [NAME] saw your post"),
            ("Hi No'am saw your post", "Hi [NAME] saw your post"),
        ]:
            self.assertEqual(self.mask(text), want)

    def test_last_name_that_is_also_an_ordinary_word(self):
        for last in ("Le", "Do", "Du", "Long", "Love", "Hope", "Best"):
            for end in (", saw your post", "\nSaw your post", "! Saw your post"):
                self.assertEqual(self.mask(f"Hi Dana {last}{end}"), "Hi [NAME]" + end)
        self.assertEqual(self.mask("Hi Linh Van Le, saw your post"), "Hi [NAME], saw your post")
        self.assertEqual(self.mask("Hi Acme Team, Love how Acme ships"), "Hi [NAME], Love how Acme ships")

    def test_sentence_after_a_greeted_name_stays(self):
        for text, want in [
            ("Hi Dana Following up!", "Hi [NAME] Following up!"),
            ("Hi Dana Checking in on this.", "Hi [NAME] Checking in on this."),
            ("Hi Dana Thought of you!", "Hi [NAME] Thought of you!"),
            ("Hi Dana Sent it over", "Hi [NAME] Sent it over"),
            ("Hi Dana Oakes and team, quick one", "Hi [NAME] and team, quick one"),
        ]:
            self.assertEqual(self.mask(text), want)

    def test_a_greeted_team_is_not_masked_in_the_rest(self):
        for text, want in [
            ("Hi Acme team, Love how Acme ships", "Hi [NAME] team, Love how Acme ships"),
            ("Hi Customer Success team, how do Customer calls go? Success to you", "Hi [NAME] Success team, how do Customer calls go? Success to you"),
            ("Hi Dana and team, quick one. Talk soon Dana", "Hi [NAME] and team, quick one. Talk soon [NAME]"),
        ]:
            self.assertEqual(self.mask(text), want)

    def test_first_line_that_is_not_a_name(self):
        for text in ["Howdy,\nHowdy again", "Question,\nQuestion for you", "Update -\nUpdate is in", "Last week,\nLast one was good"]:
            self.assertEqual(self.mask(text), text)
        self.assertEqual(self.mask("Invoices,\nInvoices are on my mind"), "[NAME],\nInvoices are on my mind")  # one guess, not repeated
        self.assertEqual(self.mask("Howdy Priya,\nSaw your post"), "Howdy [NAME],\nSaw your post")

    def test_name_split_over_two_lines(self):
        self.assertEqual(self.mask("Ask Bo\nChen about it", "Bo Chen"), "Ask [NAME] about it")
        self.assertEqual(self.mask("Ask Bo  Chen about it", "Bo Chen"), "Ask [NAME] about it")
        for text, want in [
            ("Hi\nPriya,\nSaw your post", "Hi\n[NAME],\nSaw your post"),
            ("Hello\nPriya Oakes, saw your post", "Hello\n[NAME], saw your post"),
            ("Hi\nPriya\nSaw your post", "Hi\n[NAME]\nSaw your post"),
            ("Hi\nPriya saw your post", "Hi\n[NAME] saw your post"),
            ("Hi\nHey Priya hope you are well", "Hi\nHey [NAME] hope you are well"),
            ("Hi\nDear Oakes saw your post", "Hi\nDear [NAME] saw your post"),
            ("Hi\nHope, saw your post", "Hi\n[NAME], saw your post"),
            ("Hi Linh\nLe, saw your post", "Hi [NAME], saw your post"),
            ("Hi Dana\nThanks, that helps", "Hi [NAME]\nThanks, that helps"),
            ("Hi\nThanks, that helps", "Hi\nThanks, that helps"),
            ("Hi\nSaw your post, nice", "Hi\nSaw your post, nice"),
            ("Hi\n\nPriya, one more", "Hi\n\nPriya, one more"),
        ]:
            self.assertEqual(self.mask(text), want)

    def test_word_edges_by_script(self):
        for text, name, want in [
            ("\u0633\u0644\u0627\u0645\u0629 \u0633\u0644\u0627\u0645", "\u0633\u0644\u0627\u0645", "\u0633\u0644\u0627\u0645\u0629 [NAME]"),   # Arabic: the name also starts a longer word
            ("\u05d3\u05e0\u05d4 \u05d3\u05e0", "\u05d3\u05e0", "\u05d3\u05e0\u05d4 [NAME]"),                                       # Hebrew
            ("\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35\u0e2a\u0e21\u0e0a\u0e32\u0e22\u0e04\u0e23\u0e31\u0e1a", "\u0e2a\u0e21\u0e0a\u0e32\u0e22", "\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35[NAME]\u0e04\u0e23\u0e31\u0e1a"),  # Thai
            ("\u3055\u304f\u3089\u3055\u3093\u3078", "\u3055\u304f\u3089", "[NAME]\u3055\u3093\u3078"),                                      # Japanese
        ]:
            self.assertEqual(self.mask(text, name), want)

    def test_days_and_openings_are_not_names(self):
        for text in ["Friday update -\nWe shipped", "Small world,\nSaw your post", "Yesterday,\nwe shipped", "Honestly,\nI liked it", "FYI,\nwe shipped",
                     "Thanks Monday works!", "Hey Tuesday works for me"]:
            self.assertEqual(self.mask(text), text)

    def test_ordinary_words_stay(self):
        for text in ["Hey I saw your post", "Hey I'm Sam, nice to meet you", "Hi there, all good", "Hey Quick question about routing",
                     "Hi,\nSaw your post", "Hello,\nThanks for that", "Good Morning,\nQuick one", "Thanks, that helps", "Thanks Again!", "Thanks!\nSam",
                     "Happy Friday! Saw your post", "Hi, Quick question. Free?", "Hi there Quick question", "Hey What's up", "Hi team,\nSaw it",
                     "Subject: Quick question\nHi there,\nSaw it", "Best,\nSam",
                     "Hey Loving your stuff", "Hey Let me know", "Hey Curious how you handle routing", "Hello World", "I said hi Monday.",
                     "Dear Hiring Manager,", "R\u00e9sum\u00e9 attached, thanks", "I moved here from S\u00e3o Paulo",
                     "\u00dcber die L\u00f6sung reden wir Montag"]:
            self.assertEqual(self.mask(text), text)

    def test_pasted_text_end_to_end(self):
        S = OUTREACH_SCRIPTS / "voice_corpus.py"
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            pasted = td / "pasted.txt"
            pasted.write_text("Hi Priya, saw your post on routing and wanted to ask one question.\n", encoding="utf-8")
            self.assertEqual(run_py(S, "text", pasted, "--data", td / "d").returncode, 0)
            self.assertEqual(run_py(S, "scrub", "--data", td / "d").returncode, 0)
            kept = (td / "d" / "clean" / "kept.jsonl").read_text(encoding="utf-8")
            self.assertNotIn("Priya", kept)
            self.assertIn("Hi [NAME], saw", kept)


class MaskingInRealMessages(unittest.TestCase):
    """The import run on whole messages, as people paste them or as LinkedIn exports them."""

    def pasted(self, text):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "sent.txt").write_text(text, encoding="utf-8")
            for args in (("text", Path(td) / "sent.txt"), ("scrub",)):
                res = run_py(OUTREACH_SCRIPTS / "voice_corpus.py", *args, "--data", Path(td) / "d")
                self.assertEqual(res.returncode, 0, res.stderr)
            return json.loads((Path(td) / "d" / "clean" / "kept.jsonl").read_text(encoding="utf-8"))["text"]

    def exported(self, to, text, connections=(), invitations=()):
        """The clean copy of one message to one person, from a LinkedIn export, and the names put on the list."""
        with tempfile.TemporaryDirectory() as td:
            exp, data = Path(td) / "export", Path(td) / "d"
            exp.mkdir()
            for name, rows in [
                ("messages.csv", [["CONVERSATION ID", "FROM", "TO", "DATE", "SUBJECT", "CONTENT", "FOLDER"],
                                  ["c1", "Sam Rivera", to, "2026-03-02 16:10:00 UTC", "", text, "INBOX"]]),
                ("Connections.csv", [["First Name", "Last Name", "URL"], *(c.split(" ", 1) + [""] for c in connections)]),
                ("Invitations.csv", [["From", "To", "Sent At", "Message", "Direction"], *invitations]),
            ]:
                with open(exp / name, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerows(rows)
            res = run_py(OUTREACH_SCRIPTS / "voice_corpus.py", "all", exp, "--me", "Sam Rivera", "--data", data)
            self.assertEqual(res.returncode, 0, res.stderr)
            return (json.loads((data / "clean" / "kept.jsonl").read_text(encoding="utf-8").split("\n")[0])["text"],
                    (data / "names_to_mask.txt").read_text(encoding="utf-8").split("\n"))

    def test_connection_named_in_a_message(self):
        text, listed = self.exported("Priya Oakes", "Hi Priya, Dana Cole said to ask you about routing. Dana says hi. I will write again.",
                                     ["Dana Cole", "Will Marsh"])
        self.assertEqual(text, "Hi [NAME], [NAME] said to ask you about routing. [NAME] says hi. I will write again.")
        self.assertEqual(listed, ["Dana Cole", "Priya Oakes", ""])  # nobody else from the connections file is kept

    def test_connection_whose_name_is_inside_other_words(self):
        said = "I will make time. You may like the note. Will you be there? May I ask?"
        text, listed = self.exported("Priya Oakes", said, ["Will Ma", "May Li"])
        self.assertEqual(text, said)
        self.assertEqual(listed, ["Priya Oakes", ""])

    def test_connection_named_only_in_an_invitation_you_received(self):
        note = "Dana Cole said to write to you."
        for sent, want in ((["Priya Oakes", "Sam Rivera", "3/1/26, 9:00 AM", note, "INCOMING"], ["Priya Oakes", ""]),
                           (["Sam Rivera", "Priya Oakes", "3/1/26, 9:00 AM", note, "OUTGOING"], ["Dana Cole", "Priya Oakes", ""])):
            self.assertEqual(self.exported("Priya Oakes", "Saw your post on routing.", ["Dana Cole"], [sent])[1], want)

    def test_closed_account_is_not_a_name(self):
        text, _ = self.exported("LinkedIn Member", "Saw your LinkedIn post on routing and had one question.")
        self.assertEqual(text, "Saw your LinkedIn post on routing and had one question.")

    def test_greeting_on_its_own_line(self):
        for text, want in [
            ("Subject: shared inbox move\nHi Priya,\nSaw your team moved support.", "Subject: shared inbox move Hi [NAME], Saw your team moved support."),
            ("Hi Priya Oakes\nSaw your team moved support.", "Hi [NAME] Saw your team moved support."),
            ("Hey Hope\nSaw your team moved support.", "Hey [NAME] Saw your team moved support."),
            ("Hi Dr. Oakes,\nMy rent went up.\nHow is the new role?", "Hi Dr. [NAME], How is the new role?"),
        ]:
            self.assertEqual(self.pasted(text), want)

    def test_phone_numbers_with_a_country_code(self):
        self.assertEqual(self.pasted("My cell is +14155550199 or 1-415-555-0199, London is +44 20 7946 0958, up +15% since 2025."),
                         "My cell is [PHONE] or [PHONE], London is [PHONE], up +15% since 2025.")


class CopyLint(unittest.TestCase):
    LINT = REPO / "skills/organic-outreach/skills/copy-review/scripts/lint.py"

    def fails(self, channel, text):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "m.txt").write_text(text, encoding="utf-8")
            res = run_py(self.LINT, "--channel", channel, "--json", Path(td) / "m.txt")
        self.assertIn(res.returncode, (0, 1), res.stderr)
        return json.loads(res.stdout)["fails"]

    def test_a_clock_time_is_allowed_however_it_is_written(self):
        for time in ("2pm", "2:30pm", "2:30 pm", "2 p.m.", "2:30 p.m.", "2:30"):
            self.assertEqual(self.fails("nudge", f"Thanks for connecting! Does Thursday at {time} PT work?"), [], time)
        self.assertIn("S2 no concrete", " ".join(self.fails("nudge", "Thanks for connecting! Does Thursday work?")))
        self.assertIn("H2 colon", " ".join(self.fails("nudge", "One thing: does Thursday at 2:30pm PT work?")))

    def test_every_channel_the_skill_names_can_be_linted(self):
        skill = (self.LINT.parent.parent / "SKILL.md").read_text(encoding="utf-8")
        named = next(ln for ln in skill.splitlines() if ln.startswith("- `channel`: ")).split(": ", 1)[1].split(", ")
        self.assertIn("reply", named)
        for channel in named:
            self.assertIn("H1 em dash found (1x)", self.fails(channel, "Saw your post \u2014 how did routing go?"))

    def test_nudge_that_asks_for_minutes_again(self):
        for ask in ("15 minutes", "15-minute call", "15min"):
            self.assertIn("S2 repeats", " ".join(self.fails("nudge", f"Thanks for connecting! Got a {ask} Thursday at 2pm PT?")), ask)


class DataFolderStaysOutOfGit(unittest.TestCase):
    def test_new_folder_ignores_itself(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            subprocess.run(["git", "init", "-q", str(td)], check=True)
            (td / "sent.txt").write_text("Hi Priya, saw your post on routing.\n", encoding="utf-8")
            res = run_py(OUTREACH_SCRIPTS / "voice_corpus.py", "text", td / "sent.txt", "--data", td / "my-data", cwd=td)
            self.assertEqual(res.returncode, 0, res.stderr)
            seen = subprocess.run(["git", "status", "--short", "-uall"], cwd=td, text=True, capture_output=True, check=True).stdout
            self.assertNotIn("my-data", seen)

    def test_folder_that_holds_only_the_zip(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "private"
            data.mkdir()
            shutil.make_archive(str(data / "export"), "zip", REPO / "skills" / "organic-outreach" / "example" / "sample-export")
            res = run_py(OUTREACH_SCRIPTS / "voice_corpus.py", "all", data / "export.zip", "--data", data)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("*", (data / ".gitignore").read_text(encoding="utf-8").splitlines())

    def test_subject_lines_are_masked(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "work"
            work.mkdir()
            row = {"id": "1", "text": "Saw your post on routing and had one question.", "counterpart_names": ["Priya Oakes"],
                   "meta": {"subject": "Priya, one question for priya@oakes.example"}}
            (work / "linkedin.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
            self.assertEqual(run_py(OUTREACH_SCRIPTS / "voice_corpus.py", "scrub", "--data", td).returncode, 0)
            kept = json.loads((Path(td) / "clean" / "kept.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(kept["meta"]["subject"], "[NAME], one question for [EMAIL]")

    def test_folder_in_use_is_left_alone(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "sent.txt").write_text("Hi Priya, saw your post on routing.\n", encoding="utf-8")
            run_py(OUTREACH_SCRIPTS / "voice_corpus.py", "text", td / "sent.txt", "--data", td, cwd=td)
            self.assertFalse((td / ".gitignore").exists())


class ShiftedRow(unittest.TestCase):
    """One unquoted comma gives a row more cells than the header. Writing the list back used to stop halfway and lose every later row."""

    def test_accounts_file_is_left_whole(self):
        with tempfile.TemporaryDirectory() as td:
            accounts = Path(td) / "accounts.csv"
            lines = (TAM_EXAMPLE / "input" / "accounts.csv").read_text(encoding="utf-8").splitlines()
            lines[4] += ",stray"
            accounts.write_text("\n".join(lines) + "\n", encoding="utf-8")
            before = accounts.read_bytes()
            model = ("--model", TAM_EXAMPLE / "model_v3.json")
            for res in (
                run_py(TAM_SCRIPTS / "score.py", *model, "--file", accounts, "--as-of", "2026-01-15", "--write"),
                run_py(TAM_SCRIPTS / "apply_evidence.py", *model, "--extractions", TAM_EXAMPLE / "input" / "extractions.csv",
                       "--pages", TAM_EXAMPLE / "input" / "pages", "--accounts", accounts,
                       "--evidence-out", Path(td) / "evidence.csv", "--report", Path(td) / "report.csv"),
            ):
                self.assertEqual(accounts.read_bytes(), before)
                self.assertEqual(res.returncode, 1)
                self.assertIn("line 5 has more cells than the header", res.stderr)

    def test_empty_cells_past_the_header_are_fine(self):
        with tempfile.TemporaryDirectory() as td:
            accounts = Path(td) / "accounts.csv"
            lines = (TAM_EXAMPLE / "input" / "accounts.csv").read_text(encoding="utf-8").splitlines()
            lines[4] += ",,"
            accounts.write_text("\n".join(lines) + "\n", encoding="utf-8")
            res = run_py(TAM_SCRIPTS / "score.py", "--model", TAM_EXAMPLE / "model_v3.json", "--file", accounts, "--as-of", "2026-01-15", "--write")
            self.assertEqual(res.returncode, 0, res.stderr)
            with open(accounts, newline="", encoding="utf-8") as f:
                self.assertEqual(len(list(csv.DictReader(f))), len(lines) - 1)


class PageOnASubdomain(unittest.TestCase):
    def test_careers_page_read_in_a_browser_counts_for_the_company(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            words = "We have 9 open support roles in Denver"
            (td / "saved.txt").write_text(f"Careers\n{words} and one shared inbox.\n", encoding="utf-8")
            for host in ("careers.brightpath-crm.example", "notbrightpath-crm.example"):
                res = run_py(TAM_SCRIPTS / "fetch_pages.py", "--import-text", td / "saved.txt", "--url", f"https://{host}/jobs", "--out", td / "pages")
                self.assertEqual(res.returncode, 0, res.stderr)
            with open(td / "accounts.csv", "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows([["domain", "open_support_roles", "page_read"], ["brightpath-crm.example", "", ""], ["quaystack.example", "", ""]])
            with open(td / "x.jsonl", "w", encoding="utf-8") as f:
                for host in ("careers.brightpath-crm.example", "notbrightpath-crm.example"):
                    f.write(json.dumps({"domain": "brightpath-crm.example", "field": "open_support_roles", "value": "9", "quote": words,
                                        "url": f"https://{host}/jobs", "confidence": "high"}) + "\n")
            res = run_py(TAM_SCRIPTS / "apply_evidence.py", "--model", TAM_EXAMPLE / "model_v3.json", "--extractions", td / "x.jsonl", "--pages", td / "pages",
                         "--accounts", td / "accounts.csv", "--evidence-out", td / "e.csv", "--report", td / "r.csv")
            self.assertEqual(res.returncode, 0, res.stderr)
            with open(td / "r.csv", newline="", encoding="utf-8") as f:
                self.assertEqual([r["status"] for r in csv.DictReader(f)], ["applied (was 'blank')", "rejected: page belongs to another domain"])
            with open(td / "accounts.csv", newline="", encoding="utf-8") as f:
                self.assertEqual([(r["open_support_roles"], r["page_read"]) for r in csv.DictReader(f)], [("9", "yes"), ("", "")])

    def test_page_of_a_subdomain_that_has_its_own_row(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "saved.txt").write_text("Careers\nWe have 9 open support roles in Leeds and one shared inbox.\n", encoding="utf-8")
            (td / "x.jsonl").write_text("", encoding="utf-8")
            for host, want in (("uk.acme.example", ["", "yes"]), ("jobs.uk.acme.example", ["", "yes"]), ("careers.acme.example", ["yes", ""])):
                pages = td / host
                res = run_py(TAM_SCRIPTS / "fetch_pages.py", "--import-text", td / "saved.txt", "--url", f"https://{host}/jobs", "--out", pages)
                self.assertEqual(res.returncode, 0, res.stderr)
                with open(td / "accounts.csv", "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerows([["domain", "page_read"], ["acme.example", ""], ["uk.acme.example", ""]])
                res = run_py(TAM_SCRIPTS / "apply_evidence.py", "--model", TAM_EXAMPLE / "model_v3.json", "--extractions", td / "x.jsonl", "--pages", pages,
                             "--accounts", td / "accounts.csv", "--evidence-out", td / "e.csv", "--report", td / "r.csv")
                self.assertEqual(res.returncode, 0, res.stderr)
                with open(td / "accounts.csv", newline="", encoding="utf-8") as f:
                    self.assertEqual([r["page_read"] for r in csv.DictReader(f)], want, host)

    def test_quote_from_a_subdomain_that_has_its_own_row(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            words = "We have 9 open support roles in Leeds"
            (td / "saved.txt").write_text(f"Careers\n{words} and one shared inbox.\n", encoding="utf-8")
            res = run_py(TAM_SCRIPTS / "fetch_pages.py", "--import-text", td / "saved.txt", "--url", "https://uk.acme.example/jobs", "--out", td / "pages")
            self.assertEqual(res.returncode, 0, res.stderr)
            with open(td / "accounts.csv", "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows([["domain", "open_support_roles"], ["acme.example", ""], ["uk.acme.example", ""]])
            with open(td / "x.jsonl", "w", encoding="utf-8") as f:
                for domain in ("acme.example", "uk.acme.example"):
                    f.write(json.dumps({"domain": domain, "field": "open_support_roles", "value": "9", "quote": words,
                                        "url": "https://uk.acme.example/jobs", "confidence": "high"}) + "\n")
            res = run_py(TAM_SCRIPTS / "apply_evidence.py", "--model", TAM_EXAMPLE / "model_v3.json", "--extractions", td / "x.jsonl", "--pages", td / "pages",
                         "--accounts", td / "accounts.csv", "--evidence-out", td / "e.csv", "--report", td / "r.csv")
            self.assertEqual(res.returncode, 0, res.stderr)
            with open(td / "r.csv", newline="", encoding="utf-8") as f:
                self.assertEqual([r["status"] for r in csv.DictReader(f)], ["rejected: page belongs to another domain", "applied (was 'blank')"])


class SeparationCheck(unittest.TestCase):
    """--groups decides whether tuning is done, so it must not pass when it compared nothing."""

    def groups(self, rename, scored=True):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "test_set.csv"
            with open(TAM_EXAMPLE / "input" / "accounts.csv", newline="", encoding="utf-8") as fh:
                rows = [r for r in csv.DictReader(fh) if r["test_group"]]
            for r in rows:
                r["test_group"] = rename(r["test_group"])
            with open(f, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            args = ("--model", TAM_EXAMPLE / "model_v3.json", "--file", f, "--as-of", "2026-01-15")
            if scored:
                self.assertEqual(run_py(TAM_SCRIPTS / "score.py", *args, "--write").returncode, 0)
            return run_py(TAM_SCRIPTS / "score.py", *args, "--groups")

    def test_groups_that_separate_pass(self):
        for rename in (str, str.title):
            res = self.groups(rename)
            self.assertEqual(res.returncode, 0, res.stdout)
            self.assertIn("strong: 65.0", res.stdout)

    def test_nothing_to_compare_does_not_pass(self):
        for rename in (lambda g: "", lambda g: "strong", lambda g: "tier 1"):
            res = self.groups(rename)
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertNotIn("PASS", res.stdout)
        res = self.groups(str, scored=False)
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("no scored set", res.stdout)


class SystemEncoding(unittest.TestCase):
    def test_rank_sample_writes_utf8_whatever_the_system_uses(self):
        """Windows does not default to UTF-8, so a name like Café or Łódź broke the file or the next step."""
        with tempfile.TemporaryDirectory() as td:
            ex, td = REPO / "skills" / "tam-builder" / "sample" / "example", Path(td)
            data = json.loads((ex / "accounts_in.json").read_text(encoding="utf-8"))
            data["accounts"][0]["n"] += " \u0141\u00f3d\u017a"
            (td / "in.json").write_text(json.dumps(data), encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(ex.parent / "rank_sample.py"), "--rules", str(ex / "rules.json"), "--accounts", str(td / "in.json"), "--out", str(td / "out.json")],
                env={**os.environ, "LC_ALL": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}, text=True, capture_output=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("\u0141\u00f3d\u017a", (td / "out.json").read_text(encoding="utf-8"))


class ReadmeNumbers(unittest.TestCase):
    def test_customer_test_result_matches_the_example(self):
        got = json.loads((REPO / "skills/tam-builder/sample/example/customer_test.json").read_text(encoding="utf-8"))
        for readme in (REPO / "README.md", REPO / "skills/tam-builder/README.md"):
            text = readme.read_text(encoding="utf-8")
            self.assertIn(f"the score gets {got['share']}%", text)
            self.assertIn(f"size alone gets {got['size_share']}%", text)


if __name__ == "__main__":
    unittest.main()
