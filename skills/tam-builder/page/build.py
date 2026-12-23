#!/usr/bin/env python3
"""build.py: join one company's design with the page engine into a single HTML file. Standard library only.

    python3 build.py <company-folder> --out page.html

The folder holds data.json (from from_tam.py or from_sample.py), design.json (what was read on the company's site and what
was decided from it), words.json (every sentence on the page), look.css, screen.html, look.js and fonts/. The format of
each is in README.md. The build stops, and says why, when a page would miss the bar: an unfinished design note, a number in
the headline that was typed instead of counted, a row with no quote or link, a missing control, or an outside request.
"""
import argparse, base64, html, json, re, sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
NOTE = {"palette": "their colors, read from the live page", "type": "their fonts and the closest free ones",
        "signature": "the one detail that makes the site theirs, and how the page uses it",
        "picture": "what the big picture is, and why it fits this company", "finding": "the headline finding"}
MOUNTS = ["tiers", "tags", "picture", "cuts", "points", "reset-cuts", "reset-points", "filters", "search", "clear", "count", "rows", "csv"]
FILES = ["data.json", "design.json", "words.json", "look.css", "screen.html", "look.js"]
BANNED = [(r"\u2014", "an em dash"), (r"\bICP\b", '"ICP" (you were not told theirs; say "inferred profile")'),
          (r"\bnot (?:yet )?(?:a customer|customers)\b", '"not a customer" (say the status is unknown)'),
          (r"\b(?:TODO|TBD|FIXME)\b|(?i:\blorem ipsum\b)", "a working note")]
OUTSIDE = re.compile(r"""(?:url\(\s*["']?|@import\s+["']?|src(?:set)?\s*=\s*["']?|href\s*=\s*["']?|fetch\(\s*["'`])(?:https?:)?//""")
plain = lambda s: html.unescape(re.sub(r"<[^>]*>", "", str(s)))                  # what a reader sees
no_links = lambda s: re.sub(r"<a\b[^>]*>", "", s)                                # a link to a source is fine; a load is not
COUNT = re.compile(r"\{n:([^{}]*)\}")
TEST = re.compile(r"\{test:([^{}]*)\}")


def counted(expr, accounts):
    """{n:all}, {n:tag=a,b}, {n:held=nosize}, {n:facet.size=10,000+}; join conditions with ';'. '|' separates values that hold a comma."""
    hits = accounts
    for cond in [] if expr.strip() == "all" else expr.split(";"):
        key, eq, want = (x.strip() for x in cond.partition("="))
        if key in ("tier", "total", "rank"):
            raise ValueError(f"{{n:{expr}}}: a {key} count changes when the viewer moves the cut-offs, so it can't be fixed in the text")
        if not eq or not (key in ("tag", "held") or key.startswith("facet.")):
            raise ValueError(f"{{n:{expr}}}: use all, tag=, held= or facet.<key>=")
        values = {v.strip() for v in want.split("|" if "|" in want or key.startswith("facet.") else ",")}
        get = (lambda a: a["facets"].get(key[6:])) if key.startswith("facet.") else (lambda a: a.get(key))
        found = [a for a in hits if get(a) in values]
        if not found:
            raise ValueError(f"{{n:{expr}}} counts nothing; check the key")
        hits = found
    return len(hits)


def tested(key, d):
    """{test:share}, {test:middle_customer} and the rest of customer_test.json; {test:table} lists the scored rows, {test:earlier} the results before the points changed."""
    t = d.get("test")
    if not t:
        raise ValueError(f"{{test:{key}}}: there is no customer test in data.json (from_sample.py --test)")
    if key == "none" and t["share"] is None:
        return f"There is no customer test: only {t['customers']} customers and {t['others']} companies like them could be scored, too few to say anything."
    if t["share"] is None and key != "earlier" or key == "none":
        raise ValueError(f"{{test:{key}}}: " + ("too few companies were scored, so the page can only say {test:none}" if t["share"] is None else "there is a result; show it"))
    if key == "table":
        extra = [p for p in d["parts"] if p["key"] in t["rows"][0]["parts"]]
        cells = lambda tag, xs: "<tr>" + "".join(f"<{tag}>{x}</{tag}>" for x in xs) + "</tr>"
        rows = [cells("td", [f"<b>{html.escape(r['n'])}</b> <small>customer</small>" if r["customer"] else html.escape(r["n"]), *("not found" if r["parts"][p["key"]] is None else r["parts"][p["key"]] for p in extra), f"<b>{r['score']}</b>"]) for r in t["rows"]]
        return f'<table class="buyers"><thead>{cells("th", ["Company", *(html.escape(p["short"]) for p in extra), "Score"])}</thead><tbody>{"".join(rows)}</tbody></table>'
    if key == "earlier":
        return " and ".join(f"{s}%" for s in t["earlier"])
    if not isinstance(t.get(key), (int, str)):
        raise ValueError(f"{{test:{key}}}: use table, earlier, share, size_share, customers, others, middle_customer, middle_other, middle_account, others_from, left_out, unscored or unscored_others")
    return html.escape(str(t[key]))


def check(d, design, words, screen, css, js):
    bad = []
    for k, why in NOTE.items():
        if len(str(design.get("note", {}).get(k, "")).split()) < 6:
            bad.append(f"design.json note.{k} is missing or too thin: {why}")
    for k in ("site", "studied_on", "built_by", "fonts"):
        if not design.get(k):
            bad.append(f"design.json has no {k}")
    for m in MOUNTS:
        if f'data-tam="{m}"' not in screen:
            bad.append(f'screen.html has no data-tam="{m}"')
    used = set(re.findall(r'data-word="([\w-]+)"', screen))
    for k in sorted(used - set(words)):
        bad.append(f"words.json has no {k!r}, which screen.html asks for")
    for k in ("headline", "byline", "method"):
        if k not in used:
            bad.append(f'screen.html never shows data-word="{k}"')
    if not COUNT.search(words.get("headline", "")):
        bad.append("the headline carries no counted number; write it as {n:...}")
    if re.search(r"\d", re.sub(r"\b(?:19|20)\d\d\b", "", plain(COUNT.sub("", words.get("headline", ""))))):
        bad.append("the headline has a typed number; write it as {n:...} so it is counted from the data")
    if f"not affiliated with {d['seller']}".lower() not in plain(words.get("byline", "")).lower():
        bad.append(f'the byline must say who built it and "Not affiliated with {d["seller"]}"')
    if sum(p["max"] for p in d["parts"]) != 100:
        bad.append("the part maximums must add up to 100")
    for kind, keys in (("tag", [t["key"] for t in d["tags"]]), ("tier", [t["key"] for t in d["tiers"] + d.get("held", [])]), ("part", [p["key"] for p in d["parts"]])):
        for k in keys:
            if not re.search(rf"--{kind}-{re.escape(k)}\s*:", css):
                bad.append(f"look.css never sets --{kind}-{k}")
    if d.get("test"):
        t, used = d["test"], set(TEST.findall(" ".join(words.values())))
        for k in (["none"] if t["share"] is None else ["share", "table", "others_from", "left_out"]) + [k for k in ("earlier", "unscored", "unscored_others") if t[k] and (k == "earlier" or t["share"] is not None)]:
            if k not in used:
                bad.append(f"words.json never shows {{test:{k}}}: " + {"earlier": "the points or the companies changed after a customer test, and the page has to say what it gave before", "unscored": "some of the seller's customers were not scored",
                           "unscored_others": "some of the other companies had no public size", "none": "the page has to say there was no customer test"}.get(k, "the customer test is not told in full"))
    if "TAM.picture(" not in js:
        bad.append("look.js never calls TAM.picture(...)")
    seen = set()
    for a in d["accounts"]:
        who = a.get("name") or a.get("id")
        if a["id"] in seen:
            bad.append(f"{who}: id used twice")
        seen.add(a["id"])
        if not a.get("why") or not a.get("why_seller"):
            bad.append(f"{who}: needs why (one plain line) and why_seller")
        if not a["evidence"] and not d.get("quotes_optional"):
            bad.append(f"{who}: no quote and source link")
        if a.get("icon") and not a["icon"].startswith("data:"):
            bad.append(f"{who}: its icon loads from outside; use a data: image")
        for e in a["evidence"]:
            if not (e.get("quote") or "").strip() or not re.match(r"https?://", e.get("url") or "") or not (e.get("date") or e.get("date_note")):
                bad.append(f"{who}: evidence needs a quote, a link and a date")
    text = {f"words.json {k}": v for k, v in words.items()}
    text.update({f"{a['name']} {k}": a.get(k) or "" for a in d["accounts"] for k in ("why", "why_seller", "note", "sub", "owner_basis")})
    text.update({f"the label {x['label']!r}": f"{x['label']} {x.get('means', '')}" for x in d["tags"] + d["tiers"] + d.get("held", []) + d["parts"] + d["facets"]})
    text["customers.json others_from"] = (d.get("test") or {}).get("others_from", "")
    text["screen.html"] = re.sub(r"<!--.*?-->", "", screen, flags=re.S)
    for where, t in text.items():
        for rx, what in BANNED:
            if re.search(rx, plain(t), re.I if "customer" in rx else 0):
                bad.append(f"{where} has {what}")
    for name, src in [("look.css", css), ("screen.html", no_links(screen)), ("look.js", no_links(js))] + [(f"words.json {k}", no_links(v)) for k, v in words.items()]:
        if OUTSIDE.search(src):
            bad.append(f"{name} loads something from outside; the page must open from disk on its own")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path); ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    missing = [f for f in FILES if not (a.folder / f).exists()]
    if missing:
        sys.exit(f"{a.folder} has no {', '.join(missing)}")
    data, design, words, css, screen, js = (json.loads(t) if f.endswith(".json") else t for f in FILES for t in [(a.folder / f).read_text(encoding="utf-8")])
    bad = check(data, design, words, screen, css, js)
    for k, v in words.items():
        try:
            words[k] = COUNT.sub(lambda m: f"{counted(m.group(1), data['accounts']):,}", v)
            words[k] = TEST.sub(lambda m: tested(m.group(1).strip(), data), words[k])
        except ValueError as err:
            bad.append(f"words.json {k}: {err}")
    faces = ""
    for f in design.get("fonts") or []:
        p = a.folder / "fonts" / f["file"]
        if not p.exists():
            bad.append(f"fonts/{f['file']} is missing (get_fonts.py fetches open fonts)")
            continue
        faces += (f"@font-face{{font-family:'{f['family']}';font-weight:{f['weight']};font-style:{f.get('style', 'normal')};font-display:block;"
                  f"src:url(data:font/woff2;base64,{base64.b64encode(p.read_bytes()).decode()}) format('woff2')}}\n")
    if bad:
        sys.exit("Not built:\n- " + "\n- ".join(bad[:40]) + (f"\n- and {len(bad) - 40} more" if len(bad) > 40 else ""))
    # url(art/x.jpg) in look.css becomes part of the file
    kinds = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp", "svg": "svg+xml"}
    css = re.sub(r"url\(\s*[\"']?(art/[\w./-]+\.(\w+))[\"']?\s*\)", lambda m: f"url(data:image/{kinds[m[2].lower()]};base64,{base64.b64encode((a.folder / m[1]).read_bytes()).decode()})", css)
    data["words"] = words
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = (f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{design.get("title") or "Accounts for " + data["seller"]}</title>\n<style>\n{faces}{(KIT / "base.css").read_text(encoding="utf-8")}\n{css}\n</style>\n</head>\n<body>\n{screen}\n'
            f'<script type="application/json" id="tam-data">{blob}</script>\n<script>\n{(KIT / "engine.js").read_text(encoding="utf-8")}\n{js}\nTAM.start();\n</script>\n</body>\n</html>\n')
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"{a.out}: {len(data['accounts'])} accounts, {len(page.encode()) // 1024} KB. Headline: {re.sub(r'<[^>]*>', ' ', words['headline'])}")


if __name__ == "__main__":
    main()
