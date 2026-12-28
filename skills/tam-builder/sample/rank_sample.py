"""Score, order and check a ranked account sample (the outreach preview in references/ranked-sample.md).

    python3 rank_sample.py --rules rules.json --accounts accounts_in.json --out accounts.json [--names private_names.txt]

Score = the sum of the scoring points in rules.json ("points"): the company's size, the best dated event, and two or three more
that the seller's own sales leader would ask about. Size and event have ladders; every other point has a closed list of values, and
a row earns one with a fact: {"value", "q", "url", "publisher", "date"} under "facts". A point with no fact earns 0 and the page
says it was not found. A row with no public size gets no score and no tier ("Size not found") and is listed last. Order inside a tier: whole-company rows with no rival named, then unit-level
rows, then switch plays (any row with a rival named), each group by score, then name. Every rule learned from reviews is a check here, so a bad row stops the build
instead of reaching the page. Rows that fail a hard check move to "excluded" with the reason; nothing is dropped
silently. Python 3.8+, standard library only.
"""
import argparse, json, re, sys
from urllib.parse import unquote

TIER_ORDER = {'High fit': 0, 'Medium fit': 1, 'Low fit': 2, 'Size not found': 3}
# Only these fields reach the page; working notes stay in the input file (rule: no builder notes in embedded data).
PUBLIC_FIELDS = ('rank', 'n', 'domain', 'vertical', 'tier', 'score', 'fit', 'tim', 'lane', 'rival', 'rival_url', 'unit',
                 'sig', 'sig_label', 'sig_short', 'employees', 'locations', 'size_show', 'band', 'size_url', 'size_src',
                 'size_src_label', 'size_asof', 'size_note', 'why', 'why_seller', 'basis', 'tim_q', 'tim_url', 'publisher',
                 'pub_date', 'date_show', 'checked', 'src_note', 'parts', 'facts')
# Working-note words that must never reach the page. Quotes (tim_q) are verbatim and not scanned.
BUILDER_WORDS = re.compile(r'\b(TODO|FIXME|TBD|ICP|reviewer|blocking|backfill|placeholder|unverified|scraped)\b', re.I)
TEXT_FIELDS = ('n', 'why', 'why_seller', 'basis', 'size_note', 'src_note', 'size_show', 'size_src', 'size_src_label',
               'size_asof', 'sig_label', 'publisher', 'date_show', 'vertical', 'unit', 'rival')


def ladder(value, steps):
    for floor, pts in steps:
        if value >= floor:
            return pts
    return steps[-1][1]


def label(value, steps):
    for floor, name in steps:
        if value >= floor:
            return name
    return steps[-1][1]


def canonical_domain(d):
    d = (d or '').strip().lower()
    d = re.sub(r'^https?://', '', d).split('/')[0]
    return d[4:] if d.startswith('www.') else d


def is_switch(a):
    return a.get('lane') == 'switch' or bool(a.get('rival') or a.get('rival_url'))


def url_slug(u):
    """URL as lower-case words joined by '-', so 'Jane_Doe', 'jane%20doe' and 'jane+doe' all read 'jane-doe'."""
    return '-' + re.sub(r'[^a-z0-9]+', '-', unquote(u or '').lower()).strip('-') + '-'


def extra(rules):
    """The scoring points besides size and event."""
    return [p for p in rules['points'] if p['key'] not in ('size', 'event')]


def check_points(rules):
    """The scoring points must be complete and add up before any row is scored."""
    pts, bad = rules.get('points') or [], [] if rules.get('picked_for') else ['say who they were picked for in picked_for: a job title, never a name']
    keys = [p.get('key') for p in pts]
    if not 3 <= len(pts) <= 6 or len(set(keys)) != len(keys) or not {'size', 'event'} <= set(keys):
        raise SystemExit('rules.json needs "points": three to six of them, each with its own key, with "size" and "event" among them (see example/rules.json)')
    for p in pts:
        lack = [k for k in ('label', 'max', 'asks') if not p.get(k)] + (['values'] if p in extra(rules) and not p.get('values') else [])
        if lack:
            bad.append(f'{p["key"]} has no {", ".join(lack)}')
            continue
        if p in extra(rules) and not (isinstance(p['values'], dict) and all(isinstance(v, dict) and v.get('label') and isinstance(v.get('points'), int) for v in p['values'].values())):
            bad.append(f'{p["key"]}: every value needs a label and whole-number points')
            continue
        ladders = {'size': [('employee_points', [n for _, n in rules['employee_points']])] + ([('location_points', [n for _, n in rules['location_points']])] if rules.get('location_points') else []),
                   'event': [('event_points', [e['points'] for e in rules['event_points'].values()])]}.get(p['key']) or [('values', [v['points'] for v in p['values'].values()])]
        bad += [f'{p["key"]}: the best of its {name} is worth {max(got)}, and its max is {p["max"]}' for name, got in ladders if max(got) != p['max'] or min(got) < 0]
    if not bad and sum(p['max'] for p in pts) != 100:
        bad.append(f'the max values add up to {sum(p["max"] for p in pts)}, not 100')
    if bad:
        raise SystemExit('rules.json points:\n- ' + '\n- '.join(bad))


def bad_facts(a):
    facts = a.get('facts') or {}
    if not isinstance(facts, dict):
        return '"facts" must hold one entry per scoring point'
    odd = [k for k, f in facts.items() if not isinstance(f, dict) or not all(isinstance(v, str) for v in f.values())]
    return f'{", ".join(odd)}: a fact is {{"value", "q", "url", "publisher", "date"}}, all text; leave out a point you found nothing for' if odd else None


def fact_problems(a, rules):
    """A fact earns points only with a known value, a quote and a link, and one quote earns them once."""
    if bad_facts(a):
        return [bad_facts(a)]
    out, known = [], {p['key']: p for p in extra(rules)}
    used = {quote_key(a.get('tim_q')): 'event'}
    for key, f in (a.get('facts') or {}).items():
        if key not in known:
            out.append(f'fact for {key!r}, which is not a scoring point')
            continue
        if f.get('value') not in known[key]['values']:
            out.append(f'{key}: {f.get("value")!r} is not one of its values ({", ".join(known[key]["values"])})')
        if not f.get('q') or not f.get('url') or not f.get('date'):
            out.append(f'{key}: a fact needs its quote (q), its link (url) and its date (or "not stated")')
        twin = used.setdefault(quote_key(f.get('q')), key)
        if f.get('q') and twin != key:
            out.append(f'{key}: the same quote already earns points for {twin}')
    return out


def quote_key(q):
    return re.sub(r'\W+', ' ', str(q or '')).strip().lower()


def problems(a, rules, names):
    """Hard checks: any hit excludes the row (with the reason)."""
    out = []
    if not isinstance(a.get('n'), str) or not a['n'].strip() or not isinstance(a.get('sig'), str):
        return ['missing company name or event type']
    if a['sig'] not in rules['event_points']:
        out.append(f'unknown event type {a["sig"]!r} (add it to event_points)')
    for k in ('employees', 'locations'):
        v = a.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v <= 0):
            out.append(f'{k} must be a whole number above 0 or left out, not {v!r}')
    if not a.get('tim_url') or not a.get('tim_q'):
        out.append('no openable event source (a row with no link and quote is excluded, not kept)')
    if a.get('employees') or a.get('locations'):
        if not a.get('size_url'):
            out.append('size has no public link (platform sizes with no link are not shown)')
        if not a.get('size_asof'):
            out.append('size has no as-of date (write the date, or "not stated")')
    if a.get('unit') and (a.get('employees') or a.get('locations')) and a.get('size_scope') != 'unit':
        out.append('event belongs to a unit or brand but the size is the parent\'s (use the unit\'s size or leave it unknown)')
    m = re.search(r'\b(19|20)\d\d\b', str(a.get('pub_date') or ''))
    old = a.get('sig') in rules.get('old_event_sigs', [])
    if not m:
        out.append('event has no date with a year (pub_date)')
    elif old and int(m.group(0)) >= rules['event_year']:
        out.append(f'event dated {m.group(0)} but typed as an older event ({a["sig"]})')
    elif not old and int(m.group(0)) != rules['event_year']:
        out.append(f'event dated {m.group(0)}, scored as a {rules["event_year"]} event')
    out += fact_problems(a, rules)
    if a.get('off_offer'):
        out.append('event has nothing to do with the seller\'s offer')
    for u in (a.get('tim_url'), a.get('size_url'), a.get('rival_url'), *(f.get('url') for f in ({} if bad_facts(a) else a.get('facts') or {}).values())):
        slug = url_slug(u)
        if any(('-' + n + '-') in slug or ('-' + n.replace('-', '') + '-') in slug for n in names):
            out.append('a person\'s name is in a URL')
            break
    for k in TEXT_FIELDS:
        hit = BUILDER_WORDS.search(str(a.get(k) or ''))
        if hit:
            out.append(f'working-note wording in {k}: {hit.group(0)}')
    return out


def score_row(a, rules):
    ev = rules['event_points']
    if is_switch(a):
        a['lane'] = 'switch'
    a['tim'] = ev[a['sig']]['points']
    a.setdefault('sig_label', ev[a['sig']]['label'])
    a.setdefault('sig_short', ev[a['sig']].get('short', a['sig']))
    if a.get('employees'):
        a['fit'] = ladder(a['employees'], rules['employee_points'])
        a['band'] = label(a['employees'], rules['employee_bands'])
        a.setdefault('size_show', f'{a["employees"]:,} employees')
    elif a.get('locations') and rules.get('location_points'):
        a['fit'] = ladder(a['locations'], rules['location_points'])
        a['band'] = label(a['locations'], rules['location_bands'])
        a.setdefault('size_show', f'{a["locations"]:,} locations')
    else:
        a['fit'], a['band'] = None, 'Size not found'
    facts = a.get('facts') or {}
    a['parts'] = {p['key']: a['fit'] if p['key'] == 'size' else a['tim'] if p['key'] == 'event' else p['values'][facts[p['key']]['value']]['points'] if p['key'] in facts else None for p in rules['points']}
    if a['fit'] is None:
        a['score'], a['tier'] = None, 'Size not found'
        return a
    a['score'] = sum(v or 0 for v in a['parts'].values())
    cut = rules['tiers']
    a['tier'] = 'High fit' if a['score'] >= cut['high'] else 'Medium fit' if a['score'] >= cut['medium'] else 'Low fit'
    return a


def flat(kept, rules):
    """Warnings for a list that does not separate its accounts. A judgement call, so it never stops the run."""
    rated = [a for a in kept if a['score'] is not None]
    if len(rated) < 10:
        return []
    best = max(a['score'] for a in rated)
    ties, high = sum(1 for a in rated if a['score'] == best), sum(1 for a in rated if a['tier'] == 'High fit')
    common = max(set(a['sig'] for a in kept), key=lambda s: sum(1 for a in kept if a['sig'] == s))
    n = sum(1 for a in kept if a['sig'] == common)
    out = []
    if ties > max(3, len(rated) // 20):
        out.append(f'{ties} accounts tie at the top score of {best}; split a ladder or add a scoring point')
    if high > len(rated) * .6:
        out.append(f'{high} of {len(rated)} scored accounts are High fit; raise the cut-off or the ladders')
    if n > len(kept) * .5:
        out.append(f'{n} of {len(kept)} accounts share one event type ({rules["event_points"][common]["short"]}); split it or look for other events')
    for p in rules['points']:
        got = [a['parts'][p['key']] for a in rated]
        found = [v for v in got if v is not None]
        if len(found) * 2 < len(rated):
            out.append(f'{p["label"]} was found for {len(found)} of {len(rated)} accounts; read more pages, or score something you can see')
        elif max(found.count(v) for v in set(found)) > len(rated) * .8:
            out.append(f'{p["label"]} gives most accounts the same points, so it ranks almost nobody')
    return out


def order_key(a):
    return (TIER_ORDER[a['tier']], 1 if is_switch(a) else 0, 1 if a.get('unit') else 0,
            -(a['score'] if a['score'] is not None else -1), a['n'].lower())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--rules', required=True)
    ap.add_argument('--accounts', required=True, help='JSON: {"accounts": [...], "excluded": [...]}')
    ap.add_argument('--out', required=True)
    ap.add_argument('--names', help='private, local-only file of people names (one per line) that must not appear in URLs')
    ap.add_argument('--top-clean', type=int, default=5, help='the first N rows must be whole-company rows with no rival named')
    args = ap.parse_args()
    rules = json.load(open(args.rules, encoding="utf-8-sig"))
    data = json.load(open(args.accounts, encoding="utf-8-sig"))
    check_points(rules)
    names = [url_slug(l).strip('-') for l in open(args.names, encoding="utf-8-sig") if l.strip()] if args.names else []

    kept, excluded, seen = [], list(data.get('excluded', [])), {}
    for a in data['accounts']:
        a['domain'] = canonical_domain(a.get('domain'))
        key = a['domain'] or str(a.get('n', '')).lower()
        if key in seen:
            excluded.append({'n': a['n'], 'domain': a['domain'], 'cat': 'duplicate', 'reason': f'same domain as {seen[key]}'})
            continue
        bad = problems(a, rules, names)
        if bad:
            excluded.append({'n': a.get('n', '(no name)'), 'domain': a['domain'], 'cat': 'failed check', 'reason': '; '.join(bad)})
            continue
        seen[key] = a['n']
        kept.append(score_row(a, rules))

    kept.sort(key=order_key)
    for i, a in enumerate(kept, 1):
        a['rank'] = i
    top = kept[:args.top_clean]
    bad_top = [a for a in top if is_switch(a) or a.get('unit') or a['score'] is None]
    if bad_top:
        raise SystemExit(f'top {args.top_clean} must be scored, whole-company rows with no rival named: '
                         + ', '.join(f'#{a["rank"]} {a["n"]}' for a in bad_top))

    public = [{k: a[k] for k in PUBLIC_FIELDS if k in a} for a in kept]
    counts = {t: sum(1 for a in kept if a['tier'] == t) for t in TIER_ORDER}
    json.dump({'accounts': public, 'excluded': excluded, 'counts': counts, 'tiers': rules['tiers']}, open(args.out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'{len(public)} ranked', counts, f'{len(excluded)} excluded')
    for w in flat(kept, rules):
        print('  warning: ' + w)
    off = [x['n'] for x in excluded if "nothing to do with the seller's offer" in x.get('reason', '')]
    if len(off) * 5 > len(kept) + len(off):
        print(f'  warning: {len(off)} rows are out as off-topic. Read them again: new sites, a merger or a new technology chief can be a reason to call ({", ".join(off)})')
    for x in excluded:
        if x.get('cat') in ('failed check', 'duplicate'):
            print(f'  excluded {x["n"]}: {x["reason"]}')


if __name__ == '__main__':
    sys.exit(main())
