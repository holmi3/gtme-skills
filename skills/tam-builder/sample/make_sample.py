#!/usr/bin/env python3
"""make_sample.py: one command from researched rows to a tested page. Run it after every change. It stops at the first problem and says what to fix.

    python3 make_sample.py <company-folder> --seller acme.example [--data]

--data stops after the scoring, before there is a design. The folder holds:
  accounts_in.json, rules.json, page.json   the rows, the score and the page settings (formats: example/)
  customers.json                            optional: the seller's customers and others like them, to test the score (customer_test.py)
  pages/                                    saved source pages, from ../scripts/fetch_pages.py
  design/                                   design.json, words.json, look.css, screen.html, look.js, fonts/ (../page/README.md)
--data holds the customer rows to their pages but does not score them, because the points can still change.
It writes accounts.json, customer_test.json, icons.json, design/data.json, ranked.html and shots/. With study/desktop-1.png, the screenshots
come with a side-by-side sheet.
"""
import argparse, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE.parent / "page"
sys.path.insert(0, str(HERE.parent / "scripts"))
from fetch_pages import root_domain  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--seller", required=True, help="the seller's own domain; its saved pages list its customers")
    ap.add_argument("--names", type=Path, help="a private file of people's names that must not appear in URLs (see rank_sample.py)")
    ap.add_argument("--data", action="store_true", help="stop after the scoring")
    a = ap.parse_args()
    folder, py = a.folder.resolve(), sys.executable
    steps = [("rows against their saved pages", [py, HERE / "check_rows.py", "--accounts", "accounts_in.json", "--pages", "pages", "--seller", root_domain(a.seller)]),
             ("scores and order", [py, HERE / "rank_sample.py", "--rules", "rules.json", "--accounts", "accounts_in.json", "--out", "accounts.json"] + (["--names", a.names.resolve()] if a.names else []))]
    test = (folder / "customers.json").exists()
    if test:
        steps.append(("the score on the seller's own customers", [py, HERE / "customer_test.py", "--customers", "customers.json", "--accounts", "accounts_in.json", "--rules", "rules.json", "--pages", "pages",
                      "--seller", root_domain(a.seller)] + (["--rows"] if a.data else ["--out", "customer_test.json"])))
    needs = ["accounts_in.json", "rules.json", "pages"]
    if not a.data:
        study = folder / "study" / "desktop-1.png"
        needs += ["page.json", "design"]
        steps += [("company icons", [py, HERE / "fetch_icons.py", "--accounts", "accounts_in.json", "--out", "icons.json"]),
                  ("page data", [py, PAGE / "from_sample.py", "--accounts", "accounts.json", "--rules", "rules.json", "--page", "page.json", "--out", "design/data.json"]),
                  ("build", [py, PAGE / "build.py", "design", "--out", "ranked.html"]),
                  ("page tests at five widths", ["node", PAGE / "tests.js", "ranked.html"]),
                  ("unfinished-looking parts", ["node", PAGE / "finish.js", "ranked.html"]),
                  ("screenshots", ["node", PAGE / "shots.js", "ranked.html", "shots"] + (["--beside", study] if study.exists() else []))]
    missing = [f for f in needs if not (folder / f).exists()]
    if missing:
        sys.exit(f"{folder} has no {', '.join(missing)}")
    if not a.data and not shutil.which("node"):
        sys.exit("The page tests need Node with Playwright. Install them, or stop after the scores with --data.")
    if not test:
        print("warning: no customers.json, so nobody tests the score on companies the seller already sells to (customer_test.py)")
    for name, cmd in steps:
        print(f"\n== {name}", flush=True)
        if name == "page data" and test:
            cmd = cmd + ["--test", "customer_test.json"]
        if subprocess.run([str(c) for c in cmd], cwd=folder).returncode:
            sys.exit(f"\nStopped at: {name}. Fix what it lists and run this again.")
    print("\nThe rows are checked and scored. Next: the design." if a.data else "\nEvery script passes. Now look at every picture in shots/, then ask for the two fresh reviews.")


if __name__ == "__main__":
    main()
