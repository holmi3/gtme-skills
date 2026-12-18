"""Worked example of a ranked sample page for Callbright, an invented cloud phone and contact-center seller.
Every company, domain, quote and number here is made up (.example domains).

    python3 make_example.py        # rank, build the page; then: node ../tests.js ranked_sample.html accounts.json
"""
import collections, html, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
sys.path.insert(0, KIT)
from build_page import build  # noqa: E402

e = html.escape
subprocess.run([sys.executable, os.path.join(KIT, 'rank_sample.py'), '--rules', os.path.join(HERE, 'rules.json'),
                '--accounts', os.path.join(HERE, 'accounts_in.json'), '--out', os.path.join(HERE, 'accounts.json')], check=True)
d = json.load(open(os.path.join(HERE, 'accounts.json')))
A, N = d['accounts'], len(d['accounts'])
cnt = collections.Counter(a['tier'] for a in A)
rules = json.load(open(os.path.join(HERE, 'rules.json')))
sw = sum(1 for a in A if a.get('lane') == 'switch')

# Customer-fit check: the seller's named customers and a few non-fits, scored blind with the same size ladder.
cust = json.load(open(os.path.join(HERE, 'customers.json')))
size_pts = lambda n: next(p for f, p in rules['employee_points'] if n >= f)
med = lambda xs: sorted(xs)[len(xs) // 2] if len(xs) % 2 else (sorted(xs)[len(xs) // 2 - 1] + sorted(xs)[len(xs) // 2]) / 2
c_pts = [size_pts(c['employees']) for c in cust['customers']]
n_pts = [size_pts(c['employees']) for c in cust['nonfits']]
s_pts = [a['fit'] for a in A if a.get('employees')]
low_rungs = rules['employee_points'][-2][1]  # the two smallest size rungs count as a miss
misses = [c['n'] + f" ({c['employees']:,})" for c in cust['customers'] if size_pts(c['employees']) <= low_rungs]

THEME = """:root{--bg:#F7F5F0;--surface:#FFFFFF;--ink:#14213D;--muted:#5B6474;--line:#D9DCE3;--band:#14213D;--on-band:#F7F5F0;
--hot-bg:#1F6F5C;--hot-fg:#FFFFFF;--warm-bg:#F2C14E;--warm-fg:#14213D;--r:14px;
--body:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;--display:Georgia,'Times New Roman',serif}"""

ladder_rows = ''.join(f'<tr><td>{f:,}+</td><td>{p}</td></tr>' for f, p in rules['employee_points'][:-1]) + \
    f'<tr><td>Under {rules["employee_points"][-2][0]:,}</td><td>{rules["employee_points"][-1][1]}</td></tr><tr><td>Size not found</td><td>no score, no tier</td></tr>'
event_rows = ''.join(f'<tr><td>{e(v["label"])}</td><td>{v["points"]}</td></tr>' for v in rules['event_points'].values())

method = f"""
<h3>How this sample was built</h3>
<div class="two" style="margin-top:12px">
<div>
<div class="lab">Who Callbright seems to sell to (read from its own site)</div>
<p>Callbright doesn't publish a target list, so this profile is inferred from its own pages:</p>
<div class="q">“One phone and contact center platform for teams with many sites.”<small>callbright.example/platform</small></div>
<p><b>Inferred profile:</b> US companies with many sites or a large service team, at a moment when the phone or contact center setup is open: a replacement project, an AI customer service rollout, a merger or a new customer experience leader. Size is used because Callbright states no cut-off; this is an assumption.</p>
</div>
<div>
<div class="lab">Score = company size + 2026 event (50/50)</div>
<table><tr><th>Employees</th><th>Points</th></tr>{ladder_rows}</table>
<table><tr><th>Best dated event</th><th>Points</th></tr>{event_rows}</table>
<p class="mut">High fit {rules['tiers']['high']}+, Medium fit {rules['tiers']['medium']} to {rules['tiers']['high'] - 1}, Low fit under {rules['tiers']['medium']}. Companies sized by locations use the same points on a locations scale.</p>
</div></div>
<div class="lab" style="margin-top:22px">Order and switch plays</div>
<p>Within each fit tier, whole-company accounts with no rival named come first, then rows where the event belongs to one unit (scored with that unit's own size), then switch plays, each by score. {sw} accounts are marked <span class="sw" style="margin:0">Switch play</span>: a rival's own public page names them as a customer.</p>
<div class="lab" style="margin-top:22px">Customer-fit check</div>
<p>{len(c_pts)} companies Callbright names as customers were held out and scored blind with the same size rule, next to {len(n_pts)} small firms that should not fit: the customers' median is {med(c_pts):g} size points, the sample's (rows sized by employees) is {med(s_pts):g}, the non-fits' is {med(n_pts):g}. {('Misses: ' + ', '.join(misses) + (' is a customer' if len(misses) == 1 else ' are customers') + ' too, so smaller firms buy. ') if misses else ''}Only the size half could be tested.</p>
<div class="lab" style="margin-top:22px">Coverage</div>
<ul class="cov">
<li>{N} US companies: {cnt['High fit']} High fit, {cnt['Medium fit']} Medium fit, {cnt['Low fit']} Low fit, {cnt['Size not found']} Size not found.</li>
<li>Every size has a public link and an as-of date (or "date not stated"). Accounts with no public size carry no score.</li>
<li>Not in this sample: contacts, companies outside the US, and whether an account already uses Callbright (status unknown).</li>
<li>Left out on purpose: Callbright itself, its named customers and partners, and {sum(1 for x in d['excluded'] if x.get('cat') in ('failed check', 'duplicate'))} candidates that failed a source check.</li>
</ul>"""

end_html = """<h2>Your ranked account sample, as a page your team can use.</h2>
<ul><li>Filter by fit tier, size and 2026 event</li><li>Open an account for its source, dated</li><li>Accounts and source links as a CSV</li></ul>
<span class="ask">Want the full list?</span>
<div class="ft">Prepared by a GTM engineer · public pages + public company data · invented example</div>"""

TL = [
    {'t': 0, 'cap': 'Your ranked account sample'},
    {'t': 1300, 'move': '[data-testid=tile-t-high]', 'dur': 600},
    {'t': 2000, 'cap': 'Filter by fit tier, size and 2026 event'},
    {'t': 2100, 'do': 'click', 'sel': '[data-testid=tile-t-high]'},
    {'t': 2700, 'scroll': 'win', 'toSel': '.list', 'pad': 44, 'dur': 900},
    {'t': 4300, 'move': '[data-testid=row]', 'dur': 600},
    {'t': 4900, 'cap': 'Open an account: the why and its source'},
    {'t': 5000, 'do': 'click', 'sel': '[data-testid=row]'},
    {'t': 6900, 'scroll': '#sheet', 'toSel': '#det .why', 'pad': 64, 'dur': 900},
    {'t': 9300, 'do': 'close'},
    {'t': 9350, 'scroll': 'win', 'to': 0, 'dur': 500},
    {'t': 9600, 'cap': 'CSV preview: accounts and source links'},
    {'t': 9700, 'move': '[data-testid=csv-btn]', 'dur': 600},
    {'t': 10400, 'do': 'click', 'sel': '[data-testid=csv-btn]'},
    {'t': 13000, 'do': 'csvclose'},
    {'t': 13100, 'cap': 'Contacts: a next step, not in this sample'},
    {'t': 13150, 'move': '[data-testid=contacts-btn]', 'dur': 500},
    {'t': 13800, 'scroll': 'win', 'toSel': '#contacts', 'pad': 120, 'dur': 800},
    {'t': 14700, 'move': '#contacts b', 'dur': 600},
    {'t': 16300},
]
for a in A:
    a['lane_label'] = 'Switch play' if a.get('lane') == 'switch' else ''
used_bands = [b for b in ['10,000+', '1,000 to 9,999', 'Under 1,000', '1,000+ locations', 'Under 1,000 locations', 'Size not found'] if any(a['band'] == b for a in A)]
cfg = dict(
    title='Ranked account sample for Callbright', seller='Callbright',
    band_l='Ranked account sample', band_r='Prepared Dec 2026 · source dates shown', band_r_short='Dec 2026 · sources dated',
    eyebrow='Prepared for Callbright', h1='Who to call <em>first</em>.',
    sub=f'{N} US companies ranked by size and 2026 phone, contact center and customer service moves',
    foot='Invented example · every company, quote and number is made up · contacts are a next step',
    fit_name='Company size', size_label='Size', signal_label='2026 events', lane_tag='Switch play',
    bands=used_bands,
    signals=[[k, v['short']] for k, v in rules['event_points'].items() if any(a['sig'] == k for a in A)],
    contacts_title='Decision makers per account can be added as a next step',
    contacts_sub='This sample lists companies only: no people, emails or profiles.',
    csv_name='callbright_ranked_account_sample.csv',
    csv_cols=[['rank', 'rank'], ['company', 'n'], ['domain', 'domain'], ['score', 'score'], ['fit_tier', 'tier'], ['employees', 'employees'],
              ['locations', 'locations'], ['size_source', 'size_src_short'], ['size_as_of', 'size_asof'], ['event', 'why'], ['event_type', 'sig_short'],
              ['switch_play', 'lane_label'], ['rival_source_url', 'rival_url'], ['source', 'publisher'], ['source_url', 'tim_url'],
              ['source_date', 'pub_date'], ['checked', 'checked']],
    method_html=method, end_html=end_html, rec_timeline=TL, rec_end=16300, rec_cursor0=[330, 330],
    accounts=A,
)
print(build(cfg, THEME, os.path.join(HERE, 'ranked_sample.html')))
