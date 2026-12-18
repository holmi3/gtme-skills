"""Build the ranked sample page: one self-contained HTML file.

build(cfg, theme_css, out_html, fonts_dir=None) fills rankpage.html with the theme CSS (fonts inlined as base64 when
fonts_dir is given) and the config, including the ranked accounts from rank_sample.py. The same file is the
deliverable, the test target (tests.js) and the GIF source (record.js films it with ?rec=1).
"""
import base64, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
REQUIRED = ('title', 'seller', 'h1', 'sub', 'eyebrow', 'band_l', 'band_r', 'band_r_short', 'foot', 'fit_name', 'bands',
            'signals', 'contacts_title', 'contacts_sub', 'csv_name', 'csv_cols', 'method_html', 'end_html',
            'rec_timeline', 'rec_end', 'rec_cursor0', 'accounts')


def inline_fonts(css, fonts_dir):
    def rep(m):
        with open(os.path.join(fonts_dir, m.group(1)), 'rb') as f:
            return 'url(data:font/woff2;base64,' + base64.b64encode(f.read()).decode() + ')'
    return re.sub(r'url\(fonts/([^)]+\.woff2)\)', rep, css)


def host(url):
    m = re.match(r'https?://(?:www\.)?([^/]+)', url or '')
    return m.group(1) if m else ''


def size_src_short(a):
    """Short label for where the size came from. Every shown size has a public link (rank_sample.py checks it)."""
    if a.get('size_src_label'):
        return a['size_src_label']
    u = a.get('size_url') or ''
    if not (a.get('employees') or a.get('locations')):
        return ''
    if a.get('locations') and not a.get('employees'):
        return host(u) + ' (public page)'
    if 'wikipedia.org' in u:
        return 'Wikipedia'
    if 'sec.gov' in u:
        return 'SEC filing'
    return host(u) + ' (company page)' if host(u) else (a.get('size_src') or '')[:70]


def build(cfg, theme_css, out_html, fonts_dir=None):
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise SystemExit('config is missing: ' + ', '.join(missing))
    for a in cfg['accounts']:
        a['size_src_short'] = size_src_short(a)
    with open(os.path.join(HERE, 'rankpage.html')) as f:
        tpl = f.read()
    css = inline_fonts(theme_css, fonts_dir) if fonts_dir else theme_css
    data = json.dumps(cfg, ensure_ascii=False).replace('</', '<\\/')
    page = tpl.replace('/*THEME*/', css).replace('/*DATA*/', data).replace('/*TITLE*/', cfg['title'])
    with open(out_html, 'w') as f:
        f.write(page)
    return out_html
