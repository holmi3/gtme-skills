#!/usr/bin/env python3
"""from_sample.py: turn a ranked sample (rank_sample.py output) into the page's data.json. Standard library only.

    python3 from_sample.py --accounts accounts.json --rules rules.json --page page.json --out data.json

page.json: {"seller", "csv_name", "as_of", "groups": {"Health care": ["Clinics", "Hospitals"], ...}, "group_label": "Industry",
            "rival_last": true}. "groups" folds the detailed verticals into the few groups the picture and the filter use;
leave it out to use the verticals as they are. "rival_last": false keeps switch plays in score order.
"""
import argparse, json, re, sys
from pathlib import Path
from urllib.parse import urlparse

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for x in ("accounts", "rules", "page", "out"):
    ap.add_argument("--" + x, required=True, type=Path)
a = ap.parse_args()
d, rules, pg = (json.loads(p.read_text(encoding="utf-8")) for p in (a.accounts, a.rules, a.page))
icons = json.loads(p.read_text(encoding="utf-8")) if (p := a.page.parent / "icons.json").exists() else {}
group_of = {v: g for g, vs in (pg.get("groups") or {}).items() for v in vs}
lost = sorted({x["vertical"] for x in d["accounts"]} - set(group_of)) if group_of else []
if lost:
    sys.exit(f"page.json groups has no home for: {', '.join(lost)}")
unit = lambda x: ("employees", x["employees"]) if x.get("employees") else ("locations", x["locations"]) if x.get("locations") else (None, None)

out, problems = [], []
month = lambda s: re.match(r"\d{4}-(0[1-9]|1[0-2])(-\d\d)?$", s or "")               # a year alone can't be placed on the time line
for x in d["accounts"]:
    what, n = unit(x)
    group, dated, held = group_of.get(x["vertical"], x["vertical"]), month(x["pub_date"]), x.get("score") is None
    switch, one_unit = x.get("lane") == "switch", bool(x.get("unit"))
    if dated and x["pub_date"] > pg["as_of"][:len(x["pub_date"])]:
        problems.append(f"{x['n']}: its event is dated {x['pub_date']}, after the data was read ({pg['as_of']})")
    asof = x.get("size_asof") or ""
    size = [{"text": x.get("size_show") or f"{n:,} {what}", "url": x["size_url"], "note": ("date " + asof) if asof.startswith("not stated") else f"as of {asof}"}] if n else \
           [{"text": x.get("size_note") or "No public size was found, so this account has no score."}]
    out.append({"id": x["domain"], "name": x["n"], "domain": x["domain"], "sub": x["vertical"], "tag": x["sig"], "icon": icons.get(x["domain"], ""),
                "why": x["why"], "why_seller": x["why_seller"], "fact": f"{n:,}" if n else "", "fact_label": what or "", "fact_missing": "Size not found",
                "facets": {"size": x["band"], "group": group}, "group": group, "parts": {"size": None if held else x["fit"], "event": x["tim"]},
                "receipt": {"size": size, "event": [{"text": re.sub(r", \d{4}$", "", x["sig_label"]), "note": f"checked {x['checked']}" if x.get("checked") else ""}]},
                "held": "nosize" if held else None, "badge": "Switch play" if switch else "One unit" if one_unit else "",
                # the order rank_sample.py uses inside a tier: whole companies, then events at one unit, then switch plays
                "order": (2 if switch and pg.get("rival_last", True) else 0) + one_unit, "order_note": "Switch plays come last" if switch and pg.get("rival_last", True) else "Events at one unit come after" if one_unit else "",
                "note": f"{x['rival']} names this company as a customer." if x.get("rival") else "", "note_url": x.get("rival_url", ""),
                "evidence": [{"label": x["sig_short"], "quote": x["tim_q"], "url": x["tim_url"], "publisher": x.get("publisher") or urlparse(x["tim_url"]).hostname,
                              "date": x["pub_date"] if dated else "", "date_note": x.get("date_show") or ("" if dated else x["pub_date"])}],
                "size_url": x.get("size_url", ""), "size_asof": asof, "event": re.sub(r", \d{4}$", "", x["sig_label"])})
if problems:
    sys.exit("Not written:\n- " + "\n- ".join(problems))
used = {x["tag"] for x in out}
bands = [b[1] for b in rules["employee_bands"] + rules.get("location_bands", [])] + ["Size not found"]
groups = list(pg.get("groups") or dict.fromkeys(x["group"] for x in out))
data = {"seller": pg["seller"], "as_of": pg["as_of"], "decimals": 0, "scale_min": pg.get("scale_min", 0), "csv_name": pg["csv_name"],
        "parts": [{"key": "size", "label": "Company size", "short": "Size", "max": 50}, {"key": "event", "label": "Dated event", "short": "Event", "max": 50}],
        "tiers": [{"key": "high", "label": "High fit", "min": rules["tiers"]["high"]}, {"key": "medium", "label": "Medium fit", "min": rules["tiers"]["medium"]}, {"key": "low", "label": "Low fit", "min": 0}],
        "held": [{"key": "nosize", "label": "Size not found", "note": "no score", "matters": "What to do next"}],
        "tags": [{"key": k, "label": v["short"]} for k, v in rules["event_points"].items() if k in used],
        "facets": [{"key": "size", "label": "Size", "values": [b for b in bands if any(x["facets"]["size"] == b for x in out)]}, {"key": "group", "label": pg.get("group_label", "Industry"), "values": groups}],
        "groups": groups, "accounts": out,
        "csv": [["rank", "rank"], ["company", "name"], ["domain", "domain"], ["score", "total"], ["fit_tier", "tier"], ["size_points", "part.size"], ["event_points", "part.event"], ["size", "fact"], ["size_unit", "fact_label"],
                ["size_url", "size_url"], ["size_as_of", "size_asof"], ["event", "why"], ["event_type", "event"], ["quote", "ev.quote"], ["source", "ev.publisher"], ["source_url", "ev.url"], ["source_date", "ev.date"], ["note", "note"]]}
a.out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"{a.out}: {len(out)} accounts, {sum(1 for x in out if x['held'])} with no public size")
