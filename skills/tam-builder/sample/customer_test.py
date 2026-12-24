#!/usr/bin/env python3
"""customer_test.py: does the score put companies like the seller's customers on top? Standard library only.

    python3 customer_test.py --customers customers.json --accounts accounts_in.json --rules rules.json --pages pages --seller acme.example --out customer_test.json
    python3 customer_test.py ... --rows      # only hold the rows to their pages; shows no score, so the points can still change
    python3 customer_test.py --check         # runs its own small test on invented rows

customers.json: {"customers": [...], "others_from": "every 40th name on <list>, same industries", "others": [...]}
  customers   companies the seller names as buyers on its own site: logo wall, case studies. A partner or integration page is not one.
  others      companies the seller doesn't name, taken at a fixed step from a public list of the same industries. Hand-picked small
              firms make the test too easy.
  disjoint    neither "customers" nor "others" may overlap with accounts_in.json (no shared company name or domain).
A row is written like an account without its event: n, domain, vertical, employees or locations, size_url, size_q, size_asof, facts.
Look for the facts equally hard in both groups, and never on the seller's own site: they are there because the company bought.

A customer has already bought, so the score leaves out the event and every point in rules.json with "changes_once_bought": true (the
tool the seller replaces: its customers now run the seller's own). The rest is stretched to 100. The result is how often a
customer outscores one of the others, ties counting half: 50% is chance. Run it once, when the points are final, and never change points
or companies to raise it. When either changed after a test, the earlier result stays in the file and the page has to say so. The page
also has to say how many companies could not be scored. With under five in a group there is no result, and the page says that.
seller_note on one of the others says why a mention on the seller's site is about something else.
What it can't tell: whether the points it leaves out are right. And logo walls favor big names, which flatters the size points.
"""
import argparse, hashlib, json, re, sys, tempfile
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_rows import fact_problem, first_word, load, named, names, says, size_problem  # noqa: E402
from rank_sample import bad_facts, canonical_domain, check_points, extra, fact_problems, ladder, problems  # noqa: E402

GROUPS = ("customers", "others")
NOT_BUYERS = re.compile(r"[\w-]*(partner|integration|reseller|marketplace|alliance|investor)")
lasting = lambda rules: [p for p in extra(rules) if not p.get("changes_once_bought")]      # the points a purchase doesn't change
FEW = 5                                                       # with fewer scored rows in a group the share says nothing


def shape(data):
    """What is wrong with the file itself, before any row is read."""
    if not isinstance(data, dict) or not all(isinstance(data.get(g), list) for g in GROUPS):
        return ['customers.json must read {"customers": [...], "others_from": "...", "others": [...]}']
    bad = [] if isinstance(data.get("others_from"), str) and len(data["others_from"].split()) > 3 else ["say in others_from which public list the others come from, and at what step"]
    for x in data["customers"] + data["others"]:
        if not isinstance(x, dict) or not all(isinstance(x.get(k), str) and x[k].strip() for k in ("n", "domain")):
            bad.append(f"a row needs its name (n) and its domain: {str(x)[:80]}")
        elif any(x.get(k) is not None and (isinstance(x[k], bool) or not isinstance(x[k], int) or x[k] <= 0) for k in ("employees", "locations")):
            bad.append(f"{x['n']}: employees and locations are whole numbers above 0, or left out")
        elif any(not isinstance(x.get(k) or "", str) for k in ("size_url", "size_q", "size_asof", "size_show")):
            bad.append(f"{x['n']}: size_url, size_q and size_asof are text")
    return bad


def same(x):
    """What makes two rows one company: its domain and its name without Inc., The, spaces or marks."""
    return ({canonical_domain(x.get("domain"))} | {re.sub(r"[^a-z0-9]", "", (names(re.sub(r"\(.*?\)", "", x["n"])) or [x["n"]])[-1].lower())}) - {""}


def lists_partners(key, seller):
    """True for seller.example/partners/... and partners.seller.example, not for a case study about Elmstead Health Partners."""
    host, *path = key.split("/")
    return any(NOT_BUYERS.match(s) for s in path[:1] + ([host[:-len(seller)]] if host != seller else []))


def short_names(company):
    """What a seller may call it in passing: CVX for CVX Health, Amber Eagle for Amber Eagle Outfitters."""
    words = (names(company) or [company])[-1].split()
    return [w for w in words[:1] if len(w) > 1 and w.isupper()] + ([" ".join(words[:2])] if len(words) > 2 and words[1].lower() not in ("and", "of", "the", "for") else [])


def row_problems(x, group, rules, pages, seller):
    from_seller = lambda dom: dom == seller or dom.endswith("." + seller)
    own = {k: p for k, p in pages.items() if from_seller(p["domain"])}
    out = []
    if group == "customers":
        on = [k for k, p in own.items() if named(p["cased"], names(x["n"]))]
        if not on:
            out.append("no saved page of the seller names it. Save the page that does. If the name is only a logo picture, save the names you can see (references/ranked-sample.md, The customer test)")
        elif all(lists_partners(k, seller) for k in on):
            out.append(f"the seller only names it on {on[0]}, which lists partners, not buyers")
    else:
        near = next((p["file"] for p in own.values() if any(says(p["cased"].lower(), o.lower()) for o in names(x["n"]) + [first_word(x["n"])] if o) or named(p["cased"], short_names(x["n"]))), None)
        if near and not x.get("seller_note"):
            out.append(f"{near} seems to name it, so it can't be one of the others. Take the next name on the list, or say in seller_note what the words mean instead")
    facts = {} if bad_facts(x) else x.get("facts") or {}
    out += fact_problems(x, rules) + [f"leave out {p['key']}: rules.json says it changes once a company buys" for p in extra(rules) if p["key"] in facts and p not in lasting(rules)]
    if x.get("employees") or x.get("locations"):
        out += [f"the size has no {k}" for k in ("size_url", "size_asof") if not x.get(k)] + [m for m in [size_problem(x, pages)] if m]
    out += [f"{k}: {m}" for k, f in facts.items() for m in [fact_problem(x, f, pages)] if m]
    out += [f"its {k} comes from the seller's own site, which only writes about buyers; find another source or leave it out"
            for k, u in [("size", x.get("size_url"))] + [(k, f.get("url")) for k, f in facts.items()] if u and from_seller(canonical_domain(u))]
    return out


def held(data, listed, rules, pages, seller):
    """Every problem with the rows. listed: the account list and its excluded rows."""
    bad = shape(data)
    if bad:
        return bad
    if not any(p["domain"] == seller or p["domain"].endswith("." + seller) for p in pages.values()):
        return [f"no saved page of the seller's site ({seller}); read it with fetch_pages.py --preset client"]
    keys = lambda rows: set().union(set(), *(same(x) for x in rows if isinstance(x.get("n"), str) and x["n"].strip()))
    ranked, gone, seen = keys(listed["accounts"]), listed.get("excluded", []), set()
    left_out, no_buyer = keys(gone), keys([x for x in gone if x.get("cat") in ("seller", "partner", "rival")])
    for g in GROUPS:
        for x in data[g]:
            if same(x) & ranked:
                bad.append(f"{x['n']} is also on the account list; take it off one of them")
            if g == "others" and same(x) & left_out:
                bad.append(f"{x['n']} was excluded from the account list, so it can't be one of the others")
            if g == "customers" and same(x) & no_buyer:
                bad.append(f"{x['n']} was excluded from the account list as the seller, a partner or a rival, so it can't be one of the customers")
            if same(x) & seen:
                bad.append(f"{x['n']} is in this file twice")
            seen |= same(x)
            bad += [f"{x['n']}: {m}" for m in row_problems(x, g, rules, pages, seller)]
    return bad


def parts(x, rules):
    """Points per tested part, or None when the row has no size."""
    size = next((ladder(x[k], rules[s]) for k, s in (("employees", "employee_points"), ("locations", "location_points")) if x.get(k) and rules.get(s)), None)
    facts = x.get("facts") or {}
    return None if size is None else {"size": size, **{p["key"]: p["values"][facts[p["key"]]["value"]]["points"] if p["key"] in facts else None for p in lasting(rules)}}


def share(ours, theirs):
    return whole(100 * sum((a > b) + (a == b) / 2 for a in ours for b in theirs) / len(ours) / len(theirs))


def whole(x):
    """62.5 is 63, as people round it."""
    return int(x + .5)


def mark(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:12]


def score(data, listed, rules, before=None):
    """The result for the page, and the lines to print. Its share is None when a group is too small to say anything."""
    skipped = [p for p in rules["points"] if p["key"] != "size" and p not in lasting(rules)]
    top = 100 - sum(p["max"] for p in skipped)
    total = lambda got: sum(v or 0 for v in got.values()) * 100 / top
    rows = [{"n": x["n"], "customer": g == "customers", "parts": got, "score": whole(total(got)), "raw": total(got), "size": x.get("employees") or 0}
            for g in GROUPS for x in data[g] for got in [parts(x, rules)] if got]
    ours, theirs = ([r for r in rows if r["customer"] == want] for want in (True, False))
    key = lambda x: same(x) if isinstance(x.get("n"), str) and x["n"].strip() else set()
    in_file = set().union(set(), *map(same, data["customers"]))
    left_off = [x["n"] for x in listed.get("excluded", []) if x.get("cat") == "customer" and not key(x) & in_file]
    unsized, unsized_others = len(data["customers"]) - len(ours), len(data["others"]) - len(theirs)
    points = [rules["employee_points"], rules.get("location_points"), [[p["key"], {k: v["points"] for k, v in p["values"].items()}] for p in lasting(rules)]]
    companies = sorted([g, x["n"], x.get("employees"), x.get("locations"), sorted((k, f["value"]) for k, f in (x.get("facts") or {}).items())] for g in GROUPS for x in data[g])
    r = {"points": mark(points), "companies": mark([str(c) for c in companies]), "share": None, "customers": len(ours), "others": len(theirs), "unscored": unsized + len(left_off), "unscored_others": unsized_others,
         "others_from": data["others_from"], "left_out": " and ".join(p["label"] for p in skipped), "earlier": []}
    if before:
        changed = any(before.get(k) != r[k] for k in ("points", "companies"))
        r["earlier"] = before.get("earlier", []) + ([before["share"]] if changed and before.get("share") is not None else [])
    count = f"{len(ours)} customers and {len(theirs)} others scored. No public size: {unsized} customers, {unsized_others} others"
    say = [f"warning: {len(left_off)} customers are on the excluded list but not in this file: {', '.join(left_off)}. Add them, or the page has to count them as not scored"] if left_off else []
    if min(len(ours), len(theirs)) < FEW:
        return r, say + [f"warning: {count}. With under {FEW} in a group there is no result: find more sizes, or say so on the page with {{test:none}}"]
    mid = lambda rs: whole(median(r["raw"] for r in rs))
    mine = [{"raw": total(got)} for x in listed["accounts"] if not problems(x, rules, []) for got in [parts(x, rules)] if got]
    r.update({"share": share(*([r["raw"] for r in g] for g in (ours, theirs))), "size_share": share(*([r["parts"]["size"] for r in g] for g in (ours, theirs))),
              "middle_customer": mid(ours), "middle_other": mid(theirs), "middle_account": mid(mine) if mine else None})
    say += [f"A customer outscores one of the others {r['share']}% of the time; 50% is chance. On size alone: {r['size_share']}%.",
            f"Middle score: customers {r['middle_customer']}, others {r['middle_other']}, the account list {r['middle_account']}. {count}. Not tested: {r['left_out']}."]
    if r["earlier"]:
        say.append(f"warning: the points or the companies changed after an earlier test ({', '.join(f'{s}%' for s in r['earlier'])}), so this one is no longer blind. The page has to say so")
    for p in lasting(rules):
        got = [sum(x["parts"][p["key"]] is not None for x in g) / len(g) for g in (ours, theirs)]
        if abs(got[0] - got[1]) > .25:
            say.append(f"warning: {p['label']} was found for {got[0]:.0%} of the customers and {got[1]:.0%} of the others. Look equally hard at both, or the score rewards the search")
    if r["share"] < 70:
        say.append("warning: the points hardly tell customers from the others. Say so on the page; don't change points until this passes")
    if r["unscored"] * 3 > len(data["customers"]):
        say.append("warning: customers with no public size are mostly small or private, so leaving them out flatters the size points")
    sizes = [median([s["size"] for s in g if s["size"]] or [0]) for g in (ours, theirs)]
    if 0 < sizes[1] * 10 < sizes[0]:
        say.append(f"warning: the middle other has {sizes[1]:,.0f} employees and the middle customer {sizes[0]:,.0f}, which makes the test easy. Take the others from a list of companies the seller could sell to")
    if mine and abs(r["middle_account"] - r["middle_customer"]) > 20:
        say.append("warning: the account list scores far from the customers, so it may aim at another kind of company than the ones that buy")
    r["rows"] = [{k: x[k] for k in ("n", "customer", "parts", "score")} for x in sorted(rows, key=lambda x: (-x["raw"], x["n"]))]
    return r, say


def self_test():
    with tempfile.TemporaryDirectory() as d:
        def save(dom, slug, url, body):
            p = Path(d) / dom / f"{slug}.txt"
            p.parent.mkdir(exist_ok=True)
            p.write_text(f"URL: {url}\nREAD: 2026-12-01\nSOURCE: script\n\n{body}\n", encoding="utf-8")
        rules = {"event_year": 2026, "event_points": {"move": {"points": 30}}, "employee_points": [[1000, 40], [100, 20], [0, 0]], "points": [{"key": "size", "label": "Size", "max": 40}, {"key": "event", "label": "Event", "max": 30}, {"key": "tools", "label": "Tools", "max": 30, "values": {"old": {"points": 30}, "new": {"points": 5}}}]}
        def row(n, staff, value=None):
            dom = n.split()[0].lower() + ".example"
            save(dom, "about", f"https://{dom}/about", f"{n} employs {staff:,} people. {n} runs on {value or 'some'} tools every day.")
            return {"n": n, "domain": dom, "employees": staff, "size_url": f"https://{dom}/about", "size_q": f"employs {staff:,} people", "size_asof": "not stated",
                    **({"facts": {"tools": {"value": value, "q": f"runs on {value} tools every day", "url": f"https://{dom}/about", "date": "not stated"}}} if value else {})}
        ours = [row(f"Zorvex{i} Clinics", 2000 + i, "old" if i % 2 else None) for i in range(6)]
        theirs = [row(f"Quell{i} Foods", 1500 if i < 2 else 300, "old" if i == 5 else None) for i in range(6)]
        good = {"customers": ours, "others_from": "every 40th name on an invented list", "others": theirs}
        event = {"sig": "move", "tim_q": "is moving this year", "tim_url": "https://wire.example/a", "pub_date": "2026-05"}
        listed = {"accounts": [{**row(f"Marl{i} Stores", 5000, "old"), **event} for i in range(3)], "excluded": [{"n": "Peverell Voice", "domain": "peverell.example", "cat": "rival"}]}
        save("seller.example", "customers", "https://seller.example/customers", "Trusted by " + ", ".join(x["n"] for x in ours) + ". Peverell Voice resells us. A progressive rollout. CVX\u2019s bill fell, and Amber Eagle's too.")
        save("seller.example", "partners", "https://seller.example/partners", "We work with Ostrel Cloud.")
        save("blog.seller.example", "story", "https://blog.seller.example/story", "Zorvex0 Clinics runs on old tools and employs 9,000 people.")
        pages, bad = load(d), 0
        def told(what, ok, got):
            nonlocal bad
            bad += not ok
            print(("ok   " if ok else "FAIL ") + what + ("" if ok else f": {got}"))
        def swap(group, i, **k):
            return {**good, group: [{**x, **k} if j == i else x for j, x in enumerate(good[group])]}
        story = {"tools": {"value": "old", "q": "runs on old tools and", "url": "https://blog.seller.example/story", "date": "not stated"}}
        for what, data, want in [
                ("clean rows", good, None), ("a customer no page names", swap("customers", 0, n="Nobody Clinics"), "no saved page of the seller names it"),
                ("a partner as a customer", {**good, "customers": ours + [row("Ostrel Cloud", 500)]}, "lists partners"), ("one of the others is a customer", swap("others", 0, n="Zorvex3 Foods"), "seems to name it"),
                ("a customer on the account list", swap("customers", 0, domain="www.marl0.example"), "also on the account list"), ("the same name on the account list", swap("others", 0, n="The Marl0 Stores, Inc."), "also on the account list"),
                ("an excluded rival as one of the others", swap("others", 0, n="Peverell Voice"), "was excluded"), ("a rival as a customer", {**good, "customers": ours + [row("Peverell Voice", 500)]}, "as the seller, a partner or a rival"),
                ("a common word on the seller's site", swap("others", 0, n="Progressive Foods"), "seems to name it"), ("a short name in capitals", swap("others", 0, n="CVX Health"), "seems to name it"), ("two words of three", swap("others", 0, n="Amber Eagle Outfitters"), "seems to name it"),
                ("a common word, explained", {**good, "others": [{**row("Progressive Foods", 1500), "seller_note": "the word, not the company"}] + theirs[1:]}, None),
                ("a name in brackets", swap("others", 0, n="(Foo)"), "never names it"), ("one company twice", {**good, "others": theirs + [theirs[0]]}, "twice"),
                ("a fact from the seller's blog", swap("customers", 0, facts=story), "seller's own site"), ("a size from the seller's blog", swap("customers", 0, employees=9000, size_q="employs 9,000 people", size_url="https://blog.seller.example/story"), "its size comes from"),
                ("a seller's size next to another quote", swap("customers", 0, employees=9000, size_q="employs 9,000 people ... employs 2,000 people"), "size_q is not on the page it links to"),
                ("a size with no quote", swap("customers", 1, size_q=None), "no size_q"), ("a size with no link", swap("customers", 1, size_url=None), "no size_url"), ("a quote not on its page", swap("customers", 1, facts={"tools": {**ours[1]["facts"]["tools"], "q": "runs on ancient tools"}}), "not word for word"),
                ("a value not on the list", swap("customers", 1, facts={"tools": {**ours[1]["facts"]["tools"], "value": "odd"}}), "not one of its values"), ("empty facts", swap("customers", 1, facts={"tools": None}), "leave out a point"), ("facts as a list", swap("customers", 1, facts=["old"]), "one entry per scoring point"),
                ("no word on where the others come from", {**good, "others_from": ""}, "others_from"), ("a size typed as text", swap("others", 1, employees="300"), "whole numbers"), ("a row with no name", {**good, "others": [{}]}, "needs its name"), ("a list for a file", [], "must read")]:
            got = held(data, listed, rules, load(d), "seller.example")
            told(what, any(want in s for s in got) if want else not got, got)
        told("no page of the seller", "no saved page of the seller's site" in held(good, listed, rules, pages, "other.example")[0], "")
        r, say = score(good, listed, rules)
        # customers score 57, 100, 57, 100, 57, 100 and the others 57, 57, 29, 29, 29, 71
        told("the share, counted by hand", (r["share"], r["size_share"], r["middle_customer"], r["middle_other"]) == (83, 83, 79, 43), r)
        told("best row first, no event", r["rows"][0]["score"] == 100 and "event" not in r["rows"][0]["parts"], r["rows"][0])
        told("the same test twice", score(good, listed, rules, r)[0]["earlier"] == [], "")
        new = json.loads(json.dumps(rules)); new["points"][2]["values"]["new"]["points"] = 9
        again = score(good, listed, new, r)
        told("points changed after the test", again[0]["earlier"] == [83] and any("no longer blind" in s for s in again[1]), again)
        gone = {**rules, "points": rules["points"][:2] + [{**rules["points"][2], "changes_once_bought": True}]}
        told("a point that a purchase changes is refused", any("changes once a company buys" in s for s in held(good, listed, gone, load(d), "seller.example")), "")
        r = score({**good, **{g: [{**x, "facts": {}} for x in good[g]] for g in GROUPS}}, listed, gone)[0]
        told("and left out of the score", (r["left_out"], r["rows"][0]["parts"], r["rows"][0]["score"]) == ("Event and Tools", {"size": 40}, 100), r)
        fewer = score({**good, "others": theirs[2:]}, listed, rules, r)
        told("too few to say anything, and the earlier result kept", (fewer[0]["share"], fewer[0]["earlier"]) == (None, [83]), fewer)
        told("companies changed after the test", score({**good, "customers": ours[1:]}, listed, rules, r)[0]["earlier"] == [83], "")
        told("a customer left off", score(good, {**listed, "excluded": [{"n": "Ostrel Cloud", "cat": "customer"}]}, rules)[0]["unscored"] == 1, "")
        told("others without a size are counted", score({**good, "others": theirs[:5] + [{"n": "Bare Foods", "domain": "bare.example"}]}, listed, rules)[0]["unscored_others"] == 1, "")
        told("a search that favors customers", any("rewards the search" in s for s in say), say)
        told("an account that fails its checks is skipped", score(good, {"accounts": [{**listed["accounts"][0], "facts": {"tools": {"value": "odd"}}}]}, rules)[0]["middle_account"] is None, "")
        told("partner pages", [lists_partners(k, "partnerlark.example") for k in ("partnerlark.example/customers/elmstead-partners", "partnerlark.example", "partnerlark.example/our-partners/x", "partners.partnerlark.example")] == [False, False, True, True], "")
        told("customers with no size", any("flatters" in s for s in score({**good, "customers": ours[:5] + [{"n": str(i), "domain": str(i)} for i in range(4)]}, listed, rules)[1]), "")
        told("others far too small", any("makes the test easy" in s for s in score({**good, "others": [{**x, "employees": 20} for x in theirs]}, listed, rules)[1]), "")
        told("points that tell nothing", any("hardly tell" in s for s in score({**good, "others": ours}, listed, rules)[1]), "")
        told("a list that aims elsewhere", any("another kind of company" in s for s in score(good, {"accounts": [{**row("Tiny Stores", 5), **event}]}, rules)[1]), "")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("customers", "accounts", "rules", "pages", "out"):
        ap.add_argument("--" + x, type=Path)
    ap.add_argument("--seller", help="the seller's own domain, saved in the same pages folder")
    ap.add_argument("--rows", action="store_true", help="hold the rows to their pages and stop there")
    ap.add_argument("--check", action="store_true", help="run the built-in test")
    a = ap.parse_args()
    if a.check:
        return self_test()
    lack = [x for x in ("customers", "accounts", "rules", "pages", "seller") + (() if a.rows else ("out",)) if not getattr(a, x)]
    if lack:
        ap.error(f"needs --{', --'.join(lack)}")
    data, listed, rules = (json.loads(p.read_text(encoding="utf-8-sig")) for p in (a.customers, a.accounts, a.rules))
    check_points(rules)
    bad = held(data, listed, rules, load(a.pages), canonical_domain(a.seller))
    if bad:
        sys.exit(f"{len(bad)} to fix in {a.customers}:\n- " + "\n- ".join(bad))
    if a.rows:
        print(f"{len(data['customers'])} customers and {len(data['others'])} others match their saved pages. They are scored once the points are final.")
        return 0
    write(a.out, *score(data, listed, rules, json.loads(a.out.read_text(encoding="utf-8-sig")) if a.out.exists() else None))


def write(out, result, say):
    for line in say:
        print(line)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    sys.exit(main())
