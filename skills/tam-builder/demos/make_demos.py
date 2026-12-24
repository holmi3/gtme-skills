#!/usr/bin/env python3
"""make_demos.py: build the Binwright demo, the working page on 1,800 invented accounts. Standard library only.

    python3 make_demos.py

Binwright (bin slotting software for mid-size distributors) is made up, and so is every company, .example domain and
number. Its page is the working page from scripts/render_page.py in the built-in canvas look, with both charts, the
scoring graph and a score history of four logged runs. Rows come from a seeded random generator and the briefs from a
template, so this shows the scoring, brief check and page, not the page reading in stages 0 and 3 (see ../example/).
The other demos show the page a client sees, each in its own design. Each has its own script: demos/<name>/make.py.
"""
import csv, json, random, subprocess, sys

if any(x in ("-h", "--help") for x in sys.argv[1:]):
    print((__doc__ or "").strip())
    sys.exit(0)
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = HERE.parent / "scripts"
OUT = HERE
AS_OF = "2026-01-15"

def run(*a):
    r = subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr); raise SystemExit(1)
    return r.stdout

def bands(col, label, steps, **kw):
    return {"type": "bands", "column": col, "label": label, "steps": steps, **kw}

def mp(col, label, points, names):
    return {"type": "map", "column": col, "label": label, "points": points, "names": names}

def flag(col, label, pts):
    return {"type": "flag", "column": col, "label": label, "points": pts}

# ---------------- Binwright, in the built-in canvas look ----------------
# Binwright (made up) sells bin slotting and pick-path software to mid-size distributors. Four parts: is it the right
# kind of operation (fit), how much it needs it (need), is it changing now (timing), and is there a way in (access).
# Every company, domain and number is invented. Owners are job titles only, never people.
C_MODEL = {
  "name": "Binwright model v1.1 (invented demo)", "key": "domain",
  "parts": {
    "fit": {"max": 40, "unknown_note": "no site or size data", "question": "is it the right kind of distributor?", "rules": [
      mp("industry", "what they distribute", {"industrial": 14, "electrical": 14, "auto_parts": 12, "medical": 12, "food_bev": 8, "home_goods": 8, "apparel": 4},
         {"industrial": "industrial supplies", "electrical": "electrical supplies", "auto_parts": "auto parts", "medical": "medical supplies",
          "food_bev": "food and drink", "home_goods": "home goods", "apparel": "apparel"}),
      bands("warehouses", "warehouses", [{"min": 5, "points": 14}, {"min": 3, "points": 12}, {"min": 2, "points": 8}, {"min": 1, "max": 1, "points": 4}]),
      bands("employees", "company size", [{"min": 50, "max": 199, "points": 6}, {"min": 200, "max": 999, "points": 12},
             {"min": 1000, "max": 2999, "points": 8}, {"min": 3000, "points": 3}])]},
    "need": {"max": 25, "unknown_note": "no catalog or system data", "question": "how much do they need it?", "rules": [
      bands("sku_count", "items in the catalog", [{"min": 50000, "points": 13}, {"min": 20000, "points": 10}, {"min": 5000, "points": 6}]),
      mp("system", "how stock is tracked", {"spreadsheets": 12, "erp_module": 10, "legacy_wms": 8, "cloud_wms": 3},
         {"spreadsheets": "spreadsheets", "erp_module": "the ERP's stock module", "legacy_wms": "an older warehouse system", "cloud_wms": "a modern cloud warehouse system"})]},
    "timing": {"max": 20, "unknown_note": "no posts or news found", "question": "is something changing now?", "rules": [
      bands("ops_posts_90d", "warehouse ops posts, last 90 days", [{"min": 5, "points": 8}, {"min": 3, "points": 6}, {"min": 1, "points": 3}],
            recency={"column": "last_post", "multipliers": [[45, 1.0], [90, 0.75], [None, 0.4]]}),
      flag("new_site_24m", "opened a new warehouse in the last 2 years", 8),
      flag("same_day_promise", "promises same-day shipping", 4)]},
    "access": {"max": 15, "unknown_note": "no way in found", "question": "is there a way in?", "rules": [
      flag("partner_erp", "runs an ERP Binwright connects to", 6),
      flag("came_to_webinar", "someone came to a Binwright webinar", 5),
      flag("trade_show", "exhibits at the same trade show", 4)]}},
  "disqualify": [{"column": "exclusion_reason", "op": "nonblank", "reason": "from_column"}],
  "confidence": {"read_column": "site_read", "min_known_parts": 3,
                 "quotable": [{"column": "new_site_24m", "op": "eq", "value": "yes"}]},
  "bands": {"hot": 70, "warm": 60},
  "chart": {"slice_by": "industry", "slice_label": "what they distribute"},
  "owner_rules": [
    {"when": [{"column": "employees", "op": "lt", "value": 200}], "owner": "COO", "champion": "warehouse manager",
     "basis": "at under 200 people the COO runs the warehouses [assumption]"},
    {"when": [{"column": "warehouses", "op": "gte", "value": 3}], "owner": "VP of Distribution", "champion": "director of warehouse operations",
     "basis": "multi-site distributors have a distribution lead [assumption]"},
    {"when": [], "owner": "VP of Operations", "champion": "inventory control manager", "basis": "stock accuracy sits with operations [assumption]"}],
  "brief": {"scope_bands": ["hot", "warm"], "min_words": 30, "max_words": 90,
    "fields": {"industry": "what they distribute", "hq": "headquarters", "employees": "people", "warehouses": "warehouses",
               "sku_count": "items in the catalog", "system": "how stock is tracked", "ops_posts_90d": "warehouse ops posts, last 90 days",
               "new_site_24m": "new warehouse in the last 2 years", "same_day_promise": "same-day shipping", "partner_erp": "runs a partner ERP",
               "came_to_webinar": "came to a webinar", "trade_show": "same trade show"},
    "value_labels": {"industry": {"industrial": "industrial supplies", "electrical": "electrical supplies", "auto_parts": "auto parts", "medical": "medical supplies",
                                  "food_bev": "food and drink", "home_goods": "home goods", "apparel": "apparel"},
                     "system": {"spreadsheets": "spreadsheets", "erp_module": "the ERP's stock module", "legacy_wms": "an older warehouse system", "cloud_wms": "a modern cloud warehouse system"}},
    "banned": ["score", "points", "band", "tier", "our", "we", "S1-"]}}
# v1 gave single-warehouse distributors no points; v1.1 gives them some after sales calls showed big single-site catalogs buy too
C_V1 = json.loads(json.dumps(C_MODEL))
C_V1["name"] = "Binwright model v1 (invented demo)"
C_V1["parts"]["fit"]["rules"][1]["steps"][3]["points"] = 0

# 1,800 invented distributors: names are built from made-up word parts, so the demo looks like a real list.
C_A = ["Lumen", "Quarry", "Tide", "Brass", "Moss", "Orbit", "Kestrel", "Halyard", "Sundial", "Fern", "Copper", "Ink", "Drift", "North",
       "Glass", "Tall", "Pebble", "Wax", "Red", "Mari", "Cinder", "Blue", "Hollow", "Quiet", "Salt", "Lark", "Ember", "True", "Vellum",
       "Grist", "Starling", "Thorn", "Plover", "Wren", "Ash", "Moon", "River", "Cobalt", "Juniper", "Maple", "Granite", "Harbor",
       "Prairie", "Canyon", "Birch", "Cedar", "Falcon", "Heron", "Iron", "Amber"]
C_B = ["field", "stone", "line", "ridge", "well", "gate", "wood", "dale", "brook", "point", "haven", "crest", "mark", "fold"]
C_C = {"industrial": ["Industrial Supply", "Industrial", "Fasteners", "Tool Supply"], "electrical": ["Electric Supply", "Electrical", "Wire & Cable"],
       "auto_parts": ["Auto Parts", "Parts Co", "Motor Supply"], "medical": ["Medical Supply", "Health Supply", "Lab Supply"],
       "food_bev": ["Foods", "Provisions", "Beverage"], "home_goods": ["Home Goods", "Housewares", "Home Supply"], "apparel": ["Apparel", "Uniform Supply", "Outfitters"]}
C_IND = list(C_C)
C_HQ = ["Columbus", "Memphis", "Reno", "Indianapolis", "Dallas", "Atlanta", "Kansas City", "Allentown", "Ontario, California", "Louisville",
        "Phoenix", "Charlotte", "Denver", "Salt Lake City", "Nashville", "Fort Worth", "Harrisburg", "Joliet", "Savannah", "Stockton"]
C_N = 1800

def c_rows(rng):
    rows, seen = [], set()
    while len(rows) < C_N:
        ind = rng.choices(C_IND, weights=[24, 16, 14, 12, 14, 12, 8])[0]
        name = f"{rng.choice(C_A)}{rng.choice(C_B)} {rng.choice(C_C[ind])}"
        dom = name.lower().replace("&", "and").replace(" ", "") + ".example"
        if dom in seen:
            continue
        seen.add(dom)
        emp = int(rng.lognormvariate(5.6, 0.9))
        emp = max(40, min(9000, emp))
        wh = 1 if emp < 120 else rng.choices([1, 2, 3, 4, 6, 9], weights=[30, 26, 18, 12, 9, 5])[0]
        rows.append({"domain": dom, "company": name, "hq": rng.choice(C_HQ), "industry": ind, "employees": emp, "warehouses": wh,
          "sku_count": rng.choice([1500, 4000, 8000, 15000, 25000, 40000, 70000, 120000]),
          "system": rng.choices(["spreadsheets", "erp_module", "legacy_wms", "cloud_wms"], weights=[14, 34, 30, 22])[0],
          "ops_posts_90d": rng.choices([0, 1, 2, 3, 4, 6, 9], weights=[34, 22, 16, 11, 8, 6, 3])[0],
          "last_post": rng.choice(["2026-01-08", "2025-12-20", "2025-11-05", "2025-09-14"]),
          "new_site_24m": rng.choices(["yes", "no"], weights=[22, 78])[0], "same_day_promise": rng.choice(["yes", "no", "no", ""]),
          "partner_erp": rng.choices(["yes", "no", ""], weights=[35, 50, 15])[0], "came_to_webinar": rng.choices(["yes", "no"], weights=[10, 90])[0],
          "trade_show": rng.choices(["yes", "no"], weights=[20, 80])[0], "site_read": rng.choices(["yes", "no"], weights=[90, 10])[0],
          "exclusion_reason": ""})
    for r in rng.sample(rows, 36):
        r["exclusion_reason"] = rng.choice(["third_party_logistics", "existing_customer", "competitor"])
    return rows

def c_brief(p):
    f = p["facts"]
    wh = str(f.get("warehouses", ""))
    sites = "one warehouse" if wh == "1" else f"{wh} warehouses"
    s = (f"{p['company']} distributes {f.get('what they distribute', 'goods')} from {sites}, "
         f"is based in {f.get('headquarters', '')} and has about {f.get('people', '')} people.")
    if f.get("items in the catalog"):
        s += f" It carries about {f['items in the catalog']} items and tracks stock in {f.get('how stock is tracked', 'its own system')}."
    if f.get("warehouse ops posts, last 90 days") not in (None, "", "0"):
        s += f" It posted {f['warehouse ops posts, last 90 days']} warehouse operations roles in the last 90 days."
    if f.get("new warehouse in the last 2 years") == "yes":
        s += " It opened a new warehouse in the last two years."
    if f.get("came to a webinar") == "yes":
        s += " Someone there came to a Binwright webinar."
    champ = f", with the {p['champion']} as a second contact" if p.get("champion") else ""
    s += f" Start with the {p['owner']}{champ}."
    return s

def c_runs(d):
    """Four logged runs, the way a real model builds up: a first pass on the first list, a fix after review, a data
    refresh with a second list, then a model change."""
    log = S / "log_run.py"
    (d / "model_v1.json").write_text(json.dumps(C_V1, indent=1))
    raw = list(csv.DictReader(open(d / "accounts.csv", newline="")))
    first = raw[:1240]  # the first list; the last 560 rows came in with the refresh
    def tmp_csv(name, rows):
        f = d / name
        with open(f, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(raw[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
        return f
    runs = d / "runs.jsonl"; runs.unlink(missing_ok=True)
    t = tmp_csv("_first_raw.csv", [{**r, "exclusion_reason": ""} for r in first])
    run(log, "--model", d / "model_v1.json", "--file", t, "--runs", runs, "--as-of", AS_OF, "--at", "2026-01-09T16:15",
        "--label", "v1, first run", "--note", "First pass of the formula on the first list of 1,240 distributors: fit 40, need 25, timing 20, access 15. Sent to a fresh reviewer before anyone saw it.")
    t = tmp_csv("_first.csv", first)
    run(log, "--model", d / "model_v1.json", "--file", t, "--runs", runs, "--as-of", AS_OF, "--at", "2026-01-09T16:40",
        "--label", "v1 after review", "--note", "The reviewer said revise. Logistics providers, existing customers and competitors were in the list; they are now out with their reason kept. Same weights as v1.")
    run(log, "--model", d / "model_v1.json", "--file", d / "accounts.csv", "--runs", runs, "--as-of", AS_OF, "--at", "2026-01-12T11:05",
        "--label", "v1, second list added", "--note", "560 more distributors from a second trade directory, read and scored the same way. Same weights as v1.")
    for f in ("_first_raw.csv", "_first.csv"):
        (d / f).unlink()
    run(log, "--model", d / "model.json", "--file", d / "accounts.csv", "--runs", runs, "--as-of", AS_OF, "--at", "2026-01-13T09:25",
        "--label", "v1.1, single-site distributors added (current)", "--note", "Distributors with one warehouse now get some fit points, because sales calls showed big single-site catalogs buy too. Weights otherwise unchanged.")

def build(slug, model, rows, brief_fn, title, theme, chart="none", runs_fn=None, graph=False):
    d = OUT / slug; d.mkdir(parents=True, exist_ok=True)
    (d / "model.json").write_text(json.dumps(model, indent=1))
    with open(d / "accounts.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    run(S / "score.py", "--model", d / "model.json", "--file", d / "accounts.csv", "--as-of", AS_OF, "--write")
    open(d / "evidence.csv", "w").write("domain,field,value,quote,url,read_on,confidence,note\n")
    run(S / "brief_facts.py", "--model", d / "model.json", "--file", d / "accounts.csv", "--evidence", d / "evidence.csv", "--out", d / "facts.jsonl")
    packs = [json.loads(l) for l in open(d / "facts.jsonl")]
    with open(d / "briefs.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["domain", "brief", "note"])
        for p in packs: w.writerow([p["domain"], brief_fn(p), ""])
    print(run(S / "check_briefs.py", "--model", d / "model.json", "--facts", d / "facts.jsonl", "--briefs", d / "briefs.csv", "--apply", d / "accounts.csv"))
    (d / "accounts.csv.bak").unlink(missing_ok=True)
    extra = []
    if runs_fn:
        runs_fn(d)
        extra = ["--runs", d / "runs.jsonl"]
    run(S / "render_page.py", "--model", d / "model.json", "--file", d / "accounts.csv", "--out", d / "ranked.html",
        "--title", title, "--theme", theme, "--as-of", AS_OF, "--chart", chart, *extra, *(["--graph"] if graph else []))
    from collections import Counter
    print(slug, Counter(r["band"] for r in csv.DictReader(open(d / "accounts.csv"))))

build("binwright", C_MODEL, c_rows(random.Random(5)), c_brief, "Binwright target accounts (invented demo)",
      theme=HERE.parent / "themes" / "canvas.json", chart="both", runs_fn=c_runs, graph=True)
