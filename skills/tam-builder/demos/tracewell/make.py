#!/usr/bin/env python3
"""make.py: build the Tracewell demo from companies.txt. Standard library only, same output every run.

    python3 make.py

Tracewell and every company, domain, quote and number in companies.txt are invented. This writes accounts.csv and
evidence.csv, scores them with the skill's own score.py, names a likely owner from the model's rules, then builds the page:
companies.txt -> accounts.csv, evidence.csv -> score.py -> from_tam.py (design/data.json) -> build.py (ranked.html)
"""
import csv, json, re, subprocess, sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
KIT = HERE.parent.parent
AS_OF = "2026-12-01"
sys.dont_write_bytecode = True
sys.path.insert(0, str(KIT / "scripts"))
from brief_facts import owner  # noqa: E402

FLAGS = ["public_incident", "new_data_leader", "funding_12m"]
VALUES = {"orchestration": {"cron": "homegrown_cron", "managed": "managed_orchestrator", "none": "none_found"}}
INDUSTRIES = {"saas", "fintech", "marketplace", "health_tech", "media"}


def run(*a):
    r = subprocess.run([sys.executable, "-B", *map(str, a)], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    if r.returncode:
        raise SystemExit(1)


def load(path):
    rows, evidence, wrong = [], [], []
    for block in re.split(r"\n\s*\n", re.sub(r"(?m)^#.*\n?", "", path.read_text(encoding="utf-8")).strip()):
        head, *lines = block.splitlines()
        name, city, ind, staff, team, pipes, cloud, orch, roles, read, *out = (x.strip() for x in head.split("|"))
        site = re.sub(r"[^a-z0-9]", "", name.lower()) + ".example"
        known = lambda v: "" if v == "-" else v
        roles, _, posted = known(roles).partition("@")
        r = {"domain": site, "company": name, "hq_city": city, "industry": ind, "employees": known(staff), "data_team": known(team), "pipelines": known(pipes),
             "cloud_warehouse": known(cloud), "orchestration": VALUES["orchestration"].get(orch, ""), "open_data_roles": roles, "last_job_post": posted,
             **{f: "no" if read == "yes" else "" for f in FLAGS}, "page_read": read, "exclusion_reason": out[0] if out else ""}
        for line in lines:
            if line.startswith("why: "):
                r["why_line"] = line[5:]
            elif line.startswith("seller: "):
                r["why_seller"] = line[8:]
            else:
                where, text = line.split(" :: ")
                field, date, source = where.split()
                if field in FLAGS:
                    r[field] = "yes"
                if field == "open_data_roles":
                    r["last_job_post"] = date
                evidence.append({"domain": site, "field": field, "value": r[field], "quote": text, "url": f"https://{site if source[0] == '/' else ''}{source}", "read_on": AS_OF,
                                 "confidence": "medium" if source[0] != "/" else "high", "event_date": known(date)})
                if not 6 <= len(text.split()) <= 26:
                    wrong.append(f"{name}: a quote of {len(text.split())} words")
        if ind not in INDUSTRIES or len(r["why_line"]) > 75 or r["why_line"].endswith(".") or not r["why_seller"].endswith("."):
            wrong.append(f"{name}: check industry, why ({len(r['why_line'])} characters) and seller")
        if roles not in ("", "0") and not r["last_job_post"]:
            wrong.append(f"{name}: open roles with no date")
        rows.append(r)
    names = [r["domain"] for r in rows]
    wrong += [f"{n} appears twice" for n in set(names) if names.count(n) > 1]
    if wrong:
        raise SystemExit("companies.txt:\n- " + "\n- ".join(wrong))
    return rows, evidence


def save(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# ---- small invented icons: one drawing per company, from plain shapes ----
INKS = [("#12355b", "#ffd447"), ("#e4572e", "#fff4e6"), ("#ffffff", "#2f6f4f"), ("#6b2fb3", "#f7e9ff"), ("#0f766e", "#e6fff8"), ("#f4c430", "#1b1b1e"), ("#1b1b1e", "#ff8fab"), ("#ffffff", "#d7263d"),
        ("#2456e6", "#ffffff"), ("#ffd9c2", "#8a2d0b"), ("#205c3b", "#b9f28c"), ("#ffffff", "#2456e6"), ("#8b1e3f", "#ffc6d9"), ("#cfe8ff", "#12355b"), ("#3a3a3f", "#7fe3ff"), ("#fff1b8", "#6b2fb3")]
DRAW = ["<path d='M7 21V11l9-5 9 5v10l-9 5z' fill='{b}'/>", "<circle cx='16' cy='16' r='7' fill='none' stroke='{b}' stroke-width='5'/>", "<path d='M8 23 16 8l8 15z' fill='{b}'/>",
        "<path d='M8 10h16M8 16h16M8 22h9' stroke='{b}' stroke-width='4'/>", "<path d='M8 24V8h8a5 5 0 0 1 0 10H8' fill='none' stroke='{b}' stroke-width='4'/>", "<circle cx='11' cy='16' r='5' fill='{b}'/><circle cx='22' cy='16' r='5' fill='{b}' opacity='.6'/>",
        "<path d='M16 6v20M6 16h20' stroke='{b}' stroke-width='5'/>", "<path d='M6 20c4-10 7-10 10-4s6 6 10-4' fill='none' stroke='{b}' stroke-width='4'/>", "<path d='M8 8h7v7H8zM17 17h7v7h-7z' fill='{b}'/><path d='M17 8h7v7h-7z' fill='{b}' opacity='.5'/>",
        "<path d='M16 6a10 10 0 0 1 0 20z' fill='{b}'/><circle cx='16' cy='16' r='10' fill='none' stroke='{b}' stroke-width='3'/>", "<path d='M9 9l14 14M23 9 9 23' stroke='{b}' stroke-width='4.500'/>", "<path d='M9 24V13m7 11V8m7 16v-7' stroke='{b}' stroke-width='5'/>",
        "<path d='M16 6l3 7 7 3-7 3-3 7-3-7-7-3 7-3z' fill='{b}'/>", "<path d='M8 14a8 8 0 0 1 16 0v10H8z' fill='{b}'/>", "<path d='M7 9h18v11H15l-5 5v-5H7z' fill='{b}'/>", "<path d='M10 7v18l13-9z' fill='{b}'/>"]
FRAME = ["<rect width='32' height='32' fill='{a}'/>", "<rect width='32' height='32' rx='7' fill='{a}'/>", "<circle cx='16' cy='16' r='16' fill='{a}'/>"]


def icons(rows):
    got = {}
    for i, r in enumerate(rows):
        a, b = INKS[(i * 7 + i // 16) % len(INKS)]
        svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>" + (FRAME[(i * 2 + i // 5) % 3] + DRAW[(i * 5 + i // 16 * 3) % len(DRAW)]).format(a=a, b=b) + "</svg>"
        got[r["domain"]] = "data:image/svg+xml," + quote(svg, safe=" ='/:().,-<>").replace("<", "%3C").replace(">", "%3E")
    return got


def main():
    rows, evidence = load(HERE / "companies.txt")
    accounts, ev = HERE / "accounts.csv", HERE / "evidence.csv"
    save(accounts, rows)
    save(ev, evidence)
    run(KIT / "scripts/score.py", "--model", HERE / "model.json", "--file", accounts, "--as-of", AS_OF, "--write")
    model = json.loads((HERE / "model.json").read_text(encoding="utf-8"))
    rows = list(csv.DictReader(open(accounts, newline="", encoding="utf-8")))
    for r in rows:
        r["S1-scored_on"] = AS_OF  # score.py stamps the day it runs; the demo keeps the day the data was read
        o = owner(r, model["owner_rules"]) if r["S1-band"] in model["brief"]["scope_bands"] + ["cold"] else {}
        r["owner"], r["champion"], r["owner_basis"] = o.get("owner", ""), o.get("champion", ""), o.get("basis", "")
    save(accounts, rows)
    design = HERE / "design"
    (design / "icons.json").write_text(json.dumps(icons(rows), indent=0) + "\n", encoding="utf-8")
    run(KIT / "page/from_tam.py", "--model", HERE / "model.json", "--file", accounts, "--evidence", ev, "--page", design / "page.json", "--out", design / "data.json")
    if "--data" not in sys.argv:
        run(KIT / "page/build.py", design, "--out", HERE / "ranked.html")


if __name__ == "__main__":
    main()
