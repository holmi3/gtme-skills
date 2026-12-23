#!/usr/bin/env python3
"""check_rows.py: hold every row of a ranked sample against the saved copy of its source page, before scoring. Standard library only.

    python3 check_rows.py --accounts accounts_in.json --pages pages [--seller acme.example]
    python3 check_rows.py --check        # runs its own small test on invented rows

pages/ is what scripts/fetch_pages.py writes: pages/<domain>/<slug>.txt with URL, READ, SOURCE and, when the page says it,
PUBLISHED on top. Save a page it can't reach with --import-text (and --published when you can see the date).
A row finds its page by tim_url. --seller names the seller's own domain, whose saved pages list its customers and partners.

Stops on: a quote that is not on its page word for word ("..." may join two pieces), a page that never names the company, a
date the page doesn't carry, a size_q that is on no saved page, a company the seller names on its own pages.
Optional row fields: date_q (the page's words that give the event's date, when that isn't the day it was published), size_q (the
page's words that give the size), seller_note (why a mention on the seller's site is not about this company).
What it can't judge: whether "why" and "why_seller" stay inside what the page says. That is the facts review's job.
"""
import argparse, json, re, sys, tempfile, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from apply_evidence import norm, real_date, url_key  # noqa: E402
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
        head, _, body = f.read_text(encoding="utf-8", errors="replace").partition("\n\n")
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
    """Case counts, so "hit your target" is not the company Target. NVIDIA and Nvidia, or eBay and EBay, are the same."""
    forms = {f for n in options for f in (n, n.upper(), n[0].upper() + n[1:], n.capitalize() if n.isupper() and len(n) > 3 else n)}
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


def size_problem(x, pages):
    q, n = norm(x["size_q"]), x.get("employees") or x["locations"]
    if not isinstance(n, int):
        return f'the size must be a whole number, not "{n}"'
    figures = [round(float(v.replace(",", "")) * {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6}.get(unit, 1)) for v, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?) ?(thousand|million|k|m)?\b", q)]
    if n not in figures:
        return f"size_q doesn't give the number {n:,}"
    where = [p for p in pages.values() if says(p["text"], q)]
    if not where:
        return "size_q is not word for word on any saved page"
    return None if any(about(p["cased"], x["n"]) for p in where) else f"size_q is on {where[0]['file']}, which never names it"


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
        elif x.get("size_q"):
            stop += [f"{n}: {m}" for m in [size_problem(x, pages)] if m]
        if not page:
            stop.append(f"{n}: no saved page for {x.get('tim_url') or '(no tim_url)'}")
            continue
        pieces = [p for p in (norm(p).strip(" ,;:") for p in re.split(r"\[?(?:\u2026|\.\.\.)\]?", x.get("tim_q") or "")) if p]
        lost = in_order(page["text"], pieces)
        if lost or not any(len(p.split()) >= 3 for p in pieces):
            stop.append(f'{n}: not word for word on {page["file"]}: "{(lost or "(quote missing or under three words)")[:90]}"')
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
        save("fernhollow.example", "news", "https://www.fernhollow.example/news/", "Fernhollow Clinics will open nine sites \u201cby spring\u201d and is choosing one phone system for all of them.", "2026-06-04")
        save("wire.example", "a", "https://wire.example/a", "May 12, 2026. Osterby Freight has agreed to buy a rival with 40 depots.")
        save("seller.example", "customers", "https://seller.example/customers", "Trusted by Marrowstone Hotels and others.")
        save("blog.seller.example", "wins", "https://blog.seller.example/wins", "How Peverell & Sons moved. Hit your target and block spam calls.")
        save("gazette.example", "b", "https://gazette.example/b?id=2", "A bank to watch. Larkbridge Bank picks a new chief. 04 June 2026. It has 2,900 employees and 140 depots.")
        save("gazette.example", "c", "https://gazette.example/c", "Also read: June 4, 2026. Vossloe Caf\u00e9 opens 12 sites in one go.", "2024-02-01")
        good = {"n": "Fernhollow Clinics", "tim_url": "https://fernhollow.example/news", "tim_q": 'will open nine sites "by spring" ... one phone system for all of them', "pub_date": "2026-06-04", "employees": 900}
        osterby = {"n": "Osterby Freight", "tim_url": "https://wire.example/a", "tim_q": "agreed to buy a rival with 40 depots", "pub_date": "2026-05", "locations": 60}
        bank = {"n": "Larkbridge Bank", "tim_url": "http://www.gazette.example/b?id=2", "tim_q": "picks a new chief", "pub_date": "2026-06-04", "employees": 2900}
        cafe = {"n": "Vossloe Cafe, Inc.", "tim_url": "https://gazette.example/c", "tim_q": "opens 12 sites in one go", "pub_date": "2024-02-01", "locations": 12}
        cases = [("clean rows", good, None), ("a date written in the text", osterby, None), ("a day written in the text", {**osterby, "pub_date": "2026-05-12"}, None), ("day first, with a zero", bank, None),
                 ("a size quote with its number", {**bank, "size_q": "2,900 employees"}, None), ("accents and Inc.", cafe, None), ("a common word on the seller's site", {**good, "n": "Target (Fernhollow Clinics)"}, None),
                 ("a mention explained", {**good, "n": "Marrowstone Hotels (Fernhollow Clinics)", "seller_note": "another company with this name"}, None),
                 ("changed quote", {**good, "tim_q": "will open ten sites by spring"}, "word for word"), ("two-word quote", {**good, "tim_q": "nine sites"}, "word for word"), ("part of a number", {**bank, "tim_q": "40 depots and nothing"}, "word for word"),
                 ("another company", {**good, "n": "Larkbridge Dental"}, "never names it"), ("only a common word shared", {**bank, "n": "Bank of Osterby"}, "never names it"),
                 ("wrong date", {**good, "pub_date": "2026-07-04"}, "was published"), ("a date from a sidebar", {**cafe, "pub_date": "2026-06-04"}, "was published"), ("wrong day in text", {**osterby, "pub_date": "2026-05-02"}, "doesn't show"),
                 ("date_q with no date", {**good, "date_q": "choosing one phone system"}, "doesn't give the date"), ("no such day", {**good, "pub_date": "2026-02-31"}, "must read"), ("page not saved", {**good, "tim_url": "https://fernhollow.example/x"}, "no saved page"),
                 ("invented size words", {**good, "size_q": "900 people work here"}, "size_q"), ("size of 900 from 2,900", {**good, "size_q": "900 employees"}, "size_q"), ("another company's size", {**good, "employees": 2900, "size_q": "2,900 employees"}, "never names it"),
                 ("a size quote for another number", {**bank, "employees": 90000, "size_q": "2,900 employees"}, "doesn't give the number"),
                 ("a customer of the seller", {**good, "n": "Marrowstone Hotels, Inc."}, "the seller names it"), ("a customer on the seller's blog", {**good, "n": "Peverell and Sons"}, "the seller names it")]
        save("wire.example", "d", "https://wire.example/d", "May 2, 2026. Nvidia names a chief. June 4, 2026. Nvidia will open nine sites. NVIDIA employs 1.001 million people.")
        save("wire.example", "e", "https://wire.example/e", "Marlowe International, 06/04/2026: we will open nine hotels.")
        chip = {"n": "NVIDIA Corp", "tim_url": "https://wire.example/d", "tim_q": "will open nine sites", "pub_date": "2026-06-04", "date_q": "June 4, 2026", "employees": 1001000, "size_q": "1.001 million people"}
        inn = {"n": "Marlowe Vacations", "tim_url": "https://wire.example/e", "tim_q": "we will open nine hotels", "pub_date": "2026-06-04", "date_q": "06/04/2026", "locations": 9}
        cases += [("other capitals, and millions", chip, None), ("a date in figures", inn, None), ("quote pieces out of order", {**chip, "tim_q": "will open nine sites ... names a chief"}, "word for word"),
                  ("a size typed as text", {**chip, "employees": "1,001,000"}, "whole number"), ("one common word left of the name", {**bank, "n": "First Group"}, "never names it")]
        warned = [("several dates on the page", {**chip, "date_q": ""}, "several dates"), ("only the first word matches", inn, "same company"),
                  ("a customer's short name", {**good, "n": "Marrowstone Resorts"}, "may be named on"), ("a customer in other letters", {**good, "n": "MARROWSTONE hotels"}, "may be named on")]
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
    data = json.loads(a.accounts.read_text(encoding="utf-8"))
    stop, warn = check(data["accounts"], load(a.pages), root_domain(a.seller) if a.seller else None)
    for w in warn:
        print("warning: " + w)
    if stop:
        sys.exit(f"{len(stop)} to fix, or to move to \"excluded\" with a plain reason:\n- " + "\n- ".join(stop))
    print(f"{len(data['accounts'])} rows match their saved pages")


if __name__ == "__main__":
    sys.exit(main())
