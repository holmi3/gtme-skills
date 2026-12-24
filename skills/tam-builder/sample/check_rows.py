#!/usr/bin/env python3
"""check_rows.py: hold every row of a ranked sample against the saved copy of its source page, before scoring. Standard library only.

    python3 check_rows.py --accounts accounts_in.json --pages pages [--seller acme.example]
    python3 check_rows.py --check        # runs its own small test on invented rows

pages/ is what scripts/fetch_pages.py writes: pages/<domain>/<slug>.txt with URL, READ, SOURCE and, when the page says it,
PUBLISHED on top. Save a page it can't reach with --import-text (and --published when you can see the date).
A row finds its page by tim_url. --seller names the seller's own domain, whose saved pages list its customers and partners.

Stops on: a quote that is not on its page word for word ("..." may join two pieces), a page that never names the company, a
date the page doesn't carry, a size whose number is not quoted from a saved page, a company the seller names on its own pages.
Every fact behind an extra scoring point ("facts") is held the same way: its quote on its own page, the company named, the date.
A row with a size needs size_q: the page's words that give it, with every number the row uses ("..." joins two pages' words).
A quote for the event or the size that says "not", "never" or "no longer", or that comes right after one on its page, stops too. A fact's
quote only gets a warning, because "we do not book online yet" can be the fact itself.
Optional row fields: date_q (the page's words that give the event's date, when that isn't the day it was published), seller_note
(why a mention on the seller's site is not about this company), neg_note (why the event is the "not" itself, as in "will not renew
its phone contract").
What it can't judge: whether "why" and "why_seller" stay inside what the page says, whether size_q counts the right thing,
whether a fact's value fits its quote, or a "not" that stands further off ("has not announced plans to open") or that "..." skips.
That is the facts review's job.
"""
import argparse, json, re, sys, tempfile, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from apply_evidence import NEG_INSIDE, denied, norm, real_date, url_key  # noqa: E402
from fetch_pages import root_domain  # noqa: E402

MONTHS = "January February March April May June July August September October November December".split()
SUFFIX = r"(?:,? (?:inc|incorporated|corp|corporation|co|company|companies|llc|ltd|limited|plc|p\.l\.c|lp|ag|se|nv|n\.v|ab|asa|gmbh|spa|s\.a|holdings|group)\.?)+$"
ANY_DATE = rf"\b(?:(?:{'|'.join(m[:3].lower() for m in MONTHS)})[a-z]*\.? \d{{1,2}},? ?\d{{4}}|\d{{1,2}} (?:{'|'.join(m[:3].lower() for m in MONTHS)})[a-z]* \d{{4}}|\d{{4}}-\d{{2}}-\d{{2}})\b"
# first words that many companies share: alone they don't show who a page is about
COMMON = set("""the inc corp company group international holdings financial partners global national american america first united
general bank home health medical care central city county state north south east west northern southern eastern western new great
best best's advanced premier standard pacific atlantic capital community family one public royal service services union university""".split())


def fold(s):
    """Same case, plain letters: accents off, "&" as "and", curly quotes and odd hyphens straight."""
    s = re.sub("[\u00ad\u200b-\u200d\u2060\ufeff]", "", s or "").translate(str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2010": "-", "\u2011": "-", "\u2013": "-", "\u00a0": " "}))
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.replace("&", " and ")).strip()


def load(folder):
    """url_key -> a saved page: file, published, domain, text (lower case, for quotes) and cased (for names)."""
    got = {}
    for f in sorted(Path(folder).glob("*/*.txt")):
        head, _, body = f.read_text(encoding="utf-8-sig", errors="replace").partition("\n\n")
        meta = dict(ln.split(": ", 1) for ln in head.splitlines() if ": " in ln)
        if "URL" in meta:
            body = meta.get("TITLE", "") + " \n " + body
            got[url_key(meta["URL"])] = {"file": f"{f.parent.name}/{f.name}", "published": meta.get("PUBLISHED", "").strip(), "domain": f.parent.name, "text": norm(body), "cased": fold(body)}
    return got


def whole(words):
    """The words as they stand: "40 depots" is not in "140 depots", nor "900 staff" in "2,900 staff"."""
    return rf"(?<![a-z0-9])(?<!\d[.,]){re.escape(words)}(?![a-z0-9])(?![.,]\d)"


def says(text, words):
    return re.search(whole(words), text) is not None


def names(company):
    """The names a page may use: the full one, without Inc. or The, and any name in brackets."""
    out = []
    for n in [re.sub(r"\(.*?\)", "", company)] + re.findall(r"\((.*?)\)", company):
        n = fold(n)
        short = re.sub(SUFFIX, "", n, flags=re.I)
        out += [n] + [s for s in (short, re.sub(r"^The ", "", short)) if s.lower() not in COMMON]
    return [n for n in dict.fromkeys(out) if n]


def first_word(company):
    """The first word that tells this company from others, or '' when it is short or shared by many."""
    first = re.split(r"[^A-Za-z0-9']+", names(company)[-1])[0]
    return first if len(first) > 3 and first.lower() not in COMMON else ""


def named(cased, options):
    """Case counts, so "hit your target" is not the company Target. NVIDIA/Nvidia, eBay/EBay, and DocuSign/Docusign are the same."""
    forms = set()
    for n in options:
        forms.update((n, n.upper(), n[0].upper() + n[1:]))
        if n.isupper() and len(n) > 3:
            forms.add(n.capitalize())
        if re.search(r"[a-z][A-Z]", n):
            forms.add(re.sub(r"[A-Za-z]+", lambda m: m.group(0).capitalize() if re.search(r"[a-z][A-Z]", m.group(0)) else m.group(0), n))
    return any(re.search(rf"(?<![A-Za-z0-9]){re.escape(f)}(?![A-Za-z0-9])", cased) for f in forms)


def about(cased, company):
    """How the page names this company: "name", "first word" (perhaps another company) or None."""
    if named(cased, names(company)):
        return "name"
    return "first word" if first_word(company) and named(cased, [first_word(company)]) else None


def dated(given, text):
    """True when the text gives this date, in figures (2026-06-04, 2026/6/4) or written out."""
    y, m, *d = given.split("-")
    full = MONTHS[int(m) - 1].lower()
    month = rf"(?:{full}|{full[:3]}\.?" + (r"|sept\.?" if m == "09" else "") + ")"
    if not d:
        return re.search(rf"\b{month}(?: \d{{1,2}}(?:st|nd|rd|th)?)?,? ?{y}\b", text) is not None or f"{y}-{m}" in text
    n = rf"0?{int(d[0])}(?:st|nd|rd|th)?"
    return given in text or re.search(rf"\b(?:{y}/0?{int(m)}/0?{int(d[0])}|{month} {n}(?:, ?| ){y}|{n} (?:of )?{month},? {y})\b", text) is not None


def in_figures(given, words):
    """06/04/2026 or 04.06.2026. Countries differ on the order, so this only counts for words picked out in date_q."""
    y, m, *d = given.split("-")
    if not d:
        return False
    m, d = int(m), int(d[0])
    return re.search(rf"(?<!\d)(?:0?{m}[/.]0?{d}|0?{d}[/.]0?{m})[/.]{y}(?!\d)", words) is not None


def date_problem(x, page):
    given, published = str(x.get("pub_date") or ""), page["published"]
    if not real_date(given):
        return f'pub_date must read 2026-06-04 or 2026-06, not "{given}"'
    if x.get("date_q"):
        if not says(page["text"], norm(x["date_q"])):
            return f"date_q is not word for word on {page['file']}"
        return None if dated(given, norm(x["date_q"])) or in_figures(given, x["date_q"]) else f"date_q doesn't give the date {given}"
    if published:
        return None if published.startswith(given) else f"pub_date is {given} but {page['file']} was published {published}; fix it, or quote the words that give the event's own date in date_q"
    return None if dated(given, page["text"]) else f"pub_date is {given} but {page['file']} doesn't show that date; fix it, quote the page's own date in date_q, or find a dated source"


def split(quote):
    """The pieces of a quote joined by "..."."""
    return [p for p in (norm(p).strip(" ,;:") for p in re.split(r"\[?(?:\u2026|\.\.\.)\]?", quote or "")) if p]


def negated(pieces, texts):
    """The first piece that says "not", or that follows a "not" everywhere it stands, or None. "Without" is fine here: it seldom undoes an event or a size."""
    for p in pieces:
        spots = [denied(t, m.start()) for t in texts for m in re.finditer(whole(p), t)]
        if any(m.group() != "without" for m in NEG_INSIDE.finditer(p)) or (spots and all(spots)):
            return p
    return None


ONES = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
SPELLED = {**{w: i for i, w in enumerate(ONES, 1)}, **{t + (f"-{o}" if i else ""): n + i for n, t in zip(range(20, 100, 10), "twenty thirty forty fifty sixty seventy eighty ninety".split()) for i, o in enumerate([""] + ONES[:9])}}


def figures(words):
    """Every number the words give, in figures or, up to ninety-nine, spelled out."""
    got = {round(float(v.replace(",", "")) * {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6}.get(unit, 1)) for v, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?) ?(thousand|million|k|m)?(?:st|nd|rd|th)?\b", words)}
    longest = "|".join(sorted(SPELLED, key=len, reverse=True))
    return got | {SPELLED[w] for w in re.findall(rf"\b({longest})\b(?!-(?:{'|'.join(ONES[:9])})\b)(?! (?:hundred|thousand|million))", words)}


def size_problem(x, pages):
    sizes = [x[k] for k in ("employees", "locations") if x.get(k)]
    odd = next((n for n in sizes if not isinstance(n, int)), None)
    if odd is not None:
        return f'the size must be a whole number, not "{odd}"'
    if x.get("size_show") and sizes[0] not in figures(norm(x["size_show"])):
        return f'size_show "{x["size_show"]}" is not the size {sizes[0]:,}'
    parts = split(x.get("size_q"))
    if not parts:
        return f"no size_q: quote the words that give the size {sizes[0]:,}, or leave the size out"
    bare = next((q for q in parts if not re.search(r"[a-z]{3}", q)), None)
    if bare:
        return f'size_q "{bare}" is only a number; quote the words around it that say what it counts'
    for n in sizes:
        if not any(n in figures(q) for q in parts):
            return f"size_q doesn't give the number {n:,}"
    source = pages.get(url_key(x["size_url"])) if x.get("size_url") else None
    if x.get("size_url") and not source:
        return f"no saved page for its size_url {x['size_url']}"
    who = re.sub(r"\(.*?\)", "", x["n"]) if x.get("unit") else x["n"]      # a unit's size can't come from a page about its parent only
    for q in parts:
        where = [p for p in pages.values() if says(p["text"], q)]
        if not where:
            return f'size_q is not word for word on any saved page: "{q[:90]}"'
        if not any(named(p["cased"], names(who)) if x.get("unit") else about(p["cased"], who) for p in where):
            return f"size_q is on {where[0]['file']}, which never names it"
        if negated([q], [source["text"]] if source and says(source["text"], q) else [p["text"] for p in where]):
            return f'the page says "not" about its size: "{q[:90]}". Quote words that state the size, or leave the size out'
    return None if not source or any(sizes[0] in figures(q) and says(source["text"], q) for q in parts) else f"size_q is not on the page it links to, {source['file']}: that page must give the {sizes[0]:,}"


def fact_problem(x, f, pages):
    page = pages.get(url_key(f.get("url")))
    if not page:
        return f"no saved page for {f.get('url') or '(no url)'}"
    pieces = split(f.get("q"))
    lost = in_order(page["text"], pieces)
    if lost or not any(len(p.split()) >= 3 for p in pieces):
        return f'not word for word on {page["file"]}: "{(lost or "(quote missing or under three words)")[:90]}"'
    who = re.sub(r"\(.*?\)", "", x["n"]) if x.get("unit") else x["n"]
    if not (named(page["cased"], names(who)) if x.get("unit") else about(page["cased"], who)):
        return f"{page['file']} never names it, so the fact may be about someone else"
    if f.get("date") == "not stated":
        return None
    return (date_problem({"pub_date": f.get("date"), "date_q": f.get("date_q")}, page) or "").replace("pub_date", "date") or None


def in_order(text, pieces):
    """The first piece that doesn't follow the one before it on the page, or None."""
    at = 0
    for p in pieces:
        m = re.search(whole(p), text[at:])
        if not m:
            return p
        at += m.end()
    return None


def check(rows, pages, seller=None):
    stop, warn = [], []
    own = [p for p in pages.values() if seller and (p["domain"] == seller or p["domain"].endswith("." + seller))]
    if seller and not own:
        stop.append(f"no saved page of the seller's site ({seller}); read it with fetch_pages.py --preset client")
    for x in rows:
        n, page = str(x.get("n") or "?"), pages.get(url_key(x.get("tim_url")))
        hit = next((p["file"] for p in own if named(p["cased"], names(n))), None)
        loose = [o.lower() for o in names(n) + [first_word(n)] if o]
        near = next((p["file"] for p in own if any(says(p["cased"].lower(), o) for o in loose)), None)
        if near and not hit and not x.get("seller_note"):
            warn.append(f"{n} may be named on {near}, in short or in other letters; read that page")
        if hit and x.get("seller_note"):
            warn.append(f"{n} is named on {hit}, kept because: {x['seller_note']}")
        elif hit:
            stop.append(f'{n}: the seller names it on {hit}. Read that page: a customer, partner or rival goes to "excluded". If the words mean something else, say so in seller_note')
        if not x.get("employees") and not x.get("locations"):
            warn.append(f"{n} has no size. Try its annual report, a filing, its newsroom or careers page before you leave it unscored")
        else:
            stop += [f"{n}: {m}" for m in [size_problem(x, pages)] if m]
            sized = pages.get(url_key(x.get("size_url")))
            if sized and about(sized["cased"], n) == "first word":
                warn.append(f'{n}: its size page {sized["file"]} only says "{first_word(n)}"; check that it is the same company')
        facts = x.get("facts") or {}
        if not isinstance(facts, dict) or not all(isinstance(f, dict) and all(isinstance(v, str) for v in f.values()) for f in facts.values()):
            stop.append(f'{n}: every entry in "facts" is {{"value", "q", "url", "publisher", "date"}}, all text; leave out a point you found nothing for')
            facts = {}
        for key, f in facts.items():
            wrong, its = fact_problem(x, f, pages), pages.get(url_key(f.get("url")))
            if wrong:
                stop.append(f"{n}, {key}: {wrong}")
            elif about(its["cased"], n) == "first word":
                warn.append(f'{n}, {key}: {its["file"]} only says "{first_word(n)}"; check that it is the same company')
            if not wrong and negated(split(f["q"]), [its["text"]]):
                warn.append(f'{n}, {key}: the page says "not" here; check that "{f.get("value")}" is still right: "{f["q"][:90]}"')
        if not page:
            stop.append(f"{n}: no saved page for {x.get('tim_url') or '(no tim_url)'}")
            continue
        pieces = split(x.get("tim_q"))
        lost = in_order(page["text"], pieces)
        if lost or not any(len(p.split()) >= 3 for p in pieces):
            stop.append(f'{n}: not word for word on {page["file"]}: "{(lost or "(quote missing or under three words)")[:90]}"')
        elif negated(pieces, [page["text"]]):
            if x.get("neg_note"):
                warn.append(f"{n}: the page says \"not\" about the event, kept because: {x['neg_note']}")
            else:
                stop.append(f'{n}: the page says "not" about this: "{x["tim_q"][:90]}". Quote words that state the event, or drop the row. If the "not" is the event itself, say why in neg_note')
        how = about(page["cased"], n)
        if not how:
            stop.append(f"{n}: {page['file']} never names it, so the page may be about someone else. If the page uses another name, add it in brackets: Procter & Gamble (P&G)")
        elif how == "first word":
            warn.append(f'{n}: {page["file"]} only says "{first_word(n)}"; check that it is the same company')
        if not page["published"] and not x.get("date_q") and len(set(re.findall(ANY_DATE, page["text"]))) > 1:
            warn.append(f"{n}: {page['file']} shows several dates; quote the right one in date_q")
        stop += [f"{n}: {m}" for m in [date_problem(x, page)] if m]
    return stop, warn


def self_test():
    with tempfile.TemporaryDirectory() as d:
        def save(dom, slug, url, body, published=""):
            p = Path(d) / dom / f"{slug}.txt"
            p.parent.mkdir(exist_ok=True)
            p.write_text(f"URL: {url}\nREAD: 2026-12-01\nSOURCE: script\n" + (f"PUBLISHED: {published}\n" if published else "") + f"\n{body}\n", encoding="utf-8")
        save("fernhollow.example", "news", "https://www.fernhollow.example/news/", "Fernhollow Clinics will open nine sites \u201cby spring\u201d and is choosing one phone system for all of them. It employs 900 people.", "2026-06-04")
        save("wire.example", "a", "https://wire.example/a", "May 12, 2026. Osterby Freight has agreed to buy a rival with 40 depots. It runs 60 of its own, fourteen of them abroad.")
        save("seller.example", "customers", "https://seller.example/customers", "Trusted by Marrowstone Hotels and others.")
        save("blog.seller.example", "wins", "https://blog.seller.example/wins", "How Peverell & Sons moved. Hit your target and block spam calls.")
        save("gazette.example", "b", "https://gazette.example/b?id=2", "A bank to watch. Larkbridge Bank picks a new chief. 04 June 2026. It has 2,900 employees and 140 depots.")
        save("gazette.example", "c", "https://gazette.example/c", "Also read: June 4, 2026. Vossloe Caf\u00e9 opens 12 sites in one go.", "2024-02-01")
        good = {"n": "Fernhollow Clinics", "tim_url": "https://fernhollow.example/news", "tim_q": 'will open nine sites "by spring" ... one phone system for all of them', "pub_date": "2026-06-04", "employees": 900, "size_q": "employs 900 people"}
        osterby = {"n": "Osterby Freight", "tim_url": "https://wire.example/a", "tim_q": "agreed to buy a rival with 40 depots", "pub_date": "2026-05", "locations": 60, "size_q": "It runs 60 of its own"}
        bank = {"n": "Larkbridge Bank", "tim_url": "http://www.gazette.example/b?id=2", "tim_q": "picks a new chief", "pub_date": "2026-06-04", "employees": 2900, "size_q": "2,900 employees"}
        cafe = {"n": "Vossloe Cafe, Inc.", "tim_url": "https://gazette.example/c", "tim_q": "opens 12 sites in one go", "pub_date": "2024-02-01", "locations": 12, "size_q": "opens 12 sites"}
        cases = [("clean rows", good, None), ("a date written in the text", osterby, None), ("a day written in the text", {**osterby, "pub_date": "2026-05-12"}, None), ("day first, with a zero", bank, None),
                 ("two sizes, both quoted", {**bank, "locations": 140, "size_q": "2,900 employees ... 140 depots", "size_url": "https://gazette.example/b?id=2"}, None), ("accents and Inc.", cafe, None), ("a common word on the seller's site", {**good, "n": "Target (Fernhollow Clinics)"}, None),
                 ("a mention explained", {**good, "n": "Marrowstone Hotels (Fernhollow Clinics)", "seller_note": "another company with this name"}, None),
                 ("changed quote", {**good, "tim_q": "will open ten sites by spring"}, "word for word"), ("two-word quote", {**good, "tim_q": "nine sites"}, "word for word"), ("part of a number", {**bank, "tim_q": "40 depots and nothing"}, "word for word"),
                 ("another company", {**good, "n": "Larkbridge Dental"}, "never names it"), ("only a common word shared", {**bank, "n": "Bank of Osterby"}, "never names it"),
                 ("wrong date", {**good, "pub_date": "2026-07-04"}, "was published"), ("a date from a sidebar", {**cafe, "pub_date": "2026-06-04"}, "was published"), ("wrong day in text", {**osterby, "pub_date": "2026-05-02"}, "doesn't show"),
                 ("date_q with no date", {**good, "date_q": "choosing one phone system"}, "doesn't give the date"), ("no such day", {**good, "pub_date": "2026-02-31"}, "must read"), ("page not saved", {**good, "tim_url": "https://fernhollow.example/x"}, "no saved page"),
                 ("invented size words", {**good, "size_q": "900 people work here"}, "size_q"), ("size of 900 from 2,900", {**good, "size_q": "900 employees"}, "size_q"), ("another company's size", {**good, "employees": 2900, "size_q": "2,900 employees"}, "never names it"),
                 ("a size quote for another number", {**bank, "employees": 90000, "size_q": "2,900 employees"}, "doesn't give the number"),
                 ("a customer of the seller", {**good, "n": "Marrowstone Hotels, Inc."}, "the seller names it"), ("a customer on the seller's blog", {**good, "n": "Peverell and Sons"}, "the seller names it")]
        save("wire.example", "d", "https://wire.example/d", "May 2, 2026. Nvidia names a chief. June 4, 2026. Nvidia will open nine sites. NVIDIA employs 1.001 million people.")
        save("wire.example", "e", "https://wire.example/e", "Marlowe International, 06/04/2026: we will open nine hotels and run 90.")
        save("larkbridge.example", "about", "https://larkbridge.example/about", "Call Larkbridge Bank at Suite 900.")
        chip = {"n": "NVIDIA Corp", "tim_url": "https://wire.example/d", "tim_q": "will open nine sites", "pub_date": "2026-06-04", "date_q": "June 4, 2026", "employees": 1001000, "size_q": "1.001 million people"}
        inn = {"n": "Marlowe Vacations", "tim_url": "https://wire.example/e", "tim_q": "we will open nine hotels", "pub_date": "2026-06-04", "date_q": "06/04/2026", "locations": 90, "size_q": "run 90"}
        cases += [("other capitals, and millions", chip, None), ("a date in figures", inn, None), ("quote pieces out of order", {**chip, "tim_q": "will open nine sites ... names a chief"}, "word for word"),
                  ("a size with no quote", {**bank, "size_q": ""}, "no size_q"), ("two sizes, one quoted", {**bank, "locations": 140}, "doesn't give the number 140"), ("a size quoted from another page than its link", {**bank, "size_url": "https://gazette.example/c"}, "not on the page it links to"),
                  ("a size in words", {**osterby, "locations": 14, "size_q": "fourteen of them abroad"}, None), ("a size that is a bare number", {**good, "size_q": "900"}, "only a number"),
                  ("a linked page without the number", {**bank, "size_q": "Call Larkbridge Bank ... 2,900 employees", "size_url": "https://larkbridge.example/about"}, "that page must give"),
                  ("a unit with its parent's size", {**good, "n": "Fernhollow Pharmacy (Fernhollow Clinics)", "unit": "Fernhollow Pharmacy"}, "size_q is on"), ("a shown size that differs", {**bank, "size_show": "29,000 employees"}, "size_show"),
                  ("a fact with its quote", {**bank, "facts": {"tools": {"value": "x", "q": "has 2,900 employees and 140 depots", "url": "https://gazette.example/b?id=2", "date": "2026-06"}}}, None),
                  ("a fact not on its page", {**bank, "facts": {"tools": {"value": "x", "q": "runs six old systems", "url": "https://gazette.example/b?id=2", "date": "2026-06"}}}, "tools: not word for word"),
                  ("a fact from another company's page", {**bank, "facts": {"tools": {"value": "x", "q": "names a chief", "url": "https://wire.example/d", "date": "not stated"}}}, "tools: wire.example/d.txt never names it"),
                  ("a fact with the wrong date", {**bank, "facts": {"tools": {"value": "x", "q": "picks a new chief", "url": "https://gazette.example/b?id=2", "date": "2025-06"}}}, "tools: date is 2025-06"),
                  ("a fact left empty", {**bank, "facts": {"tools": None}}, "leave out a point"),
                  ("a size typed as text", {**chip, "employees": "1,001,000"}, "whole number"), ("one common word left of the name", {**bank, "n": "First Group"}, "never names it")]
        save("wire.example", "f", "https://wire.example/f", "June 4, 2026. Pellmere Stores said it will not open a new support hub. It does not employ 6,800 people; it employs 5,200 people. Pellmere will not renew its phone contract. It has not only two brands but 90 stores. We do not book online yet.")
        save("wire.example", "g", "https://wire.example/g", "June 4, 2026. Pellmere Stores, a not-for-profit grocer, will open nine sites without closing any. It has no plans to open a depot this year.")
        save("wire.example", "h", "https://wire.example/h", "Pellmere Stores and its franchisees employ 6,800 people.")
        shop = {"n": "Pellmere Stores", "tim_url": "https://wire.example/f", "tim_q": "has not only two brands but 90 stores", "pub_date": "2026-06-04", "employees": 5200, "size_q": "it employs 5,200 people"}
        online = {"online": {"value": "phone only", "q": "We do not book online yet", "url": "https://wire.example/f", "date": "2026-06"}}
        cases += [("not only", shop, None), ("an event that is not happening", {**shop, "tim_q": "it will not open a new support hub"}, 'says "not" about this'),
                  ("an event quoted from after the not", {**shop, "tim_q": "open a new support hub"}, 'says "not" about this'), ("a not left out with ...", {**shop, "tim_q": "said it will ... open a new support hub"}, 'says "not" about this'),
                  ("a not that is the event", {**shop, "tim_q": "will not renew its phone contract", "neg_note": "the contract ends"}, None),
                  ("a size it does not have", {**shop, "employees": 6800, "size_q": "does not employ 6,800 people"}, "about its size"), ("not-for-profit, and without", {**shop, "tim_url": "https://wire.example/g", "tim_q": "a not-for-profit grocer, will open nine sites without closing any"}, None),
                  ("no plans for the event", {**shop, "tim_url": "https://wire.example/g", "tim_q": "no plans to open a depot"}, 'says "not" about this'), ("an event quoted from after no plans", {**shop, "tim_url": "https://wire.example/g", "tim_q": "open a depot this year"}, 'says "not" about this'),
                  ("a size its own page denies", {**shop, "employees": 6800, "size_q": "employ 6,800 people", "size_url": "https://wire.example/f"}, "about its size"), ("a size quoted from after the not", {**shop, "employees": 6800, "size_q": "employ 6,800 people", "tim_url": "https://wire.example/f", "size_url": "https://wire.example/f"}, "about its size"),
                  ("a fact that is a not", {**shop, "facts": online}, None)]
        warned = [("a not that is the event", {**shop, "tim_q": "will not renew its phone contract", "neg_note": "the contract ends"}, "the contract ends"), ("a fact that is a not", {**shop, "facts": online}, 'check that "phone only"'),
                  ("several dates on the page", {**chip, "date_q": ""}, "several dates"), ("only the first word matches", inn, "same company"),
                  ("only the first word on the size page", {**inn, "size_url": "https://wire.example/e"}, "its size page"), ("a customer's short name", {**good, "n": "Marrowstone Resorts"}, "may be named on"), ("a customer in other letters", {**good, "n": "MARROWSTONE hotels"}, "may be named on")]
        pages, bad = load(d), 0
        for what, row, want in warned:
            ok = any(want in s for s in check([row], pages, "seller.example")[1])
            bad += not ok
            print(("ok   " if ok else "FAIL ") + "warns: " + what)
        for what, row, want in cases:
            stop = check([row], pages, "seller.example")[0]
            ok = any(want in s for s in stop) if want else not stop
            bad += not ok
            print(("ok   " if ok else "FAIL ") + what + ("" if ok else f": {stop}"))
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--accounts", type=Path); ap.add_argument("--pages", type=Path)
    ap.add_argument("--seller", help="the seller's own domain, saved in the same pages folder")
    ap.add_argument("--check", action="store_true", help="run the built-in test")
    a = ap.parse_args()
    if a.check:
        return self_test()
    if not a.accounts or not a.pages:
        ap.error("--accounts and --pages are needed")
    try:
        data = json.loads(a.accounts.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        sys.exit(f"error: accounts file not found: {a.accounts}")
    except UnicodeDecodeError:
        sys.exit(f"error: {a.accounts} is not valid UTF-8; re-save it as UTF-8 JSON and retry")
    except json.JSONDecodeError as e:
        sys.exit(f"error: {a.accounts} is empty or not valid JSON ({e})")
    if not isinstance(data, dict) or not isinstance(data.get("accounts"), list):
        sys.exit(f'error: {a.accounts} has no "accounts" list')
    if not a.pages.is_dir():
        sys.exit(f"error: pages folder not found: {a.pages}")
    stop, warn = check(data["accounts"], load(a.pages), root_domain(a.seller) if a.seller else None)
    for w in warn:
        print("warning: " + w)
    if stop:
        sys.exit(f"{len(stop)} to fix, or to move to \"excluded\" with a plain reason:\n- " + "\n- ".join(stop))
    print(f"{len(data['accounts'])} rows match their saved pages")


if __name__ == "__main__":
    sys.exit(main())
