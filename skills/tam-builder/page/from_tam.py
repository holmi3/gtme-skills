#!/usr/bin/env python3
"""from_tam.py: turn a scored list (score.py, then evidence.csv) into the page's data.json. Standard library only.

    python3 from_tam.py --model model.json --file accounts.csv --evidence evidence.csv --page page.json --out data.json

page.json says which columns the page shows, so nothing about one market is written in here:
  seller, csv_name, as_of            the day the data was read (YYYY-MM-DD)
  parts      {"fit": {"label": "Right kind of shop", "short": "Fit"}, ...}   plain words per model part
  tiers      {"hot": {"label": "Call this week", "means": "..."}, "warm": {...}, "cold": {...}}
  tags       [{"key": "leader", "label": "New operations leader", "field": "new_ops_leader", "when": [{"column": "new_ops_leader", "value": "yes"}]}]
             the reason to call now: first match wins, same conditions as the model; "field" picks the evidence line shown first
  facets     [{"key": "size", "label": "Crew", "column": "technicians", "steps": [[100, "100 or more"], [0, "Under 100"]]},
              {"key": "trade", "label": "Trade", "column": "trade", "names": {"hvac": "Heating and cooling"}}]
  group      the facet key the picture groups accounts by
  sub        "{trade}, {hq_state}"   small line under the name; value labels from the model's brief section are used
  fact       {"column": "technicians", "label": "technicians"}
The list needs a written why_line (one plain line). why_seller (why it matters to the seller) falls back to the stage 5 brief.
Research and out rows are shown without a score: "not read enough yet" and "ruled out" are not low scores.
"""
import argparse, csv, json, re, sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import blank, cond, num  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for x in ("model", "file", "evidence", "page", "out"):
    ap.add_argument("--" + x, required=True, type=Path)
ap.add_argument("--prefix", default="S1-", help="the score set to show (default S1-)")
a = ap.parse_args()
model, pg = (json.loads(p.read_text(encoding="utf-8-sig")) for p in (a.model, a.page))
rows, ev = (list(csv.DictReader(open(p, newline="", encoding="utf-8-sig"))) for p in (a.file, a.evidence))
icons = json.loads(p.read_text(encoding="utf-8-sig")) if (p := a.page.parent / "icons.json").exists() else {}
key, brief, P = model.get("key", "domain"), model.get("brief", {}), a.prefix
labels, fields = brief.get("value_labels", {}), brief.get("fields", {})
show = lambda r, c: labels.get(c, {}).get(str(r.get(c, "")).lower(), f"{num(r[c]):,.0f}" if num(r.get(c)) is not None and num(r[c]) >= 1000 else r.get(c, ""))
problems, out = [], []


def receipt(why):
    """'fit 33 = 12 B2B software + 12 size (640)' -> {'fit': [{'text': 'B2B software', 'note': '12 points'}, ...]}; None when the part is unknown."""
    got = {}
    for seg in why.split(" | "):
        m = re.match(r"(\S+) (-?[\d.]+) = (.*)$", seg)
        if not m:
            got[seg.split(" ")[0]] = None
            continue
        lines = [(-float(p) if sign == "-" else float(p), t) for sign, p, t in re.findall(r"(?:^|([+-]) )(-?[\d.]+) (.+?)(?= [+-] -?[\d.]+ |$)", m[3])]
        if lines and abs(sum(p for p, _ in lines) - float(m[2])) > .05:   # capped, or a label that looks like a sum: show it whole
            got[m[1]] = [{"text": m[3], "note": ""}]
            continue
        got[m[1]] = [{"text": re.sub(r", last [\d-]+, x[\d.]+\)|, date unknown, x[\d.]+\)", ")", t), "note": f"{p:g} point{'' if abs(p) == 1 else 's'}"} for p, t in lines]
    return got


def facet(f, r):
    v = r.get(f["column"], "")
    if blank(v):
        return f.get("unknown", "Not known")
    if "steps" in f:
        name = next((name for floor, name in f["steps"] if num(v) is not None and num(v) >= floor), None)
        if name is None:
            problems.append(f"{r.get('company') or r[key]}: {f['column']} is {v!r}, which no step of the {f['label']} filter covers")
        return name
    return f.get("names", {}).get(v.lower(), show(r, f["column"]))


for r in rows:
    who, dom, band = r.get("company") or r[key], r[key], r[P + "band"]
    held = band if band in ("research", "out") else None
    tag = next((t for t in pg["tags"] if all(cond(r, c) for c in t.get("when", []))), None)
    if not tag:
        problems.append(f"{who}: no tag matches; end the tags with one that has no \"when\"")
        continue
    lines = [e for e in ev if e["domain"] == dom and not e["quote"].startswith("[checked]") and e["url"]]
    lines.sort(key=lambda e: (e["field"] != tag.get("field"), {"high": 0, "medium": 1}.get(e["confidence"], 2)))
    r["why_seller"] = r.get("why_seller") or r.get("brief") or ""
    for c in ("why_line", "why_seller"):
        if blank(r.get(c)):
            problems.append(f"{who}: {c} is empty")
    for e in lines:
        if not re.match(r"https?://[^/]", e["url"]):
            problems.append(f"{who}: {e['url']!r} is not a full link; start it with https://")
    fact = r.get(pg["fact"]["column"])
    fact = "" if blank(fact) else str(fact) if num(fact) is None else f"{num(fact):,.0f}"
    rec = {} if band == "out" else receipt(r[P + "why"])
    note = {"out": "Ruled out: " + r.get("exclusion_reason", "").replace("_", " ") if r.get("exclusion_reason") else r[P + "why"].replace("disqualified:", "Ruled out:").replace("_", " "),
            "research": "Its public pages have not said enough yet, so it has no score."}.get(band, "")
    parts = {p: None if held or rec.get(p) is None else float(r[P + p]) for p in model["parts"]}
    if not held and abs(sum(v or 0 for v in parts.values()) - float(r[P + "total"])) > .05:
        problems.append(f"{who}: parts do not add up to the total")
    out.append({"id": dom, "name": who, "domain": dom, "sub": re.sub(r"\{(\w+)\}", lambda m: str(show(r, m[1])), pg["sub"]), "tag": tag["key"], "icon": icons.get(dom, ""),
                "why": r.get("why_line", ""), "why_seller": r.get("why_seller", ""), "fact": fact, "fact_label": pg["fact"]["label"], "fact_missing": "Not found",
                "facets": {f["key"]: facet(f, r) for f in pg["facets"]}, "parts": parts, "receipt": {k: v or [] for k, v in rec.items()}, "held": held, "note": note,
                "owner": r.get("owner", ""), "owner_basis": r.get("owner_basis", "").replace(" [assumption]", ", our assumption") if r.get("owner") else "",
                "evidence": [{"label": fields.get(e["field"], e["field"].replace("_", " ")).capitalize(), "quote": e["quote"], "url": e["url"], "publisher": re.sub(r"^www\.", "", urlparse(e["url"]).hostname or ""),
                              "date": e.get("event_date") or "", "date_note": "" if e.get("event_date") else f"read {e['read_on']}"} for e in lines]})
if problems:
    sys.exit("Not written:\n- " + "\n- ".join(problems[:40]))
for x in out:
    x["group"] = x["facets"][pg["group"]]
whole = all(float(v).is_integer() for x in out for v in x["parts"].values() if v is not None)
values = lambda f: [v for v in [s[1] for s in f["steps"]] if any(x["facets"][f["key"]] == v for x in out)] + ([f.get("unknown", "Not known")] if any(x["facets"][f["key"]] == f.get("unknown", "Not known") for x in out) else []) if "steps" in f else sorted({x["facets"][f["key"]] for x in out})
facets = [{"key": f["key"], "label": f["label"], "values": values(f)} for f in pg["facets"]]
t = pg["tiers"]
data = {"seller": pg["seller"], "as_of": pg["as_of"], "decimals": 0 if whole else 1, "scale_min": pg.get("scale_min", 0), "csv_name": pg["csv_name"], "quotes_optional": True,
        "parts": [{"key": k, "label": pg["parts"][k]["label"], "short": pg["parts"][k].get("short", pg["parts"][k]["label"]), "max": v["max"], "unknown": v.get("unknown_note", "")[:1].upper() + v.get("unknown_note", "")[1:]} for k, v in model["parts"].items()],
        "tiers": [{"key": k, "min": model["bands"].get(k, 0), **t[k]} for k in ("hot", "warm", "cold")],
        "held": [{"key": "research", "label": "Needs a closer read", "note": "no score yet", "matters": "What to do next", **t.get("research", {})}, {"key": "out", "label": "Ruled out", "note": "kept with the reason", "shut": True, "matters": "What to do next", **t.get("out", {})}],
        "tags": [{"key": g["key"], "label": g["label"]} for g in pg["tags"] if any(x["tag"] == g["key"] for x in out)], "facets": facets, "groups": next(f["values"] for f in facets if f["key"] == pg["group"]), "accounts": out,
        "csv": [["rank", "rank"], ["company", "name"], ["domain", "domain"], ["score", "total"], ["tier", "tier"]] + [[f"{k}_points", f"part.{k}"] for k in model["parts"]] + [[f["key"], f"facet.{f['key']}"] for f in facets] +
               [["reason_now", "tag"], ["why", "why"], ["likely_owner", "owner"], ["quote", "ev.quote"], ["source_url", "ev.url"], ["source_date", "ev.date"], ["all_sources", "evidence"], ["note", "note"]]}
a.out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"{a.out}: {len(out)} accounts, {sum(1 for x in out if not x['evidence'])} with no quote, {sum(1 for x in out if x['held'])} without a score")
