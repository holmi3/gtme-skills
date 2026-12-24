#!/usr/bin/env python3
"""make.py: build the Dispatchly demo from contractors.py. Standard library only, same output every time.

    python3 make.py

Dispatchly (scheduling and dispatch for home-services contractors) is invented, and so is every company, .example domain,
quote and number. It writes accounts.csv and evidence.csv, scores them with ../../scripts/score.py, fills the likely
owner from the model's owner_rules, then builds ranked.html with the page kit in ../../page.
"""
import csv, json, subprocess, sys

if any(x in ("-h", "--help") for x in sys.argv[1:]):
    print((__doc__ or "").strip())
    sys.exit(0)
from pathlib import Path

HERE = Path(__file__).resolve().parent
S, KIT, D = HERE.parents[1] / "scripts", HERE.parents[1] / "page", HERE / "design"
sys.path[:0] = [str(S), str(HERE)]
from brief_facts import owner  # noqa: E402
from score import read, write  # noqa: E402
from contractors import C  # noqa: E402
from icons import icon  # noqa: E402

AS_OF = "2026-12-01"
TOOL = {"W": "whiteboard_phone", "D": "legacy_desktop", "N": "none_found", "": ""}
yn = lambda v: "yes" if v else "no"


def run(*a):
    r = subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    if r.returncode:
        raise SystemExit(1)


def domain(name):
    d = name.lower().replace("&", "and").replace(" ", "-") + ".example"
    return d.replace("-co.example", ".example")


def save(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def inline_street():
    """The site and the page are drawn by the same code: design/street.js goes into the site, and ahead of page.js in look.js."""
    street, site = (D / "street.js").read_text(encoding="utf-8"), HERE / "site" / "index.html"
    html = site.read_text(encoding="utf-8")
    head, tail = html.split("/*STREET*/\n")[0], html.split("/*END STREET*/")[1]
    save(site, f"{head}/*STREET*/\n{street}/*END STREET*/{tail}")
    save(D / "look.js", "/* Written by make.py from street.js and page.js. */\n" + street + (D / "page.js").read_text(encoding="utf-8"))


rows, ev = [], []
for (name, state, trade, tech, locs, res, tool, book, roles, post, leader, joined, seen, out, why, seller, lines) in C:
    dom, known = domain(name), bool(seen)
    row = {"domain": dom, "company": name, "hq_state": state, "trade": trade, "technicians": tech or "", "locations": locs or "", "residential": yn(res),
           "dispatch_tool": TOOL[tool], "online_booking": yn(book), "open_tech_roles": roles if known else "", "last_job_post": post,
           "new_ops_leader": yn(leader) if known else "", "acquired_12m": yn(joined) if known else "", "page_read": yn(seen), "exclusion_reason": out,
           "why_line": why, "why_seller": seller}
    rows.append(row)
    for field, quote, page, date, conf in lines:
        url = "https:" + page if page.startswith("//") else f"https://{dom}/{page}"
        ev.append({"domain": dom, "field": field, "value": row[field], "quote": quote, "url": url, "read_on": AS_OF, "confidence": conf, "event_date": date})
assert len({r["domain"] for r in rows}) == len(rows), "a domain is used twice"
write(HERE / "accounts.csv", rows, list(rows[0]))
write(HERE / "evidence.csv", ev, list(ev[0]))

run(S / "score.py", "--model", HERE / "model.json", "--file", HERE / "accounts.csv", "--as-of", AS_OF, "--write")
rows, cols = read(HERE / "accounts.csv")
rules = json.loads((HERE / "model.json").read_text(encoding="utf-8"))["owner_rules"]
for r in rows:
    o = owner(r, rules) if r["band"] in ("hot", "warm", "cold") else {"owner": "", "basis": ""}
    r.update({"S1-scored_on": AS_OF, "owner": o["owner"], "owner_basis": o["basis"]})
write(HERE / "accounts.csv", rows, cols + ["owner", "owner_basis"])

(D / "icons.json").write_text(json.dumps({r["domain"]: icon(r["company"]) for r in rows}, indent=0) + "\n", encoding="utf-8")
inline_street()
run(KIT / "from_tam.py", "--model", HERE / "model.json", "--file", HERE / "accounts.csv", "--evidence", HERE / "evidence.csv", "--page", D / "page.json", "--out", D / "data.json")
run(KIT / "build.py", D, "--out", HERE / "ranked.html")
