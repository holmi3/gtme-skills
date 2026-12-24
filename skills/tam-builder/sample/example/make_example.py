#!/usr/bin/env python3
"""The ranked sample demo: Cordlark, an invented cloud phone and contact center company for businesses with many sites.
Every company, domain (.example), quote and number is made up.

    python3 make_example.py && node ../../page/tests.js ranked.html

rank_sample.py scores and checks accounts_in.json, page/from_sample.py turns the result into design/data.json, and
page/build.py joins it with the look in design/. This file adds what is worked out from the data: the icons, the two point
tables and the customer test in the method section. Standard library only; the same input gives the same page.
"""
import html, json, math, subprocess, sys

if any(x in ("-h", "--help") for x in sys.argv[1:]):
    print((__doc__ or "").strip())
    sys.exit(0)
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
KIT = HERE.parent.parent / "page"
sys.path.insert(0, str(HERE.parent))
from customer_test import score  # noqa: E402
read = lambda name: json.loads((HERE / name).read_text(encoding="utf-8"))
def write(name, x):
    with open(HERE / name, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(x, ensure_ascii=False, indent=1) + "\n")
run = lambda *args: subprocess.run([sys.executable, *map(str, args)], check=True, cwd=HERE)

# ---- icons: one small flat mark per account ----
W = "#FFFFFF"
spin = lambda n, shape: "".join(f'<g transform="rotate({360 / n * i:g} 20 20)">{shape}</g>' for i in range(n))
star = lambda n, r, q: "M" + "L".join(f"{20 + (r, q)[i % 2] * math.sin(math.pi * i / n):.1f} {20 - (r, q)[i % 2] * math.cos(math.pi * i / n):.1f}" for i in range(2 * n)) + "z"
SHAPES = {
    "cross": '<path d="M15 8h10v7h7v10h-7v7H15v-7H8V15h7z"/>',
    "half": '<path d="M8 20a12 12 0 0 1 24 0z"/><path d="M8 24h24v6H8z"/>',
    "leaf": '<path d="M9 31C9 17 17 9 31 9c0 14-8 22-22 22z"/>',
    "river": '<path d="M6 14c7-6 12 6 19 0 4-3 6-3 9-1v6c-3-2-5-2-9 1-7 6-12-6-19 0zM6 26c7-6 12 6 19 0 4-3 6-3 9-1v6c-3-2-5-2-9 1-7 6-12-6-19 0z"/>',
    "eye": '<path fill-rule="evenodd" d="M5 20c7-13 23-13 30 0-7 13-23 13-30 0zm15-7a7 7 0 1 0 0 14 7 7 0 0 0 0-14z"/><circle cx="20" cy="20" r="3.4"/>',
    "house": '<path d="M20 7 34 20h-4v12H10V20H6z"/>',
    "drop": '<path d="M20 6c6 8 10 12 10 17a10 10 0 0 1-20 0c0-5 4-9 10-17z"/>',
    "bars": '<path d="M8 22h6v10H8zM17 15h6v17h-6zM26 8h6v24h-6z"/>',
    "ring": '<path fill-rule="evenodd" d="M20 7a13 13 0 1 0 0 26 13 13 0 0 0 0-26zm0 7a6 6 0 1 1 0 12 6 6 0 0 1 0-12z"/>',
    "peak": '<path d="M4 31 15 11l6 10 4-6 11 16z"/>',
    "dots": "".join(f'<circle cx="{x}" cy="{y}" r="4.4"/>' for x in (13, 27) for y in (13, 27)),
    "star": f'<path d="{star(5, 14, 6)}"/>',
    "burst": f'<path d="{star(9, 14, 8)}"/>',
    "petal": spin(5, '<ellipse cx="20" cy="12" rx="4.6" ry="7"/>'),
    "arrow": '<path d="M7 16h14V8l13 12-13 12v-8H7z"/>',
    "bolt": '<path d="M23 5 9 23h9l-2 12 15-19h-9z"/>',
    "key": '<path fill-rule="evenodd" d="M14 11a9 9 0 0 1 8.700 7H35v7h-4v5h-6v-5h-2.300A9 9 0 1 1 14 11zm0 6a3 3 0 1 0 0 6 3 3 0 0 0 0-6z"/>',
    "flag": '<path d="M9 7h4v27H9zM15 8h17l-5 7 5 7H15z"/>',
    "check": '<path d="M8 8h8v8H8zM24 8h8v8h-8zM16 16h8v8h-8zM8 24h8v8H8zM24 24h8v8h-8z"/>',
    "moon": '<path d="M26 7a14 14 0 1 0 7 21A12 12 0 0 1 26 7z"/>',
    "hex": '<path d="M20 6 32 13v14l-12 7-12-7V13z"/>',
    "tooth": '<path d="M9 13c0-7 8-6 11-4 3-2 11-3 11 4 0 6-3 8-4 19-3 3-5-1-5-6h-4c0 5-2 9-5 6-1-11-4-13-4-19z"/>',
    "paw": '<ellipse cx="20" cy="26" rx="8" ry="6.500"/><circle cx="10" cy="17" r="3.600"/><circle cx="16.500" cy="11" r="3.600"/><circle cx="23.500" cy="11" r="3.600"/><circle cx="30" cy="17" r="3.600"/>',
    "wave": '<path d="M5 26C9 12 20 8 27 14c5 4 3 11-2 11-4 0-5-4-3-6-6 0-9 5-9 12H5z"/>',
    "steps": '<path d="M7 25h8v-7h8v-7h10v21H7z"/>',
    "tile": '<path d="M8 8h11v11H8zM21 21h11v11H21z"/><circle cx="26.500" cy="13.500" r="5.500"/><circle cx="13.500" cy="26.500" r="5.500"/>',
    "fork": '<path d="M10 6h3v8h2V6h3v8h2V6h3v11c0 3-2 4-4 5v13h-5V22c-2-1-4-2-4-5z"/><path d="M27 6h5v29h-5z"/>',
    "gear": spin(8, '<path d="M17 5h6v8h-6z"/>') + '<path fill-rule="evenodd" d="M20 10a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 6a4 4 0 1 1 0 8 4 4 0 0 1 0-8z"/>',
}
MARKS = {  # domain: (shape, field, mark)
    "aldermoor.example": ("leaf", "#0E6B4F", "#C9F2D0"), "tansybrook.example": ("arrow", "#0A5C8C", W), "pellriver.example": ("river", "#DFF1FB", "#1277B5"),
    "kestrelbay.example": ("cross", "#B3262E", W), "hollineyecare.example": ("eye", "#1D1B3A", "#F6C945"), "osterleyliving.example": ("half", "#F3D9C6", "#8A3B1C"),
    "oakline-health.example": ("tile", "#2C7A3F", "#F4F7D9"), "fenwaterpt.example": ("steps", "#0F8C8C", W), "quarrylane-vet.example": ("paw", "#4B2E1E", "#F7D7A8"),
    "larchstreetdental.example": ("tooth", "#BFE6F2", "#0B4F6C"), "halden-insurance.example": ("hex", "#14213D", "#FCA311"), "larkmoorbank.example": ("wave", "#25408F", "#F2F5FF"),
    "pewtergatemutual.example": ("bars", "#B4552D", "#FFE9DC"), "dapplemere.example": ("ring", "#5B1E6B", "#F3C9FF"), "firsttamarack.example": ("star", "#1E4D2B", "#F5D547"),
    "penhallowlife.example": ("petal", "#FBE3EC", "#C2185B"), "oldferrysavings.example": ("flag", "#0B3C49", "#F4D8B0"), "dunmeretitle.example": ("key", "#E9E4D4", "#3A3A3A"),
    "ternharborcu.example": ("peak", "#127C9C", "#E7FAFF"), "hobnailoutfitters.example": ("burst", "#2B2B2B", "#F08A24"), "brasshingehardware.example": ("check", "#D62828", W),
    "gantrytire.example": ("ring", "#FFD400", "#141414"), "trivetandloom.example": ("tile", "#7A2E3A", "#F7C8B5"), "stallworth.example": ("half", "#2F4B3C", "#E8D9A8"),
    "cartwheelglass.example": ("gear", "#CDEFF7", "#0C5C75"), "sandgateauto.example": ("arrow", "#E4572E", "#FFF3E6"), "roostandpaddock.example": ("house", "#A62B1F", "#FCE8C8"),
    "sorrelthimble.example": ("petal", "#3D348B", "#E0D7FF"), "lockmerestorage.example": ("key", "#0057B8", "#FFE14D"), "pinegable.example": ("house", "#1B5E3B", "#EAF7D6"),
    "thistledownliving.example": ("burst", "#E7DAF3", "#6B2FA0"), "bellwickair.example": ("moon", "#EF3E36", "#FFE8D6"), "marlpitpest.example": ("hex", "#D7E8B0", "#38541B"),
    "fennwick.example": ("bars", "#101F33", "#8AD1C2"), "eavesmoor.example": ("peak", "#56616B", W), "palisaderow.example": ("star", "#0B2A4A", "#E8C27A"),
    "biscuitstreet.example": ("half", "#FFB81C", "#8B1E12"), "longtablekitchens.example": ("fork", "#F4E9DA", "#B23A1E"), "tallgrassresorts.example": ("leaf", "#E3C16F", "#3F4A1A"),
    "marigoldclubs.example": ("petal", "#F28C00", "#FFF6DB"), "pierninecruises.example": ("river", "#00485E", "#A5E6EF"), "eelgrass-hotels.example": ("moon", "#C8DAD3", "#1F4D45"),
    "tarrowlogistics.example": ("arrow", "#1A1A1A", "#FF5A36"), "satchelbyparcel.example": ("check", "#6A3D1D", "#FFD9A0"), "ironbridgewaste.example": ("gear", "#2E6F40", "#E9F5DB"),
    "ashgrove-utilities.example": ("bolt", "#FFE066", "#2B2D42"), "blackthornwater.example": ("drop", "#0B4EA2", "#CFE8FF"), "crosswindshuttle.example": ("dots", "#D9F0E4", "#0C6B58"),
}
write("icons.json", {d: "data:image/svg+xml," + quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><path fill="{bg}" d="M0 0h40v40H0z"/><g fill="{fg}">{SHAPES[s]}</g></svg>', safe="/:=' ")
                     for d, (s, bg, fg) in MARKS.items()})

# ---- score, order and check the rows ----
run(HERE.parent / "rank_sample.py", "--rules", "rules.json", "--accounts", "accounts_in.json", "--out", "accounts.json")
rules, ranked, cust = read("rules.json"), read("accounts.json"), read("customers.json")
rows, out = ranked["accounts"], ranked["excluded"]

# ---- customer test: the companies Cordlark names as buyers against ten it does not name ----
result, said = score(cust, read("accounts_in.json"), rules)       # make_sample.py also holds these rows to their saved pages first
print("\n".join(said))
write("customer_test.json", result)

# ---- words ----
e = html.escape
def table(head, body):
    return "<table><thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table>"

steps = list(zip(rules["employee_points"], rules["location_points"]))
size_table = table(["Employees", "or locations", "Points"], [[f"{a:,}+" if a else f"Under {steps[-2][0][0]:,}", f"{b:,}+" if b else f"Under {steps[-2][1][0]:,}", p] for (a, p), (b, _) in steps])
point = {p["key"]: p for p in rules["points"]}
value_table = lambda key: table([e(point[key]["label"]), "Points"], [[e(v["label"]), v["points"]] for v in point[key]["values"].values()] + [["Not found", 0]])
asks = "".join(f"<li><b>{e(p['label'])}, {p['max']} points.</b> {e(p['asks'])} {e(p['because'])}</li>" for p in rules["points"])
event_table = table(["Best dated event", "Points"], [[e(v["label"].replace(", 2026", "")), v["points"]] for v in rules["event_points"].values()])
stopped = [x for x in out if x.get("cat") in ("failed check", "duplicate")]
names = lambda cat: [x["n"] for x in out if x.get("cat") == cat]
join = lambda xs: ", ".join(xs[:-1]) + " and " + xs[-1]
switch = sum(1 for a in rows if a.get("lane") == "switch")
units = sum(1 for a in rows if a.get("unit"))
unit_note = f"{units} {'is' if units == 1 else 'are'} marked One unit: the event and the size belong to one unit of a larger company." if units else ""
WHY = {"no openable": "no page to open for its event", "size has no public link": "its size had no public page", "event belongs to a unit": "the event was one unit’s, the size its parent’s", "same domain": "the same company, found twice"}
reasons = "".join(f"<li><b>{e(x['n'])}</b>: {next(v for k, v in WHY.items() if x['reason'].startswith(k))}</li>" for x in stopped)

words = {
    "headline": "<span><b>{n:tag=cc_replace}</b> are changing phone systems.</span> <span><b>{n:tag=ai_cx}</b> put AI on the line.</span>",
    "lede": "{n:all} companies with many sites and a dated reason to talk to Cordlark, ranked on the four points its head of sales would ask about. Each cord is one account, plugged in as high as its score.",
    "byline": "Built by Aaron Holmblad. Not affiliated with Cordlark.",
    "foot": "<b>Built by Aaron Holmblad. Not affiliated with Cordlark.</b> Cordlark is invented, and so is every company, quote and number on this page. It shows what a ranked sample looks like. Read on Dec 1, 2026.",
    "method": f"""
<details open><summary>How an account is scored</summary><div class="two">
<div><p>Four points make up the 100. They were picked as the questions Cordlark’s {e(rules['picked_for'].lower())} would ask, and the weights are an assumption: drag them at the top of the page.</p><ul>{asks}</ul><p>High fit starts at {rules['tiers']['high']} and Medium fit at {rules['tiers']['medium']}. Both can be moved at the top of the page.</p><p>A company that counts sites and not staff is scored on its locations. With no public size there is no score, and the account sits in its own group.</p><p>{switch} accounts are marked Switch play: a rival names them as a customer on a public page. They come last in their tier. {unit_note}</p><p>The event, the phones and the calls each need their own quote, and the size needs a public link. When nothing public was found on the phones or the calls, that point earns 0 and the row says so.</p></div>
<div class="tables">{size_table}{event_table}{value_table("phones")}{value_table("calls")}</div></div></details>
<details><summary>Who Cordlark sells to</summary><div class="two">
<div><p>Cordlark publishes no target list, so this profile is inferred from its homepage. Companies with many sites come first, at a moment when the phones are already in question. The four points and their weights are an assumption too.</p></div>
<div class="said"><blockquote>One phone and contact center platform for companies with many sites.</blockquote><blockquote>Most customers come to us in the middle of a change: an old system reaching its end, a merger, or a run of new sites to open.</blockquote><p>Both from the Cordlark homepage</p></div></div></details>
<details><summary>Do Cordlark’s own customers score high?</summary><div class="two">
<div><p>Mostly. Set side by side, a customer outscores a company Cordlark does not name <b>{{test:share}}% of the time</b>. Ties count half. A coin flip would give 50%, and size alone gives {{test:size_share}}%.</p>
<p>The {{test:customers}} customers are the ones named on Cordlark’s homepage. The {{test:others}} others are {{test:others_from}}. Whether any of those already uses Cordlark is unknown.</p>
<p>Two points are left out, because buying Cordlark changes them: {{test:left_out}}. So this tests size and calls only, stretched to 100. With {{test:customers}} customers it is a rough check, and companies on a homepage tend to be big ones.</p>
<p>The clearest miss is Bramble Pharmacy: 850 people, a low score, and still a customer. So smaller firms do buy.</p></div>
{{test:table}}</div></details>
<details><summary>What is covered and what is missing</summary><div class="two">
<div><p>{{n:all}} companies, each with a quote for its event, its link and its date. {sum(1 for a in rows if len(a.get("facts") or {}) == 2)} have a quote for both their phones and their calls. {{n:held=nosize}} of them have no public size. The newest event is from November 2026 and the oldest from December 2025.</p></div>
<div><p>Not here: names or contact details of people, companies outside the US, and whether an account already uses Cordlark. That status is unknown for every row.</p></div></div></details>
<details><summary>Who was left out on purpose</summary><div class="two">
<div><p>The {len(names('customer'))} customers Cordlark names: {e(join(names('customer')))}. Its reseller {e(join(names('partner') + names('rival')).replace(', ', ', and its rivals ', 1))}.</p></div>
<div><p>{len(stopped)} rows that failed a check:</p><ul>{reasons}</ul></div></div></details>""",
}
write("design/words.json", words)
run(KIT / "from_sample.py", "--accounts", "accounts.json", "--rules", "rules.json", "--page", "page.json", "--test", "customer_test.json", "--out", "design/data.json")
run(KIT / "build.py", "design", "--out", "ranked.html")
