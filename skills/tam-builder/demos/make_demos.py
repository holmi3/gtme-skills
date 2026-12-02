#!/usr/bin/env python3
"""make_demos.py: build three demo TAM pages on invented markets with this skill's scripts. Standard library only.

    python3 make_demos.py

Dispatchly (scheduling for home-services contractors) and Tracewell (pipeline monitoring for data teams) are made up,
and so is every company, .example domain and number. The third, job-search, turns the same flow on a job hunt: the
"accounts" are invented employers for someone after a RevOps or GTM engineer role in San Francisco, in the built-in
canvas look, with both charts and a score history of three logged runs. Rows come from a seeded random generator and the briefs from a
template, so this shows the scoring, brief check and page, not the page reading in stages 0 and 3 (see ../example/).
"""
import csv, json, random, subprocess, sys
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

REC = {"column": "last_job_post", "multipliers": [[183, 1.0], [365, 0.85], [548, 0.65], [None, 0.4]]}

# ---------------- Demo A: Dispatchly, scheduling and dispatch for home-services contractors ----------------
A_MODEL = {
  "name": "Dispatchly account model v1 (invented demo)", "key": "domain",
  "parts": {
    "fit": {"max": 40, "unknown_note": "no trade, size or dispatch data", "rules": [
      mp("trade", "trade", {"hvac": 14, "plumbing": 12, "electrical": 11, "multi_trade": 14, "roofing": 6},
         {"hvac": "heating and cooling contractor", "plumbing": "plumbing contractor", "electrical": "electrical contractor",
          "multi_trade": "multi-trade home services", "roofing": "roofing contractor"}),
      bands("technicians", "field crew", [{"min": 25, "max": 400, "points": 14}, {"min": 401, "points": 7}, {"min": 8, "max": 24, "points": 5}]),
      bands("locations", "branches", [{"min": 3, "points": 8}, {"min": 2, "points": 5}, {"min": 1, "points": 2}]),
      mp("residential", "customer mix", {"yes": 4, "no": 0}, {"yes": "serves homeowners", "no": "commercial only"})]},
    "prize": {"max": 25, "unknown_note": "no crew count", "rules": [
      bands("technicians", "seats", [{"min": 150, "points": 15}, {"min": 75, "points": 11}, {"min": 25, "points": 7}, {"min": 8, "points": 3}]),
      bands("locations", "branch count", [{"min": 6, "points": 10}, {"min": 3, "points": 6}, {"min": 2, "points": 3}])]},
    "awareness": {"max": 15, "unknown_note": "no dispatch tool check", "rules": [
      mp("dispatch_tool", "dispatch today", {"whiteboard_phone": 12, "legacy_desktop": 10, "none_found": 0},
         {"whiteboard_phone": "dispatches by phone and whiteboard", "legacy_desktop": "older desktop dispatch tool"}),
      flag("online_booking", "takes bookings online", 3)]},
    "timing": {"max": 20, "unknown_note": "no hiring, leader or deal data", "rules": [
      bands("open_tech_roles", "open technician roles", [{"min": 10, "points": 8}, {"min": 3, "points": 5}, {"min": 1, "points": 2}], recency=REC),
      flag("new_ops_leader", "new operations leader", 6),
      flag("acquired_12m", "joined a group in the last 12 months", 6)]}},
  "disqualify": [{"column": "exclusion_reason", "op": "nonblank", "reason": "from_column"},
                 {"column": "technicians", "op": "lt", "value": 8, "reason": "under_8_technicians"}],
  "confidence": {"read_column": "page_read", "min_known_parts": 3,
                 "quotable": [{"column": "dispatch_tool", "op": "in", "value": ["whiteboard_phone", "legacy_desktop"]},
                              {"column": "new_ops_leader", "op": "eq", "value": "yes"}]},
  "bands": {"hot": 70, "warm": 52},
  "owner_rules": [
    {"when": [{"column": "acquired_12m", "op": "eq", "value": "yes"}], "owner": "VP of Operations", "champion": "dispatch manager",
     "basis": "a newly acquired company is moving onto the group's systems [assumption]"},
    {"when": [{"column": "locations", "op": "gte", "value": 3}], "owner": "Director of Operations", "champion": "dispatch manager",
     "basis": "several branches share one operations lead [assumption]"},
    {"when": [], "owner": "Owner or General Manager", "champion": "", "basis": "single-branch shops buy at the top [assumption]"}],
  "brief": {"scope_bands": ["hot", "warm"], "min_words": 30, "max_words": 90,
    "fields": {"trade": "trade", "hq_state": "headquarters", "technicians": "field technicians", "locations": "branches",
               "dispatch_tool": "dispatch today", "open_tech_roles": "open technician roles", "new_ops_leader": "new operations leader",
               "acquired_12m": "joined a group in the last 12 months", "online_booking": "takes bookings online", "residential": "serves homeowners"},
    "value_labels": {"dispatch_tool": {"whiteboard_phone": "phone and whiteboard", "legacy_desktop": "an older desktop tool", "none_found": "no tool named on its pages"},
                     "trade": {"hvac": "heating and cooling", "plumbing": "plumbing", "electrical": "electrical", "multi_trade": "multi-trade", "roofing": "roofing"}},
    "banned": ["score", "points", "band", "tier", "our", "we", "S1-"]}}

# trade per name, in the same order as A_NAMES, so a name never contradicts its trade
A_TRADES = ["hvac", "plumbing", "electrical", "multi_trade", "hvac", "multi_trade", "plumbing", "hvac", "electrical", "multi_trade",
  "hvac", "plumbing", "electrical", "hvac", "plumbing", "hvac", "multi_trade", "electrical", "roofing", "hvac", "plumbing",
  "hvac", "multi_trade", "electrical"]
A_NAMES = ["Copperline Heating & Air", "Northgate Plumbing Co", "Brightwire Electric", "Harborview Home Services", "Tallpine Comfort",
  "Redfern Mechanical", "Bluebell Plumbing", "Sunridge HVAC", "Ironleaf Electric", "Meadowlark Home Pros", "Granite Peak Air",
  "Westbrook Rooter", "Oakhollow Electric", "Pinecrest Heating", "Cedar & Sons Plumbing", "Lakeshore Comfort Group",
  "Silvercreek Services", "Foxglove Electric", "Riverbend Roofing", "Summit Air Partners", "Kettle Valley Plumbing",
  "Larkspur Home Comfort", "Hollow Oak Mechanical", "Thistle Electric"]
STATES = ["Texas", "Ohio", "Georgia", "Arizona", "Colorado", "North Carolina", "Tennessee", "Utah", "Florida", "Minnesota"]

def a_rows(rng):
    rows = []
    for i, n in enumerate(A_NAMES):
        dom = n.lower().replace("&", "and").replace(" ", "-").replace(".", "") + ".example"
        dom = dom.replace("-co.example", ".example")
        trade = A_TRADES[i]
        tech = rng.choice([6, 12, 18, 30, 44, 60, 85, 120, 160, 220, 480])
        locs = 1 if tech < 20 else rng.choice([1, 2, 3, 4, 6, 8])
        rows.append({"domain": dom, "company": n, "hq_state": rng.choice(STATES), "trade": trade, "technicians": tech, "locations": locs,
          "residential": rng.choice(["yes", "yes", "no"]),
          "dispatch_tool": rng.choice(["whiteboard_phone", "legacy_desktop", "none_found", "legacy_desktop", ""]),
          "online_booking": rng.choice(["yes", "no"]),
          "open_tech_roles": rng.choice([0, 1, 2, 4, 6, 11, 14]),
          "last_job_post": rng.choice(["2025-12-10", "2025-11-02", "2025-08-19", "2025-03-30"]),
          "new_ops_leader": rng.choice(["yes", "no", "no", "no"]), "acquired_12m": rng.choice(["yes", "no", "no", "no"]),
          "page_read": rng.choice(["yes", "yes", "yes", "no"]), "exclusion_reason": ""})
    rows[0].update(technicians=140, locations=6, dispatch_tool="whiteboard_phone", open_tech_roles=11, new_ops_leader="yes", page_read="yes", residential="yes")
    rows[1].update(technicians=88, locations=4, dispatch_tool="legacy_desktop", acquired_12m="yes", page_read="yes", open_tech_roles=6, residential="yes")
    rows[2].update(technicians=64, locations=3, dispatch_tool="whiteboard_phone", page_read="yes", open_tech_roles=4, online_booking="yes")
    rows[-1]["exclusion_reason"] = "existing_customer"
    return rows

def a_brief(p):
    f = p["facts"]
    tool = f.get("dispatch today", "")
    t = f.get('trade', '')
    s = f"{p['company']} is {'an' if t[:1] in 'aeiou' else 'a'} {t} contractor based in {f.get('headquarters','')} with {f.get('field technicians','')} field technicians across {f.get('branches','')} branches."
    if tool and tool != "no tool named on its pages":
        s += f" Its job posts say the team dispatches {'by' if tool.startswith('phone') else 'with'} {tool}."
    if f.get("open technician roles") not in (None, "", "0"):
        s += f" It is hiring, with {f['open technician roles']} open technician roles."
    if f.get("new operations leader") == "yes":
        s += " A new operations leader started recently."
    if f.get("joined a group in the last 12 months") == "yes":
        s += " It joined a larger services group this year, so its systems are up for review."
    champ = f", with the {p['champion']} as champion" if p.get("champion") else ""
    s += f" Start with the {p['owner']}{champ}, and lead with fewer missed appointments per crew."
    return s

# ---------------- Demo B: Tracewell, pipeline monitoring for data teams ----------------
B_MODEL = {
  "name": "Tracewell account model v1 (invented demo)", "key": "domain",
  "parts": {
    "fit": {"max": 40, "unknown_note": "no industry, size or data team", "rules": [
      mp("industry", "industry", {"saas": 12, "fintech": 14, "marketplace": 12, "health_tech": 10, "media": 6},
         {"saas": "software company", "fintech": "financial technology", "marketplace": "online marketplace", "health_tech": "health technology", "media": "media company"}),
      bands("employees", "size", [{"min": 150, "max": 3000, "points": 12}, {"min": 3001, "points": 6}, {"min": 50, "max": 149, "points": 4}]),
      bands("data_team", "data team", [{"min": 8, "max": 80, "points": 10}, {"min": 81, "points": 5}, {"min": 3, "max": 7, "points": 3}]),
      mp("cloud_warehouse", "warehouse", {"yes": 4, "no": 0}, {"yes": "runs a cloud warehouse", "no": "no cloud warehouse"})]},
    "prize": {"max": 25, "unknown_note": "no data team count", "rules": [
      bands("data_team", "data engineers", [{"min": 40, "points": 15}, {"min": 20, "points": 11}, {"min": 8, "points": 7}, {"min": 3, "points": 3}]),
      bands("pipelines", "pipelines", [{"min": 500, "points": 10}, {"min": 150, "points": 6}, {"min": 50, "points": 3}])]},
    "awareness": {"max": 15, "unknown_note": "no stack check", "rules": [
      mp("orchestration", "orchestration", {"homegrown_cron": 11, "managed_orchestrator": 7, "none_found": 0},
         {"homegrown_cron": "homegrown cron jobs", "managed_orchestrator": "managed orchestrator, no monitoring"}),
      flag("public_incident", "public data incident write-up", 4)]},
    "timing": {"max": 20, "unknown_note": "no hiring, leader or funding data", "rules": [
      bands("open_data_roles", "open data roles", [{"min": 6, "points": 8}, {"min": 3, "points": 5}, {"min": 1, "points": 2}], recency=REC),
      flag("new_data_leader", "new head of data", 7),
      flag("funding_12m", "funding in last 12 months", 5)]}},
  "disqualify": [{"column": "exclusion_reason", "op": "nonblank", "reason": "from_column"},
                 {"column": "employees", "op": "lt", "value": 50, "reason": "under_50_employees"}],
  "confidence": {"read_column": "page_read", "min_known_parts": 3,
                 "quotable": [{"column": "orchestration", "op": "in", "value": ["homegrown_cron", "managed_orchestrator"]},
                              {"column": "new_data_leader", "op": "eq", "value": "yes"}]},
  "bands": {"hot": 68, "warm": 52},
  "owner_rules": [
    {"when": [{"column": "new_data_leader", "op": "eq", "value": "yes"}], "owner": "Head of Data", "champion": "data platform lead",
     "basis": "a new data leader is setting the platform roadmap [assumption]"},
    {"when": [{"column": "data_team", "op": "gte", "value": 20}], "owner": "Director of Data Engineering", "champion": "analytics engineering lead",
     "basis": "a team this size has a dedicated engineering lead [assumption]"},
    {"when": [], "owner": "Head of Data", "champion": "", "basis": "a small team buys at the top [assumption]"}],
  "brief": {"scope_bands": ["hot", "warm"], "min_words": 35, "max_words": 90,
    "fields": {"industry": "industry", "hq_city": "headquarters", "employees": "staff", "data_team": "data team", "pipelines": "pipelines",
               "orchestration": "orchestration", "open_data_roles": "open data roles", "new_data_leader": "new head of data",
               "funding_12m": "funding in the last 12 months", "public_incident": "public data incident write-up", "cloud_warehouse": "cloud warehouse"},
    "value_labels": {"orchestration": {"homegrown_cron": "homegrown cron jobs", "managed_orchestrator": "a managed orchestrator with no monitoring", "none_found": "nothing named on its pages"},
                     "industry": {"saas": "software", "fintech": "financial technology", "marketplace": "online marketplace", "health_tech": "health technology", "media": "media"}},
    "banned": ["score", "points", "band", "tier", "our", "we", "S1-"]}}

# industry per name, in the same order as B_NAMES
B_IND = ["saas", "saas", "marketplace", "fintech", "marketplace", "health_tech", "media", "saas", "fintech", "saas", "saas",
  "saas", "marketplace", "saas", "saas", "fintech", "saas", "fintech", "marketplace", "marketplace", "saas", "media"]
B_NAMES = ["Quillmark", "Ferrous Labs", "Parcelpine", "Lumen Ledger", "Orbitcart", "Halcyon Health Data", "Driftwood Media",
  "Stackharbor", "Northbeam Pay", "Wrenfield", "Glassline Analytics", "Pebblepoint", "Tidewater Markets", "Corvid Systems",
  "Mapleforge", "Sablecrest Bank Tech", "Brambleworks", "Kitefin", "Juniper Rail", "Oxbow Commerce", "Vellum Cloud", "Saltmarsh Media"]
CITIES = ["Austin", "Denver", "Chicago", "Toronto", "Seattle", "Boston", "Atlanta", "Portland", "Raleigh", "Minneapolis"]

def b_rows(rng):
    rows = []
    for i, n in enumerate(B_NAMES):
        dom = n.lower().replace(" ", "") + ".example"
        emp = rng.choice([30, 80, 160, 240, 420, 650, 900, 1400, 2200, 5200])
        rows.append({"domain": dom, "company": n, "hq_city": rng.choice(CITIES),
          "industry": B_IND[i], "employees": emp,
          "data_team": max(2, int(emp * rng.choice([0.01, 0.02, 0.03, 0.05]))), "pipelines": rng.choice([40, 90, 200, 380, 650]),
          "cloud_warehouse": rng.choice(["yes", "yes", "no"]),
          "orchestration": rng.choice(["homegrown_cron", "managed_orchestrator", "none_found", ""]),
          "public_incident": rng.choice(["yes", "no", "no"]), "open_data_roles": rng.choice([0, 1, 2, 3, 5, 7, 9]),
          "last_job_post": rng.choice(["2025-12-14", "2025-10-08", "2025-06-21", "2025-02-11"]),
          "new_data_leader": rng.choice(["yes", "no", "no"]), "funding_12m": rng.choice(["yes", "no"]),
          "page_read": rng.choice(["yes", "yes", "yes", "no"]), "exclusion_reason": ""})
    rows[0].update(employees=900, data_team=36, pipelines=650, orchestration="homegrown_cron", new_data_leader="yes", open_data_roles=7, page_read="yes", cloud_warehouse="yes")
    rows[1].update(employees=650, data_team=24, pipelines=380, orchestration="managed_orchestrator", funding_12m="yes", open_data_roles=5, page_read="yes", cloud_warehouse="yes")
    rows[-1]["exclusion_reason"] = "competitor"
    return rows

def b_brief(p):
    f = p["facts"]
    t = f.get('industry', '')
    s = f"{p['company']} is {'an' if t[:1] in 'aeiou' else 'a'} {t} company in {f.get('headquarters','')} with {f.get('staff','')} staff and a data team of {f.get('data team','')} running about {f.get('pipelines','')} pipelines."
    o = f.get("orchestration", "")
    if o and o != "nothing named on its pages":
        s += f" Its engineering job posts describe {o}."
    if f.get("open data roles") not in (None, "", "0"):
        s += f" It has {f['open data roles']} open data roles."
    if f.get("new head of data") == "yes":
        s += " A new head of data joined recently."
    if f.get("funding in the last 12 months") == "yes":
        s += " It raised funding in the last 12 months."
    champ = f", with the {p['champion']} as champion" if p.get("champion") else ""
    s += f" Start with the {p['owner']}{champ}, and open with how often a broken pipeline reaches a dashboard before anyone notices."
    return s

PROBES = {
 "dispatchly": {"url": "https://dispatchly.example/", "title": "Dispatchly: every crew, on time", "read_on": AS_OF,
   "page_bg": "#fbf7f0", "text": "#22252b", "heading_color": "#14213d", "link_color": "#c2410c",
   "cta": {"bg": "#ea580c", "fg": "#ffffff", "radius": "999px", "label": "Book a demo"},
   "fonts": {"body": "\"Work Sans\", system-ui, sans-serif", "heading": "\"Bricolage Grotesque\", system-ui, sans-serif"}, "heading_weight": "800",
   "font_links": ["https://fonts.googleapis.com/css2?family=Work+Sans:wght@400;600&family=Bricolage+Grotesque:wght@700;800&display=swap"],
   "theme_color_meta": "#ea580c",
   "background_palette": [{"color": "#fbf7f0", "weight": 2000000}, {"color": "#14213d", "weight": 500000}, {"color": "#f1e9da", "weight": 400000}, {"color": "#ea580c", "weight": 30000}],
   "text_palette": [{"color": "#22252b", "weight": 5000}, {"color": "#ffffff", "weight": 800}], "prefers_dark_site": False},
 "tracewell": {"url": "https://tracewell.example/", "title": "Tracewell: know before the dashboard breaks", "read_on": AS_OF,
   "page_bg": "#0b1016", "text": "#d8e1ea", "heading_color": "#f4f8fb", "link_color": "#5eead4",
   "cta": {"bg": "#2dd4bf", "fg": "#04201c", "radius": "6px", "label": "Start monitoring"},
   "fonts": {"body": "\"IBM Plex Sans\", system-ui, sans-serif", "heading": "\"Space Grotesk\", system-ui, sans-serif"}, "heading_weight": "700",
   "font_links": ["https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&family=Space+Grotesk:wght@600;700&display=swap"],
   "theme_color_meta": "#2dd4bf",
   "background_palette": [{"color": "#0b1016", "weight": 2000000}, {"color": "#131b24", "weight": 700000}, {"color": "#2dd4bf", "weight": 40000}, {"color": "#a78bfa", "weight": 20000}],
   "text_palette": [{"color": "#d8e1ea", "weight": 5000}, {"color": "#8a97a6", "weight": 1500}], "prefers_dark_site": True}}

# ---------------- Demo C: a job search, where the "accounts" are employers ----------------
# The same flow works for one person's job hunt: the seller is a job seeker who wants an entry or mid-level RevOps or
# GTM engineer role in San Francisco, and the TAM is the employers worth reaching out to. Four parts: is it the right
# kind of role (fit), can they work there (location), are they hiring now (timing), and is there a way in (access).
# Every employer, domain and number is invented. Owners are job titles only, never people.
JOB_V1_1 = {
  "name": "Job search model v1.1 (invented demo)", "key": "domain",
  "parts": {
    "fit": {"max": 40, "unknown_note": "no role or size data", "rules": [
      mp("role_kind", "kind of role", {"gtm_engineer": 16, "revops": 16, "sales_ops": 12, "growth_ops": 10, "other": 0},
         {"gtm_engineer": "GTM engineer role", "revops": "revenue operations role", "sales_ops": "sales operations role",
          "growth_ops": "growth operations role", "other": "no matching role"}),
      bands("junior_posts", "junior-level posts", [{"min": 2, "points": 12}, {"min": 1, "points": 8}]),
      flag("posts_name_your_tools", "posts name tools you use", 4),
      bands("employees", "company size", [{"min": 5, "max": 49, "points": 5}, {"min": 50, "max": 200, "points": 8},
             {"min": 201, "max": 1000, "points": 8}, {"min": 1001, "max": 2500, "points": 5}, {"min": 2501, "points": 2}])]},
    "location": {"max": 25, "unknown_note": "no post location", "rules": [
      mp("best_location", "where the role is", {"sf_bay": 25, "remote_ca_hq": 18, "remote_us": 15, "california": 10, "other_us": 4, "ny_only": 0},
         {"sf_bay": "San Francisco Bay Area post", "remote_ca_hq": "remote, California headquarters", "remote_us": "remote in the US",
          "california": "elsewhere in California", "other_us": "elsewhere in the US", "ny_only": "New York only"})]},
    "timing": {"max": 20, "unknown_note": "no post or funding data", "rules": [
      bands("posts_90d", "matching posts, last 90 days", [{"min": 5, "points": 8}, {"min": 3, "points": 6}, {"min": 1, "points": 3}],
            recency={"column": "last_post", "multipliers": [[45, 1.0], [90, 0.75], [None, 0.4]]}),
      flag("raised_24m", "raised in the last 2 years", 8),
      flag("open_on_board", "role open on their own job board", 4)]},
    "access": {"max": 15, "unknown_note": "no way in found", "rules": [
      flag("ai_native", "AI-native company", 5),
      flag("you_use_product", "you use their product", 6),
      flag("posts_name_automation", "posts mention n8n or Zapier", 4)]}},
  "disqualify": [{"column": "exclusion_reason", "op": "nonblank", "reason": "from_column"}],
  "confidence": {"read_column": "board_read", "min_known_parts": 3,
                 "quotable": [{"column": "open_on_board", "op": "eq", "value": "yes"}]},
  "bands": {"hot": 70, "warm": 55},
  "chart": {"slice_by": "employees", "slice_label": "company size"},
  "owner_rules": [
    {"when": [{"column": "employees", "op": "lt", "value": 50}], "owner": "Founder or CEO", "champion": "",
     "basis": "at under 50 people the founder hires the first operations person [assumption]"},
    {"when": [{"column": "role_kind", "op": "eq", "value": "revops"}], "owner": "Head of Revenue Operations", "champion": "RevOps manager",
     "basis": "RevOps roles usually report to the RevOps lead [assumption]"},
    {"when": [{"column": "role_kind", "op": "eq", "value": "gtm_engineer"}], "owner": "Head of Growth", "champion": "GTM engineering lead",
     "basis": "GTM engineers often sit in growth at companies this size [assumption]"},
    {"when": [], "owner": "VP of Sales", "champion": "sales operations lead", "basis": "sales operations reports into sales [assumption]"}],
  "brief": {"scope_bands": ["hot", "warm"], "min_words": 30, "max_words": 90,
    "fields": {"industry": "what it does", "hq": "headquarters", "employees": "people", "role_kind": "kind of role",
               "best_location": "where the role is", "posts_90d": "matching posts, last 90 days", "raised_24m": "raised in the last 2 years",
               "open_on_board": "role open on their board", "ai_native": "AI-native", "you_use_product": "you use their product",
               "junior_posts": "junior-level posts", "posts_name_your_tools": "posts name tools you use", "posts_name_automation": "posts mention n8n or Zapier"},
    "value_labels": {"role_kind": {"gtm_engineer": "GTM engineer", "revops": "revenue operations", "sales_ops": "sales operations", "growth_ops": "growth operations", "other": "other"},
                     "best_location": {"sf_bay": "the San Francisco Bay Area", "remote_ca_hq": "remote, with a California headquarters", "remote_us": "remote in the US",
                                       "california": "elsewhere in California", "other_us": "elsewhere in the US", "ny_only": "New York only"},
                     "industry": {"ai_infra": "AI infrastructure", "devtools": "developer tools", "fintech": "finance software", "gtm_software": "sales and marketing software",
                                  "data": "data tooling", "security": "security software", "health": "health software"}},
    "banned": ["score", "points", "band", "tier", "our", "we", "S1-"]}}
# v1 had no points for teams under 50 people; v1.1 added them after the job seeker said small teams fit them best
JOB_V1 = json.loads(json.dumps(JOB_V1_1))
JOB_V1["name"] = "Job search model v1 (invented demo)"
JOB_V1["parts"]["fit"]["rules"][3]["steps"][0]["points"] = 0

C_NAMES = ["Lumenfold", "Quarrystack", "Tidewire", "Paperkite AI", "Brasswind Labs", "Mossgate", "Orbitwell", "Kestrel Data",
  "Halyard Pay", "Sundial Security", "Fernlight Health", "Copperleaf AI", "Inkwell Systems", "Driftline", "Northpaw", "Glassmoor",
  "Tallgrass Analytics", "Pebblecast", "Waxwing", "Redcliff Labs", "Silo Seven", "Marigold Ops", "Cinderpath", "Bluejay Finance",
  "Hollowlight", "Quietfield", "Saltbox AI", "Larkline", "Ember & Oak", "Truenorth Signals", "Vellum Works", "Gristmill",
  "Starling Grid", "Thornbury Cloud", "Ploverly", "Wrenfield", "Ashgrove Data", "Moonrake", "Riverstone Talent", "Seedfund Partners"]
C_IND = ["ai_infra", "devtools", "fintech", "gtm_software", "data", "security", "health"]
C_HQ = ["San Francisco", "Oakland", "Palo Alto", "San Mateo", "Los Angeles", "Austin", "Seattle", "New York", "Denver", "Chicago"]

def c_rows(rng):
    rows = []
    for n in C_NAMES:
        dom = n.lower().replace("&", "and").replace(" ", "").replace(".", "") + ".example"
        hq = rng.choice(C_HQ)
        loc = ("sf_bay" if hq in ("San Francisco", "Oakland", "Palo Alto", "San Mateo") and rng.random() < 0.8
               else "ny_only" if hq == "New York" and rng.random() < 0.6 else rng.choice(["remote_ca_hq", "remote_us", "california", "other_us"]))
        if loc == "remote_ca_hq" and hq not in ("San Francisco", "Oakland", "Palo Alto", "San Mateo", "Los Angeles"):
            loc = "remote_us"
        rows.append({"domain": dom, "company": n, "hq": hq, "industry": rng.choice(C_IND),
          "employees": rng.choice([12, 28, 45, 70, 120, 180, 260, 420, 650, 900, 1400, 2200, 4800]),
          "role_kind": rng.choice(["gtm_engineer", "revops", "revops", "sales_ops", "growth_ops", "other"]),
          "junior_posts": rng.choice([0, 0, 1, 1, 2, 3]), "posts_name_your_tools": rng.choice(["yes", "no", "no"]),
          "best_location": loc, "posts_90d": rng.choice([0, 1, 1, 2, 3, 4, 6]),
          "last_post": rng.choice(["2026-01-08", "2025-12-20", "2025-11-05", "2025-09-14"]),
          "raised_24m": rng.choice(["yes", "yes", "no"]), "open_on_board": rng.choice(["yes", "no", "no", ""]),
          "ai_native": rng.choice(["yes", "no"]), "you_use_product": rng.choice(["yes", "no", "no", "no"]),
          "posts_name_automation": rng.choice(["yes", "no", "no"]), "board_read": rng.choice(["yes", "yes", "yes", "yes", "no"]),
          "exclusion_reason": ""})
    rows[0].update(hq="San Francisco", employees=180, role_kind="gtm_engineer", junior_posts=2, posts_name_your_tools="yes", best_location="sf_bay",
                   posts_90d=4, last_post="2026-01-08", raised_24m="yes", open_on_board="yes", ai_native="yes", you_use_product="yes",
                   posts_name_automation="yes", board_read="yes", industry="ai_infra")
    rows[1].update(hq="Oakland", employees=420, role_kind="revops", junior_posts=2, best_location="sf_bay", posts_90d=3, last_post="2026-01-08",
                   raised_24m="yes", open_on_board="yes", ai_native="no", you_use_product="yes", board_read="yes", industry="gtm_software")
    rows[2].update(hq="San Francisco", employees=28, role_kind="revops", junior_posts=1, best_location="sf_bay", posts_90d=1, last_post="2025-12-20",
                   raised_24m="yes", open_on_board="yes", ai_native="yes", board_read="yes", industry="devtools")
    rows[-2]["exclusion_reason"] = "staffing_firm"
    rows[-1]["exclusion_reason"] = "venture_fund"
    return rows

def c_brief(p):
    f = p["facts"]
    ind, kind = f.get("what it does", "software"), f.get("kind of role", "")
    s = f"{p['company']} makes {ind} and is based in {f.get('headquarters', '')}, with about {f.get('people', '')} people."
    if kind and kind != "other":
        s += f" It is hiring for {kind} work in {f.get('where the role is', '')}."
    if f.get("matching posts, last 90 days") not in (None, "", "0"):
        s += f" It posted {f['matching posts, last 90 days']} matching roles in the last 90 days."
    if f.get("role open on their board") == "yes":
        s += " A matching role is open on its own job board."
    if f.get("raised in the last 2 years") == "yes":
        s += " It raised money in the last two years."
    if f.get("you use their product") == "yes":
        s += " You already use its product, which is a natural opener."
    champ = f", with the {p['champion']} as a second contact" if p.get("champion") else ""
    s += f" Reach out to the {p['owner']}{champ}, with a short note and one small ask."
    return s

def c_runs(d):
    """Three logged runs, the way a real search builds up: a first pass, a fix after review, then a model change."""
    log = S / "log_run.py"
    (d / "model_v1.json").write_text(json.dumps(JOB_V1, indent=1))
    raw = list(csv.DictReader(open(d / "accounts.csv", newline="")))
    tmp = d / "_before_review.csv"
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(raw[0]), lineterminator="\n"); w.writeheader()
        for r in raw: w.writerow({**r, "exclusion_reason": ""})
    runs = d / "runs.jsonl"; runs.unlink(missing_ok=True)
    run(log, "--model", d / "model_v1.json", "--file", tmp, "--runs", runs, "--as-of", AS_OF, "--at", "2026-01-12T22:15",
        "--label", "v1, first run", "--note", "First pass of the formula: fit 40, location 25, timing 20, access 15, on every employer with a matching post. Sent to a fresh reviewer before anyone saw it.")
    tmp.unlink()
    run(log, "--model", d / "model_v1.json", "--file", d / "accounts.csv", "--runs", runs, "--as-of", AS_OF, "--at", "2026-01-12T22:40",
        "--label", "v1 after review", "--note", "The reviewer said revise. A staffing firm and a venture fund were in the list; both are now out with their reason kept. Same weights as v1.")
    run(log, "--model", d / "model.json", "--file", d / "accounts.csv", "--runs", runs, "--as-of", AS_OF, "--at", "2026-01-13T09:25",
        "--label", "v1.1, small teams added (current)", "--note", "Teams under 50 people now get size points, because small teams are often the most open to someone early in the role. Weights otherwise unchanged.")

def build(slug, client, model, rows, brief_fn, title, theme=None, chart="none", runs_fn=None):
    d = OUT / slug; d.mkdir(parents=True, exist_ok=True)
    (d / "model.json").write_text(json.dumps(model, indent=1))
    if slug in PROBES:
        (d / "probe.json").write_text(json.dumps(PROBES[slug], indent=1))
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
    if theme is None:  # a client page: the look comes from the client's (invented) homepage
        run(S / "brand_theme.py", "--probe", d / "probe.json", "--client", client, "--out", d / "theme.json")
        theme = d / "theme.json"
    extra = []
    if runs_fn:
        runs_fn(d)
        extra = ["--runs", d / "runs.jsonl"]
    run(S / "render_page.py", "--model", d / "model.json", "--file", d / "accounts.csv", "--out", d / "ranked.html",
        "--title", title, "--theme", theme, "--as-of", AS_OF, "--chart", chart, *extra)
    from collections import Counter
    print(slug, Counter(r["band"] for r in csv.DictReader(open(d / "accounts.csv"))))

rng = random.Random(7)
build("dispatchly", "Dispatchly", A_MODEL, a_rows(rng), a_brief, "Dispatchly target accounts (invented demo)", chart="target")
build("tracewell", "Tracewell", B_MODEL, b_rows(random.Random(11)), b_brief, "Tracewell target accounts (invented demo)", chart="bands")
build("job-search", None, JOB_V1_1, c_rows(random.Random(5)), c_brief, "Job search TAM: employers to reach first (invented demo)",
      theme=HERE.parent / "themes" / "canvas.json", chart="both", runs_fn=c_runs)
