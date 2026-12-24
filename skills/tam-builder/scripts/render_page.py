#!/usr/bin/env python3
"""render_page.py: one self-contained HTML page of the ranked list, for sales to read. Standard library only.

    python render_page.py --model model.json --file accounts.csv --out ranked.html [--evidence evidence.csv] [--title "..."]
                          [--theme theme.json] [--chart target|bands|both|none] [--slice-by COLUMN] [--runs runs.jsonl] [--graph]

Reads the newest S<n>- set. Shows band tiles (click to filter), a search box, the ranked table, and per account the
brief, the likely owner, each part's receipt and an "All signals" section. Opens from disk; no server. The only network
request is the client's web font, when the theme names one on Google Fonts or Bunny Fonts.

--theme takes the file brand_theme.py writes: the client's colors for a light and a dark page, fonts, corner radius
and which mode opens first. Without it the page uses a neutral built-in look. Either way there is a Light / Dark switch.

The page also carries a closed "Try other weights" panel: one slider per rule that adds points, starting at the
model's own weights, plus the hot and warm cut-offs. Moving a slider re-scores every row in the browser from that row's
own rule points and re-sorts the list, and the panel lists the model.json edits that give the same result. It changes
nothing on disk. Before adding it, the script re-scores every row with the model and checks it gets the parts, totals,
bands and confidence on the file. If any row differs (an old model, or a different --as-of than the scoring run used),
the panel is left off and the script says why. --no-weights leaves it off on purpose.

--chart adds a picture of the whole list above the band tiles; ask the owner which one they want:
  target  a round target: every account is a dot, a higher total sits closer to the center, the rings are the hot and
          warm cut-offs, the slices are one column (--slice-by, or "chart": {"slice_by": ..., "slice_label": ...} in the model; a number
          column is cut by the steps of the model's bands rule on it), research and out rows wait on the rim. Click a
          dot to open its row.
  bands   a bar graph of totals, each bar split by band, with the cut-offs as dashed lines.
  both    the two side by side. none (the default) leaves the charts out.
Both charts follow the what-if weights panel.

--graph puts a scoring graph at the top of the page, drawn like nodes on a board: one card per part (its question,
its points and a slider per rule), wired into a Score card (the formula and the top six), wired into a Bands card (a bar
graph of every total, the band counts and the hot and warm cut-offs). Its sliders move the same what-if weights as the
panel. A part's "question" key in the model is shown on its card. Long lists show 100 rows at a time.

--runs takes the score history log_run.py writes. The page then lists every run of the model, newest first, on a
timeline: its label and time, one stacked bar of its band counts, the counts, and the plain note on what changed.

"All signals" is added when --evidence is passed (the file apply_evidence.py writes). In an open row, an account with
evidence lines gets a closed section that lists each fact found, with its confidence, the date it was read, the quote
and a link to the page, then what was checked with nothing found (a none_found or no value, which carries a
"[checked] ..." note) and what is still unknown. An account with no lines gets one sentence saying so. Field and value
names use the model's plain words (brief.fields and brief.value_labels) where it has them. The link text is only the
site name. A "[checked] ..." note shows as what was read, never as a quote. The top line counts what the section lists.
"""
import argparse, csv, html, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import apply_rule, parse_date, read, score_row  # noqa: E402
import hashlib  # noqa: E402
import datetime as dt  # noqa: E402

# The built-in look when no --theme is given. Same token names brand_theme.py writes.
DEFAULT_THEME = {
    "client": None, "default_mode": None, "radius": "4px",
    "fonts": {"body": "system-ui, -apple-system, 'Segoe UI', sans-serif", "heading": None, "heading_weight": "650", "css_url": None,
              "mono": "ui-monospace, Menlo, Consolas, monospace"},
    "light": {"bg": "#fbfbf9", "surface": "#ffffff", "fg": "#1d1d1b", "heading": "#1d1d1b", "muted": "#64635e", "line": "#e2e1dc",
              "accent": "#1d1d1b", "accent_fg": "#ffffff", "link": "#1d1d1b", "hot_bg": "#b4321e", "hot_fg": "#ffffff",
              "warm_bg": "#f0c463", "warm_fg": "#1d1d1b", "cold": "#2f6690", "research": "#64635e", "out": "#86857f"},
    "dark": {"bg": "#141413", "surface": "#1c1c1a", "fg": "#ecebe6", "heading": "#ecebe6", "muted": "#a3a29c", "line": "#2e2d2a",
             "accent": "#ecebe6", "accent_fg": "#141413", "link": "#ecebe6", "hot_bg": "#ef6f55", "hot_fg": "#141413",
             "warm_bg": "#e0b04a", "warm_fg": "#141413", "cold": "#7fb2dc", "research": "#a3a29c", "out": "#8a8983"},
}
TOKENS = ["bg", "surface", "fg", "heading", "muted", "line", "accent", "accent_fg", "link", "hot_bg", "hot_fg", "warm_bg",
          "warm_fg", "cold", "research", "out"]
LOOKS = ("canvas",)  # built-in layouts a theme can ask for with "look"; see themes/
FONT_HOSTS = ("https://fonts.googleapis.com/", "https://fonts.bunny.net/")
SAFE = re.compile(r"^[#\w\s.,'\"()%-]*$")  # what a font stack may contain; anything else is dropped
COLOR = re.compile(r"^(#[0-9a-fA-F]{3,8}|(rgb|hsl)a?\([\d.,%\s/]+\))$")  # what a color token may be


def css_vars(t, fallback):
    out = []
    for k in TOKENS:
        v = str(t.get(k) or fallback[k])
        out.append(f"--{k.replace('_', '-')}:{v if COLOR.match(v) else fallback[k]}")
    return ";".join(out)


def theme_css(theme):
    d = DEFAULT_THEME
    th = theme or d
    fonts = {**d["fonts"], **{k: v for k, v in (th.get("fonts") or {}).items() if v}}
    body = fonts["body"] if SAFE.match(fonts["body"]) else d["fonts"]["body"]
    if "sans-serif" not in body and "serif" not in body:
        body += ", system-ui, sans-serif"
    head = fonts.get("heading") or body
    head = head if SAFE.match(head) else body
    weight = str(fonts.get("heading_weight") or "650")
    weight = weight if weight.isdigit() else "650"
    radius = str(th.get("radius") or d["radius"])
    radius = radius if re.match(r"^\d+(\.\d+)?px$", radius) else d["radius"]
    url = fonts.get("css_url") or ""
    link = f"@import url('{url}');" if url.startswith(FONT_HOSTS) and "'" not in url else ""
    mode = th.get("default_mode") if th.get("default_mode") in ("light", "dark") else None
    mono = fonts.get("mono") if SAFE.match(fonts.get("mono") or "") else d["fonts"]["mono"]
    look = th.get("look") if th.get("look") in LOOKS else None
    attrs = (f' data-theme="{mode}"' if mode else "") + (f' data-look="{look}"' if look else "")
    return {"__FONTLINK__": link, "__MONOFONT__": mono, "__LIGHT__": css_vars(th.get("light") or {}, d["light"]),
            "__DARK__": css_vars(th.get("dark") or {}, d["dark"]), "__RADIUS__": radius, "__BODYFONT__": body,
            "__HEADFONT__": head, "__HEADWEIGHT__": weight, "__MODEATTR__": attrs}


PANEL = '<details class="wt" id="wt"><summary>Try other weights<small>Move the sliders and the list re-sorts. Starts at the model\'s weights; nothing on disk changes.</small></summary><div id="wtBody"></div></details>'

BANDS = [("hot", "personal outreach now"), ("warm", "after hot is done"), ("cold", "nurture only"),
         ("research", "not handed over until a page is read"), ("out", "disqualified, kept with its reason")]

PAGE = """<!doctype html>
<html lang="en"__MODEATTR__><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
__FONTLINK__
:root{__LIGHT__;--radius:__RADIUS__;--mono-font:__MONOFONT__;--body-font:__BODYFONT__;--heading-font:__HEADFONT__;--heading-weight:__HEADWEIGHT__;color-scheme:light}
@media (prefers-color-scheme: dark){:root:not([data-theme=light]){__DARK__;color-scheme:dark}}
:root[data-theme=dark]{__DARK__;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 var(--body-font)}
main{max-width:1100px;margin:0 auto;padding:24px 16px 64px}
header{display:flex;gap:12px;align-items:flex-start;justify-content:space-between;border-bottom:3px solid var(--accent);padding-bottom:12px;margin-bottom:16px}
h1{font:var(--heading-weight) 24px/1.2 var(--heading-font);color:var(--heading);margin:0 0 4px}.sub{color:var(--muted);margin:0}
.mode{flex:none;background:var(--accent);color:var(--accent-fg);border:0;border-radius:var(--radius);padding:7px 14px;font:600 13px/1.2 var(--body-font);cursor:pointer}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin-bottom:16px}
.tile{border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);padding:10px 12px;cursor:pointer;text-align:left;color:inherit;font:inherit}
.tile b{display:block;font-size:24px;line-height:1.2;margin-bottom:4px}.tile span.l{display:block;color:var(--muted);font-size:13px;margin-top:4px}.tile[aria-pressed=true]{outline:2px solid var(--fg);outline-offset:-1px}
input[type=search]{width:100%;padding:9px 10px;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);color:var(--fg);font:inherit;margin-bottom:12px}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface)}table{border-collapse:collapse;width:100%;min-width:680px}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{font-size:12px;color:var(--muted);font-weight:600}
td.n{text-align:right;font-variant-numeric:tabular-nums}tr.row{cursor:pointer}tr.row:hover{background:color-mix(in srgb,var(--line) 35%,transparent)}
.chip{display:inline-block;padding:1px 9px;border:1px solid currentColor;border-radius:min(var(--radius),999px);font-size:12px;font-weight:600}
.chip.hot{background:var(--hot-bg);color:var(--hot-fg);border-color:var(--hot-bg)}.chip.warm{background:var(--warm-bg);color:var(--warm-fg);border-color:var(--warm-bg)}
.chip.cold{color:var(--cold)}.chip.research{color:var(--research);border-style:dashed}.chip.out{color:var(--out)}
tr.detail td{background:var(--bg)}.detail p{margin:4px 0 10px}.detail ul{margin:4px 0 10px;padding-left:18px}.k{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.04em}
details.sg{margin:6px 0 10px;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);padding:8px 12px}
details.sg>summary{cursor:pointer;font-weight:600}details.sg>summary small{font-weight:400;color:var(--muted);font-size:13px;margin-left:10px}
.detail ul.sg-l{list-style:none;padding-left:0;margin:6px 0 8px}.sg-l li{padding:7px 0;border-top:1px dashed var(--line)}
.sg-m{color:var(--muted);font-size:13px}.sg-q{margin:3px 0;padding-left:10px;border-left:2px solid var(--line);color:var(--muted);overflow-wrap:anywhere}.sg-l a{font-size:13px}
details.legend{margin:16px 0;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);padding:10px 12px}details.legend summary{cursor:pointer}
.legend table{min-width:0}a{color:var(--link)}footer{color:var(--muted);font-size:12px;margin-top:24px}
details.wt{margin:0 0 16px;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);padding:10px 12px}
details.wt>summary{cursor:pointer;font-weight:600}details.wt>summary small{display:block;font-weight:400;color:var(--muted);font-size:13px}
.wt-pre{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:12px 0}.wt-pre>span.l{color:var(--muted);font-size:13px}
.wt-b{border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:min(var(--radius),999px);padding:3px 10px;font:500 13px/1.3 var(--body-font);cursor:pointer}
.wt-b[aria-pressed=true]{background:var(--accent);color:var(--accent-fg);border-color:var(--accent)}.wt-b.x{padding:3px 7px;margin-left:-4px}
.wt-g{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px}
.wt-p{border:1px solid var(--line);border-radius:var(--radius);padding:8px 10px;background:var(--bg)}.wt-p h3{font:600 14px/1.3 var(--body-font);margin:0 0 6px;display:flex;justify-content:space-between;gap:8px}
.wt-p h3 span,.wt-s small,.wt-note{color:var(--muted);font-weight:400;font-size:12px}
.wt-s{display:grid;grid-template-columns:1fr auto;gap:0 8px;margin:6px 0;font-size:13px}.wt-s input{grid-column:1/-1;width:100%}.wt-s output{font-variant-numeric:tabular-nums}
.wt-s small{grid-column:1/-1}.chg{font-weight:700;color:var(--fg)}
.wt-ed{flex-basis:100%;margin-top:6px}.wt-ed ul{margin:4px 0;padding-left:18px}.wt-if{display:none;margin:10px 0 0;padding:8px 10px;border-left:3px solid var(--accent);background:var(--bg);font-size:13px}.wt-if.on{display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.wt-top{margin:6px 0 0;padding-left:20px;font-size:13px}.wt-top .mv{color:var(--muted);font-size:12px}
.wt-form{display:inline-flex;gap:6px}.wt-form[hidden]{display:none}.wt-form input{padding:3px 8px;border:1px solid var(--line);border-radius:var(--radius);background:var(--bg);color:var(--fg);font:inherit;font-size:13px}
small.was,small.d{display:block;color:var(--muted);font-size:11px;font-weight:400}small.d{display:inline;margin-left:6px}
.sbar{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 14px;font:500 12.5px/1.4 var(--mono-font);color:var(--muted);margin:22px 2px 10px}.sbar b{color:var(--fg);margin-right:8px}
.charts{display:grid;align-items:start;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:10px;margin:0 0 16px}
.chart{border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);padding:10px 12px;min-width:0}
.chart h2{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font:600 14px/1.3 var(--body-font);margin:0 0 6px}.chart h2 small{font:500 12px var(--mono-font);color:var(--muted)}
.chart svg{display:block;width:100%;height:auto;max-height:420px}.chart svg text{font:500 9px var(--mono-font);fill:var(--muted)}.chart svg text.n{font-weight:700;fill:var(--fg)}
.chart .ring{fill:none;stroke:var(--line);stroke-width:1}.chart .ring.hot{stroke:var(--hot-bg);stroke-width:1.4}.chart .cut{stroke:var(--fg);stroke-width:1;stroke-dasharray:2 2;opacity:.6}
.chart circle[data-k]{cursor:pointer}.chart circle[data-k]:hover{stroke:var(--fg);stroke-width:1.5}
.f-hot{fill:var(--hot-bg)}.f-warm{fill:var(--warm-bg)}.f-cold{fill:var(--cold)}.f-research{fill:var(--research)}.f-out{fill:var(--out)}
.b-hot{background:var(--hot-bg)}.b-warm{background:var(--warm-bg)}.b-cold{background:var(--cold)}.b-research{background:var(--research)}.b-out{background:var(--out)}
.leg{display:flex;flex-wrap:wrap;gap:4px 14px;list-style:none;margin:6px 0 0;padding:0;font:500 12px var(--mono-font);color:var(--muted)}.leg b{color:var(--fg)}
.sw{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}
.runs{position:relative;padding-left:26px}.runs::before{content:"";position:absolute;left:9px;top:14px;bottom:14px;border-left:1.6px solid var(--line)}
.run{position:relative;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);padding:11px 13px;margin-bottom:10px}
.run::before{content:"";position:absolute;left:-22px;top:15px;width:10px;height:10px;border-radius:50%;background:var(--bg);border:1.6px solid var(--muted)}
.run.cur::before{background:var(--accent);border-color:var(--accent)}.run.wi{border-style:dashed;border-color:var(--accent)}
.run h3{display:flex;flex-wrap:wrap;gap:2px 12px;align-items:baseline;font:600 15px/1.3 var(--body-font);margin:0}.run h3 small{font:500 12px var(--mono-font);color:var(--muted)}
.rbar{display:flex;height:13px;border-radius:4px;overflow:hidden;margin:8px 0 6px;background:var(--line)}.rbar i{display:block;height:100%}
.rc{display:flex;flex-wrap:wrap;gap:2px 14px;font:500 12px var(--mono-font);color:var(--muted)}.rc b{color:var(--fg)}.run p{margin:6px 0 0;font-size:13.5px;color:var(--muted)}
/* The canvas look (theme "look": "canvas"): a dotted board, cards like nodes, mono labels. */
[data-look=canvas] body{background:radial-gradient(circle,color-mix(in srgb,var(--fg) 14%,transparent) 1px,transparent 1.6px) 0 0/18px 18px,var(--bg)}
[data-look=canvas] header{border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);padding:14px 16px;box-shadow:0 1px 2px rgba(0,0,0,.25)}
[data-look=canvas] h1{letter-spacing:-.025em;font-size:28px}[data-look=canvas] .sub,[data-look=canvas] .k,[data-look=canvas] th,[data-look=canvas] .tile span.l{font-family:var(--mono-font)}
[data-look=canvas] .k,[data-look=canvas] th{font-size:11px;letter-spacing:.04em;text-transform:uppercase}
[data-look=canvas] .tile,[data-look=canvas] .chart,[data-look=canvas] .run,[data-look=canvas] .wrap,[data-look=canvas] details.wt,[data-look=canvas] details.legend{box-shadow:0 1px 2px rgba(0,0,0,.25)}
[data-look=canvas] .tile b,[data-look=canvas] td.n{font-family:var(--mono-font)}[data-look=canvas] .tile[aria-pressed=true]{outline:2px solid var(--accent)}
/* The scoring graph (--graph): parts on the left feed the score in the middle, which feeds the bands on the right. */
main.wide{max-width:1320px}
.graph{position:relative;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.85fr) minmax(0,1fr);column-gap:64px;align-items:start;margin:0 0 18px;--g0:var(--hot-bg);--g1:var(--warm-bg);--g2:var(--cold);--g3:var(--research)}
.gcol{display:flex;flex-direction:column;gap:12px;min-width:0;position:relative;z-index:1}.gmid{align-self:center}
.gw{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;overflow:visible;z-index:0}.gw path{fill:none;stroke:var(--muted);stroke-width:1.2;opacity:.55}.gw circle{fill:var(--bg);stroke:var(--muted);stroke-width:1.2}
.gn{border:1px solid var(--line);border-radius:var(--radius);background:var(--surface);overflow:hidden}
.gh{display:flex;align-items:center;gap:10px;width:100%;padding:10px 12px;background:none;border:0;color:inherit;font:inherit;text-align:left}button.gh{cursor:pointer}
.gi{flex:none;display:grid;place-items:center;width:30px;height:30px;border-radius:8px;background:var(--gc);color:var(--bg);font:700 14px var(--mono-font)}
.gt{flex:1;min-width:0;display:flex;flex-direction:column}.gt small{font:500 10.5px/1.3 var(--mono-font);letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}.gt b{font:600 16px/1.25 var(--heading-font);color:var(--heading)}
.gv{flex:none;font:500 12.5px var(--mono-font);color:var(--muted)}.gv b{color:var(--fg);font-size:14px}
.gch{flex:none;width:8px;height:8px;border-right:1.5px solid var(--muted);border-bottom:1.5px solid var(--muted);transform:rotate(-45deg);margin:0 2px 0 2px;transition:transform .15s}.gh[aria-expanded=true] .gch{transform:rotate(45deg)}
.gb{padding:2px 12px 4px;border-top:1px solid var(--line)}.gb[hidden]{display:none}
.gs{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 12px;align-items:center;margin:10px 0;font-size:13.5px}.gs span{grid-column:1}.gs input{grid-column:1;width:100%;margin:0;accent-color:var(--gc,var(--accent))}.gs output{grid-row:1/3;grid-column:2;font:700 13px var(--mono-font);min-width:2.5ch;text-align:right}
.gfoot{margin:0;padding:8px 12px;border-top:1px solid var(--line);font:500 11.5px/1.45 var(--mono-font);color:var(--muted)}
.gfx{margin:0;padding:10px 12px;border-top:1px solid var(--line);font:500 12.5px/1.6 var(--mono-font);color:var(--muted)}
.glist{list-style:none;margin:0;padding:0;counter-reset:g}.glist li{counter-increment:g;border-top:1px solid var(--line)}
.glist button{display:flex;width:100%;gap:10px;align-items:baseline;padding:7px 12px;background:none;border:0;color:inherit;font:inherit;font-size:14px;cursor:pointer;text-align:left}
.glist button::before{content:counter(g);font:500 11px var(--mono-font);color:var(--muted);min-width:1.5ch}.glist span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}.glist b{font:700 13.5px var(--mono-font)}
.glist button:hover{background:color-mix(in srgb,var(--line) 35%,transparent)}
#gHist{padding:12px 12px 0;border-top:1px solid var(--line)}#gHist svg{display:block;width:100%;height:auto}#gHist text{font:500 8px var(--mono-font);fill:var(--muted)}
.graph .cut{stroke:var(--fg);stroke-width:.8;stroke-dasharray:2 2;opacity:.6}
.gcnt{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:10px 12px}
.gk{display:flex;flex-direction:column;gap:2px;padding:8px 10px;border:1px solid var(--line);border-radius:calc(var(--radius) * .8);background:var(--bg);color:inherit;font:inherit;text-align:left;cursor:pointer}
.gk small{font:500 10.5px var(--mono-font);letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}.gk b{font:700 22px/1.1 var(--mono-font)}.gk[aria-pressed=true]{outline:2px solid var(--accent);outline-offset:-1px}
.gbands .gs{margin:10px 12px}.graph .chg{color:var(--accent)}
@media (max-width:899px){.graph{grid-template-columns:minmax(0,1fr);row-gap:12px}.gw{display:none}.gmid{align-self:stretch}}
[data-look=canvas] .gn{box-shadow:0 1px 2px rgba(0,0,0,.25)}
</style></head><body><main__MAINCLS__>
<header><div><h1>__TITLE__</h1><p class="sub">__SUB__</p></div><button class="mode" id="mode" type="button">Dark</button></header>
__GRAPH____PANEL____CHARTS__<div class="tiles" id="tiles"></div>
<input type="search" id="q" placeholder="Search company, domain, owner or brief" aria-label="Search">
<div class="wrap"><table><thead><tr><th>#</th><th>Company</th><th>Band</th><th class="n">Total</th>__PARTHEADS__<th>Likely owner</th></tr></thead><tbody id="tb"></tbody></table></div>
__HISTORY__<details class="legend"><summary>How to read this page</summary>__LEGEND__</details>
<footer>__FOOT__</footer>
</main>
<script>
const DATA = __DATA__; const PARTS = __PARTS__; const WT = __WT__; const SIG = __SIG__; const CH = __CH__; const RUNS = __RUNS__; const GR = __GR__; let WTX = null;
let CUT = __CUT__; /* hot and warm cut-offs; the what-if panel moves them */
let band = null, q = "", open = null, lim = 100, whatIf = false, wasOf = () => "", delta = () => "";
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
/* All signals: every evidence line for the open account. Found facts first, then what was checked with nothing found,
   then what was read but is still unknown. Labels are the model's own plain words where it has them. The link text is
   the site name. The top line counts what the section lists. SIG is null when no evidence file was passed. */
const sigOpen = new Set();
const sigVal = e => String(e.value ?? "").trim().toLowerCase();
const sigKind = e => {const v = sigVal(e); return v === "none_found" || v === "no" ? "none" : v === "unknown" ? "unknown" : "found"};
const sigPlain = s => String(s ?? "").replace(/_/g, " ");
const sigOwn = (o, k) => o && Object.prototype.hasOwnProperty.call(o, k) && typeof o[k] !== "object" ? String(o[k]) : "";
const sigLabel = e => sigOwn(SIG.fields, e.field) || sigPlain(e.field);
const sigValue = e => sigOwn(Object.prototype.hasOwnProperty.call(SIG.values, e.field) ? SIG.values[e.field] : null, e.value) || sigPlain(e.value);
const sigChecked = q => String(q ?? "").startsWith("[checked]");
const sigRead = q => sigChecked(q) ? String(q).slice(9).trim() : "";
const sigMeta = e => [e.confidence ? e.confidence + " confidence" : "", e.read_on ? "read " + e.read_on : ""].filter(Boolean).join(", ");
function sigLink(u){try{const x=new URL(u);if(x.protocol!=="http:"&&x.protocol!=="https:")return "";return `<a href="${esc(x.href)}" target="_blank" rel="noopener noreferrer">${esc(x.hostname.replace(/^www[.]/,""))}</a>`}catch(e){return ""}}
function signals(r){if(!SIG)return "";const E=r.evidence||[];if(!E.length)return `<div class="k">All signals</div><p>No page quotes are saved for this account.</p>`;
 const f=E.filter(e=>sigKind(e)==="found"),n=E.filter(e=>sigKind(e)==="none"),u=E.filter(e=>sigKind(e)==="unknown");
 const sum=[f.length?`${f.length} found`:"",n.length?`${n.length} checked, nothing found`:"",u.length?`${u.length} still unknown`:""].filter(Boolean).join(" · ");
 const item=e=>`<li><b>${esc(sigLabel(e))}</b>${sigVal(e)&&sigVal(e)!=="yes"?": "+esc(sigValue(e)):""} <span class="sg-m">${esc(sigMeta(e))}</span>${e.quote?(sigChecked(e.quote)?`<div class="sg-q">What was read: ${esc(sigRead(e.quote))}</div>`:`<div class="sg-q">&ldquo;${esc(e.quote)}&rdquo;</div>`):""}${sigLink(e.url)}</li>`;
 const miss=e=>`<li><b>${esc(sigLabel(e))}</b>: ${esc(sigRead(e.quote)||(sigKind(e)==="unknown"?"Read, but the page does not say.":"Checked, nothing found."))} <span class="sg-m">${esc(sigMeta(e))}</span> ${sigLink(e.url)}</li>`;
 return `<details class="sg"${sigOpen.has(r.key)?" open":""}><summary>All signals<small>${esc(sum)}</small></summary>`+(f.length?`<ul class="sg-l">${f.map(item).join("")}</ul>`:"")+(n.length?`<div class="k">Checked, nothing found</div><ul class="sg-l">${n.map(miss).join("")}</ul>`:"")+(u.length?`<div class="k">Still unknown</div><ul class="sg-l">${u.map(miss).join("")}</ul>`:"")+`</details>`}
function tiles(){const t=document.getElementById("tiles");t.innerHTML="";for(const [b,label] of __BANDS__){const n=DATA.filter(r=>r.band===b).length;const el=document.createElement("button");el.className="tile";el.setAttribute("aria-pressed",band===b);el.innerHTML=`<b>${n}${whatIf?delta(b,n):""}</b><span class="chip ${b}">${b}</span><span class="l">${esc(label)}</span>`;el.onclick=()=>{band=band===b?null:b;render()};t.appendChild(el)}}
function render(){tiles();const tb=document.getElementById("tb");tb.innerHTML="";const ql=q.toLowerCase();let i=0,more=0;
 for(const r of DATA){if(band&&r.band!==band)continue;if(ql&&!(r.company+r.key+r.owner+r.brief).toLowerCase().includes(ql))continue;i++;if(i>lim&&r.key!==open){more++;continue}
  const tr=document.createElement("tr");tr.className="row";tr.dataset.k=r.key;tr.innerHTML=`<td class="n">${i}</td><td><b>${esc(r.company)}</b><br><span class="k">${esc(r.key)}</span></td><td><span class="chip ${esc(r.band)}">${esc(r.band)}</span></td><td class="n">${esc(r.total)}${whatIf?wasOf(r):""}</td>`+PARTS.map(p=>`<td class="n">${esc(r.parts[p])}</td>`).join("")+`<td>${esc(r.owner)}</td>`;
  tr.onclick=()=>{open=open===r.key?null:r.key;render()};tb.appendChild(tr);
  if(open===r.key){const d=document.createElement("tr");d.className="detail";
   d.innerHTML=`<td></td><td colspan="${4+PARTS.length}">`+(r.brief?`<div class="k">Account brief</div><p>${esc(r.brief)}</p>`:"")+(r.owner?`<div class="k">Likely owner</div><p>${esc(r.owner)}${r.champion?", with the "+esc(r.champion)+" as champion":""}. <span class="k">${esc(r.owner_basis)}</span></p>`:"")+`<div class="k">Why it scores ${esc(whatIf?r._o.total:r.total)} at the model's weights (${esc(r.confidence||"no")} confidence)</div><ul>${r.why.split(" | ").map(w=>`<li>${esc(w)}</li>`).join("")}</ul>`+signals(r)+`</td>`;tb.appendChild(d);const sg=d.querySelector("details.sg");if(sg)sg.ontoggle=()=>{sg.open?sigOpen.add(r.key):sigOpen.delete(r.key)}}}
 if(more){const m=document.createElement("tr");m.innerHTML=`<td></td><td colspan="${4+PARTS.length}"><button class="wt-b" type="button">Show ${Math.min(100,more)} more of ${more.toLocaleString()} not shown</button></td>`;m.querySelector("button").onclick=()=>{lim+=100;render()};tb.appendChild(m)}
 if(!i)tb.innerHTML=`<tr><td colspan="${5+PARTS.length}">No accounts match.</td></tr>`;charts();history();graph()}
document.getElementById("q").oninput=e=>{q=e.target.value;lim=100;render()};
__CHJS__
__GRJS__
__WTJS__
render();
const root=document.documentElement,mb=document.getElementById("mode");
const isDark=()=>root.dataset.theme?root.dataset.theme==="dark":matchMedia("(prefers-color-scheme: dark)").matches;
const label=()=>{mb.textContent=isDark()?"Light":"Dark";mb.setAttribute("aria-label","Switch to "+mb.textContent.toLowerCase()+" mode")};
mb.onclick=()=>{root.dataset.theme=isDark()?"light":"dark";label()};label();
</script></body></html>"""


WTJS = r'''if(WT){(()=>{
/* What-if weights. Each row carries its own points per rule (r.wt, from the model at render time). A slider sets the
   most points a rule can give; a row keeps its level on that rule and the slider scales it. Penalties stay fixed. Parts
   keep their caps, scaled with their sliders, and totals are not rescaled. */
const $=id=>document.getElementById(id), r1=x=>Math.round(x*10)/10, r3=x=>Math.round(x*1000)/1000;
const DEF={},W={};WT.parts.forEach(p=>p.rules.forEach(x=>{DEF[x.id]=x.d}));
const DTH=[WT.bands.hot,WT.bands.warm];let TH=DTH.slice(),cur="def";
const resetW=()=>{for(const k in DEF)W[k]=DEF[k];TH=DTH.slice()};resetW();
const isDef=()=>Object.keys(DEF).every(k=>W[k]===DEF[k])&&TH[0]===DTH[0]&&TH[1]===DTH[1];
const sum=(p,w)=>p.rules.reduce((s,x)=>s+w[x.id],0);
const cap=p=>{const d=sum(p,DEF);return d?p.max*sum(p,W)/d:p.max};
const TOP=WT.parts.reduce((s,p)=>s+p.max,0);
/* No rescaling: a part cap moves with its sliders and totals may pass TOP, so every what-if equals a plain model edit
   (rule points times W/D, part max = cap, the same cut-offs), shown under "Same result in the model file". */
const norm=()=>1;
const ORDER={hot:0,warm:1,cold:2,research:3,out:4},ORANK={},OB={};
DATA.forEach((r,i)=>{r._o={band:r.band,total:r.total,parts:{...r.parts},i};ORANK[r.key]=i+1;OB[r.band]=(OB[r.band]||0)+1});
function bandOf(r,t){if(r.confidence!=="medium"&&r.confidence!=="high")return"research";return t>=TH[0]?"hot":t>=TH[1]?"warm":"cold"}
function rescore(){whatIf=!isDef();
 if(!whatIf){DATA.forEach(r=>{r.band=r._o.band;r.total=r._o.total;r.parts={...r._o.parts}});DATA.sort((a,b)=>a._o.i-b._o.i);return}
 const n=norm();
 DATA.forEach(r=>{if(!r.wt)return;let t=0;const ps={};
  WT.parts.forEach(p=>{const c=r.wt[p.k];let raw=c.f;c.l.forEach(([id,v])=>{raw+=v*W[id]/DEF[id]});
   const v=Math.max(0,Math.min(cap(p),raw));t+=v;ps[p.k]=r1(v*n)});
  r.parts=ps;r.total=r1(t*n);r.band=bandOf(r,r.total)});
 DATA.sort((a,b)=>(ORDER[a.band]??9)-(ORDER[b.band]??9)||(Number(b.total)||0)-(Number(a.total)||0)||a._o.i-b._o.i);
}
wasOf=r=>{const o=r._o;if(String(o.total)===String(r.total)&&o.band===r.band)return"";return `<small class="was">was ${esc(o.total)}${o.band!==r.band?" "+esc(o.band):""}, #${ORANK[r.key]}</small>`};
delta=(b,n)=>{const d=n-(OB[b]||0);return d?`<small class="d">${d>0?"+":""}${d}</small>`:""};
const cap1=s=>s.charAt(0).toUpperCase()+s.slice(1);
const PRE={def:{}};WT.parts.forEach(p=>{const o={};p.rules.forEach(x=>{o[x.id]=x.d*2});PRE["x2:"+p.k]=o});
const box=$("wtBody");
box.innerHTML=`<div class="wt-pre" id="wtPre"><span class="l">Try:</span><button class="wt-b" type="button" data-p="def">Model weights</button>`+
 WT.parts.filter(p=>p.rules.length).map(p=>`<button class="wt-b" type="button" data-p="x2:${esc(p.k)}">${esc(cap1(p.k))} counts double</button>`).join("")+
 `<span id="wtCustom" style="display:contents"></span><button class="wt-b" id="wtSave" type="button" hidden>+ Save these weights</button>`+
 `<span class="wt-form" id="wtForm" hidden><input id="wtName" maxlength="40" placeholder="Name these weights" aria-label="Name these weights"><button class="wt-b" type="button" id="wtOk">Save</button><button class="wt-b" type="button" id="wtCancel">Cancel</button></span></div>`+
 `<div class="wt-g">`+WT.parts.map(p=>`<div class="wt-p"><h3>${esc(cap1(p.k))}<span data-mx="${esc(p.k)}"></span></h3>`+
  (p.rules.length?p.rules.map(x=>`<label class="wt-s"><span>${esc(x.label)}</span><output data-o="${esc(x.id)}"></output><input type="range" min="0" max="${Math.max(8,2*x.d)}" step="1" data-k="${esc(x.id)}" aria-label="${esc(p.k+": "+x.label)}"><small>model: up to ${x.d} points</small></label>`).join(""):`<p class="wt-note">No adjustable rules.</p>`)+
  (p.fixed?`<p class="wt-note">Penalties in this part stay at the model's values.</p>`:"")+`</div>`).join("")+
 `<div class="wt-p"><h3>Bands<span id="wtN"></span></h3><label class="wt-s"><span>Hot from</span><output id="wtO0"></output><input type="range" min="1" max="${2*TOP}" id="wtTh0" aria-label="Hot from score"><small>model: ${DTH[0]}</small></label>`+
 `<label class="wt-s"><span>Warm from</span><output id="wtO1"></output><input type="range" min="0" max="${2*TOP}" id="wtTh1" aria-label="Warm from score"><small>model: ${DTH[1]}</small></label>`+
 `<p class="wt-note">Research rows stay research at any score, because something the model needs is still unread. Out rows stay out.</p><div class="k">Top 8 now</div><ol class="wt-top" id="wtTop"></ol></div></div>`+
 `<div class="wt-if" id="wtIf"><span><b>What-if view.</b> The list below uses these weights. Nothing on disk changes, and each row's receipt still shows the model's points.</span><button class="wt-b" type="button" id="wtReset">Back to model weights</button><details class="wt-ed"><summary>Same result in the model file</summary><ul id="wtEdit"></ul><p class="wt-note">Make these edits in model.json and rescore to get this ranking for real. Values are rounded to 3 decimals, so a total can differ by a rounding step.</p></details></div>`+
 `<p class="wt-note">Each slider sets the most points a rule can give. Each company keeps its level on that rule (for example its size band), and the slider scales it. A part's cap moves with its sliders, so totals can go above ${TOP}. Saved weights stay in this browser only.</p>`;
box.querySelectorAll("input[data-k]").forEach(i=>i.addEventListener("input",()=>{W[i.dataset.k]=+i.value;cur="";update()}));
[0,1].forEach(i=>$("wtTh"+i).addEventListener("input",()=>{TH[i]=+$("wtTh"+i).value;if(TH[1]>TH[0]){if(i===0)TH[1]=TH[0];else TH[0]=TH[1]}cur="";update()}));
let CUSTOM={},canStore=true;try{CUSTOM=JSON.parse(localStorage.getItem(WT.store)||"{}")||{}}catch(e){CUSTOM={};canStore=false}
const store=()=>{try{localStorage.setItem(WT.store,JSON.stringify(CUSTOM))}catch(e){}};
function chips(){const ids=Object.keys(CUSTOM).sort((a,b)=>(CUSTOM[a].at||"")<(CUSTOM[b].at||"")?-1:1);
 $("wtCustom").innerHTML=ids.map(id=>`<button class="wt-b" type="button" data-c="${esc(id)}" aria-pressed="${cur==="c:"+id}">${esc(CUSTOM[id].name)}</button><button class="wt-b x" type="button" data-del="${esc(id)}" aria-label="Delete ${esc(CUSTOM[id].name)}">×</button>`).join("");
 $("wtSave").hidden=!canStore||!$("wtForm").hidden||isDef()||cur.startsWith("c:")}
$("wtPre").addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;
 if(b.dataset.p){resetW();Object.assign(W,PRE[b.dataset.p]||{});cur=b.dataset.p;update()}
 else if(b.dataset.c){const c=CUSTOM[b.dataset.c];if(!c)return;resetW();for(const k in c.w||{})if(k in DEF)W[k]=Math.max(0,Math.min(99,+c.w[k]||0));if(Array.isArray(c.th)&&c.th.length===2){TH=c.th.map(x=>Math.max(0,Math.min(2*TOP,Math.round(+x)||0)));if(TH[1]>TH[0])TH[1]=TH[0]}cur="c:"+b.dataset.c;update()}
 else if(b.dataset.del){if(cur==="c:"+b.dataset.del)cur="";delete CUSTOM[b.dataset.del];store();chips()}});
$("wtSave").onclick=()=>{$("wtForm").hidden=false;$("wtSave").hidden=true;$("wtName").value="";$("wtName").focus()};
$("wtCancel").onclick=()=>{$("wtForm").hidden=true;chips()};
function save(){const name=$("wtName").value.trim().slice(0,40);if(!name){$("wtName").focus();return}
 const id=name.toLowerCase().replace(/[^a-z0-9]+/g,"-").slice(0,30)+"-"+Date.now().toString(36);
 CUSTOM[id]={name,w:{...W},th:TH.slice(),at:new Date().toISOString()};store();cur="c:"+id;$("wtForm").hidden=true;update()}
$("wtOk").onclick=save;$("wtName").addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();save()}if(e.key==="Escape")$("wtCancel").onclick()});
$("wtReset").onclick=()=>{resetW();cur="def";update()};
function update(){rescore();CUT=TH.slice();const n=norm();
 box.querySelectorAll("input[data-k]").forEach(i=>{const k=i.dataset.k;i.value=W[k];const o=box.querySelector(`[data-o="${CSS.escape(k)}"]`);o.textContent=W[k];o.classList.toggle("chg",W[k]!==DEF[k])});
 [0,1].forEach(i=>{$("wtTh"+i).value=TH[i];$("wtO"+i).textContent=TH[i];$("wtO"+i).classList.toggle("chg",TH[i]!==DTH[i])});
 WT.parts.forEach(p=>{const v=whatIf?r1(cap(p)*n):p.max,el=box.querySelector(`[data-mx="${CSS.escape(p.k)}"]`);el.textContent=`up to ${v}`;el.classList.toggle("chg",v!==p.max)});
 $("wtN").textContent=DATA.length+" accounts";
 $("wtTop").innerHTML=DATA.slice(0,8).map((r,i)=>{const mv=ORANK[r.key]-(i+1);return `<li>${esc(r.company)} ${esc(r.total)} <span class="mv">${mv?(mv>0?"up "+mv:"down "+(-mv)):"same"}</span></li>`}).join("");
 box.querySelectorAll("button[data-p]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.p===cur));
 const ed=[];WT.parts.forEach(p=>{p.rules.forEach(x=>{if(W[x.id]!==x.d)ed.push(`${p.k} / ${x.label}: `+x.pts.map(([w,v])=>`${w} ${v} to ${r3(v*W[x.id]/x.d)}`).join(", ")+(x.neg?" (negative values stay as they are)":""))});
  const c=r3(cap(p));if(c!==p.max)ed.push(`${p.k}: max ${p.max} to ${c}`)});
 if(TH[0]!==DTH[0]||TH[1]!==DTH[1])ed.push(`bands: hot ${TH[0]}, warm ${TH[1]}`);
 $("wtEdit").innerHTML=ed.map(e=>`<li>${esc(e)}</li>`).join("");
 $("wtIf").classList.toggle("on",whatIf);chips();render()}
WTX={W,DEF,DTH,get TH(){return TH},cap:k=>{const p=WT.parts.find(x=>x.k===k);return p?cap(p):0},
 setW:(k,v)=>{W[k]=v;cur="";update()},setTH:(i,v)=>{TH[i]=v;if(TH[1]>TH[0]){if(i===0)TH[1]=TH[0];else TH[0]=TH[1]}cur="";update()}};
update();
})()}'''


GRJS = r'''/* The scoring graph (--graph): each part's rules feed the score, and the score feeds the bands. With the what-if
   weights on, its sliders move the same weights as the Try other weights panel; nothing on disk changes. */
let gDone=false;
const gC=["var(--g0)","var(--g1)","var(--g2)","var(--g3)"],gEl=id=>document.getElementById(id),gUp=s=>s.charAt(0).toUpperCase()+s.slice(1),gR=x=>Math.round(x*10)/10;
function gBuild(){const G=gEl("graph");if(!G||!GR)return false;const X=WTX;
 const parts=GR.parts.map((p,i)=>`<section class="gn gp" style="--gc:${gC[i%4]}">`+
  `<button class="gh" type="button" aria-expanded="${i===0}" data-gt="${esc(p.k)}"><span class="gi">${i+1}</span><span class="gt"><small>Step 1${p.q?" · "+esc(p.q):""}</small><b>${esc(gUp(p.k))}</b></span><span class="gv"><b data-gmx="${esc(p.k)}">${p.max}</b> pts</span><span class="gch" aria-hidden="true"></span></button>`+
  `<div class="gb"${i===0?"":" hidden"}>`+(p.rules.length?p.rules.map(x=>X?`<label class="gs"><span>${esc(gUp(x.label))}</span><output data-go="${esc(x.id)}">${x.d}</output><input type="range" min="0" max="${Math.max(8,2*x.d)}" step="1" value="${x.d}" data-gk="${esc(x.id)}" aria-label="${esc(p.k+": "+x.label)}"></label>`:`<div class="gs"><span>${esc(gUp(x.label))}</span><output>${x.d}</output></div>`).join(""):`<p class="gs">No adjustable rules.</p>`)+`</div>`+
  `<footer class="gfoot" data-gf="${esc(p.k)}"></footer></section>`).join("");
 const fx=GR.parts.map((p,i)=>`<b style="color:${gC[i%4]}">${esc(p.k)}</b>`).join(" + ");
 G.innerHTML=`<svg class="gw" id="gWire" aria-hidden="true"></svg><div class="gcol gparts">${parts}</div>`+
  `<div class="gcol gmid"><section class="gn gscore" style="--gc:var(--fg)"><div class="gh"><span class="gi">+</span><span class="gt"><small>Step 2 · Add up</small><b>Score</b></span><span class="gv">0 to <b id="gTop">${GR.top}</b></span></div><p class="gfx">score = ${fx}</p><ol class="glist" id="gList"></ol></section></div>`+
  `<div class="gcol gend"><section class="gn gbands" style="--gc:var(--hot-bg)"><div class="gh"><span class="gi">=</span><span class="gt"><small>Step 3 · Sort</small><b>Bands</b></span><span class="gv"><b id="gN"></b> scored</span></div><div id="gHist"></div><div class="gcnt" id="gCnt"></div>`+
  (X?`<label class="gs"><span>Hot from</span><output id="gO0"></output><input type="range" min="1" max="${2*GR.top}" id="gT0" aria-label="Hot from score"></label><label class="gs"><span>Warm from</span><output id="gO1"></output><input type="range" min="0" max="${2*GR.top}" id="gT1" aria-label="Warm from score"></label>`:"")+
  `<footer class="gfoot" id="gFoot"></footer></section></div>`;
 G.querySelectorAll("button[data-gt]").forEach(b=>b.onclick=()=>{const o=b.getAttribute("aria-expanded")!=="true";b.setAttribute("aria-expanded",o);b.nextElementSibling.hidden=!o;gWire()});
 if(X){G.querySelectorAll("input[data-gk]").forEach(i=>i.addEventListener("input",()=>X.setW(i.dataset.gk,+i.value)));
  [0,1].forEach(i=>gEl("gT"+i).addEventListener("input",e=>X.setTH(i,+e.target.value)))}
 gEl("gCnt").addEventListener("click",e=>{const b=e.target.closest("button[data-b]");if(!b)return;band=band===b.dataset.b?null:b.dataset.b;render();gEl("tiles").scrollIntoView({behavior:"smooth",block:"start"})});
 gEl("gList").addEventListener("click",e=>{const b=e.target.closest("button[data-k]");if(!b)return;open=b.dataset.k;band=null;q="";gEl("q").value="";render();
  const tr=[...document.querySelectorAll("tr.row")].find(t=>t.dataset.k===open);if(tr)tr.scrollIntoView({block:"center",behavior:"smooth"})});
 addEventListener("resize",gWire);if(document.fonts&&document.fonts.ready)document.fonts.ready.then(gWire);
 return true}
function gWire(){const G=gEl("graph"),S=gEl("gWire");if(!G||!S)return;
 if(getComputedStyle(S).display==="none"){S.innerHTML="";return}
 const g=G.getBoundingClientRect(),R=e=>{const b=e.getBoundingClientRect();return{l:b.left-g.left,r:b.right-g.left,m:(b.top+b.bottom)/2-g.top}};
 S.setAttribute("viewBox",`0 0 ${g.width} ${g.height}`);
 const cv=(x1,y1,x2,y2)=>{const k=Math.max(24,(x2-x1)/2);return `<path d="M${x1},${y1} C${x1+k},${y1} ${x2-k},${y2} ${x2},${y2}"/><circle cx="${x1}" cy="${y1}" r="3"/><circle cx="${x2}" cy="${y2}" r="3"/>`};
 const ps=[...G.querySelectorAll(".gp")],sc=R(G.querySelector(".gscore")),sh=R(G.querySelector(".gscore .gh")),bh=R(G.querySelector(".gbands .gh"));
 S.innerHTML=ps.map((p,i)=>{const a=R(p),h=R(p.querySelector(".gh"));return cv(a.r,h.m,sc.l,sh.m+(i-(ps.length-1)/2)*7)}).join("")+cv(sc.r,sh.m,bh.l,bh.m)}
function graph(){if(!GR)return;if(!gDone)gDone=gBuild();if(!gDone)return;const X=WTX,G=gEl("graph");
 const sc=DATA.filter(r=>r.band==="hot"||r.band==="warm"||r.band==="cold"),hot=DATA.filter(r=>r.band==="hot");
 const caps=GR.parts.map(p=>X?X.cap(p.k):p.max),capT=caps.reduce((a,b)=>a+b,0)||1;
 GR.parts.forEach((p,i)=>{const mx=gR(caps[i]),m=G.querySelector(`[data-gmx="${CSS.escape(p.k)}"]`);m.textContent=mx;m.classList.toggle("chg",mx!==p.max);
  const avg=hot.length?gR(hot.reduce((s,r)=>s+(+r.parts[p.k]||0),0)/hot.length):0;
  G.querySelector(`[data-gf="${CSS.escape(p.k)}"]`).textContent=`${Math.round(100*caps[i]/capT)}% of the score · hot avg ${avg} of ${mx}`;
  if(X)p.rules.forEach(x=>{const v=X.W[x.id],inp=G.querySelector(`[data-gk="${CSS.escape(x.id)}"]`),o=G.querySelector(`[data-go="${CSS.escape(x.id)}"]`);if(inp&&+inp.value!==v)inp.value=v;if(o){o.textContent=v;o.classList.toggle("chg",v!==x.d)}})});
 gEl("gTop").textContent=gR(capT);
 gEl("gList").innerHTML=sc.slice().sort((a,b)=>(+b.total||0)-(+a.total||0)).slice(0,6).map(r=>`<li><button type="button" data-k="${esc(r.key)}"><span>${esc(r.company)}</span><b>${esc(r.total)}</b></button></li>`).join("");
 const T=Math.max(GR.top,Math.ceil(capT)),N=50,H=90,bw=300/N,bins=[...Array(N)].map(()=>({hot:0,warm:0,cold:0}));
 sc.forEach(r=>{const i=Math.min(N-1,Math.floor(Math.max(0,+r.total||0)/T*N));bins[i][r.band]++});
 let mx=1;bins.forEach(b=>{mx=Math.max(mx,b.hot+b.warm+b.cold)});let s="";
 bins.forEach((b,i)=>{let y=H;["cold","warm","hot"].forEach(k=>{if(!b[k])return;const h=H*b[k]/mx;y-=h;s+=`<rect class="f-${k}" x="${(i*bw+.6).toFixed(2)}" y="${y.toFixed(1)}" width="${(bw-1.2).toFixed(2)}" height="${h.toFixed(1)}" rx="1"><title>${b[k]} ${k}, ${f1(i*T/N)} to ${f1((i+1)*T/N)}</title></rect>`})});
 const TH=X?X.TH:[GR.bands.hot,GR.bands.warm];
 TH.forEach(t=>{const x=Math.min(300,Math.max(0,t/T*300));s+=`<line class="cut" x1="${x}" x2="${x}" y1="0" y2="${H}"/><text x="${x}" y="${H+12}" text-anchor="middle">${t}</text>`});
 s+=`<text x="0" y="${H+12}">0</text><text x="300" y="${H+12}" text-anchor="end">${T}</text>`;
 const c={};DATA.forEach(r=>{c[r.band]=(c[r.band]||0)+1});
 gEl("gHist").innerHTML=`<svg viewBox="0 0 300 ${H+16}" role="img" aria-label="${esc(`A bar graph of ${sc.length} scored totals from 0 to ${T}: ${c.hot||0} hot from ${TH[0]}, ${c.warm||0} warm from ${TH[1]}, ${c.cold||0} cold.`)}">${s}</svg>`;
 gEl("gN").textContent=sc.length.toLocaleString();
 gEl("gCnt").innerHTML=["hot","warm","cold","research"].map(b=>`<button type="button" class="gk" data-b="${b}" aria-pressed="${band===b}"><small><span class="sw b-${b}"></span>${b}</small><b>${(c[b]||0).toLocaleString()}${whatIf?delta(b,c[b]||0):""}</b></button>`).join("");
 if(X)[0,1].forEach(i=>{gEl("gT"+i).value=TH[i];gEl("gO"+i).textContent=TH[i];gEl("gO"+i).classList.toggle("chg",TH[i]!==X.DTH[i])});
 gEl("gFoot").textContent=`${(c.research||0).toLocaleString()} research rows wait for a page read and ${(c.out||0).toLocaleString()} out rows are not scored. Click a count to filter the list.`;
 gWire()}'''


CHJS = r'''/* Charts (--chart) and the score history (--runs). Both read DATA as it stands, so they follow the what-if panel. */
const BORD=["hot","warm","cold","research","out"];
const hsh=s=>{let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return h>>>0};
const f1=x=>Math.round(x*10)/10;
function targetSvg(){
 const Z=340,c=Z/2,Ro=c-40,R=Ro*0.9,T=CH.top,names=CH.slice?CH.slice.names:[""],n=names.map(()=>0);
 DATA.forEach(r=>{n[r.sl||0]++});
 /* each slice's width follows its count, with a floor so a small slice still shows */
 const all=n.reduce((a,b)=>a+b,0)||1,floor=names.length>1?0.06:0;let sh=n.map(x=>x?Math.max(floor,x/all):0);const st=sh.reduce((a,b)=>a+b,0)||1;sh=sh.map(x=>x/st);
 let a=-Math.PI/2;const seg=sh.map(x=>{const g={a0:a,w:x*2*Math.PI};a+=g.w;return g});
 const rad=v=>R*Math.pow((T-Math.max(0,Math.min(T,v)))/T,0.75);
 let s=`<circle class="ring" cx="${c}" cy="${c}" r="${R}"/><circle class="ring" cx="${c}" cy="${c}" r="${rad(CUT[1]).toFixed(1)}"/><circle class="ring hot" cx="${c}" cy="${c}" r="${rad(CUT[0]).toFixed(1)}"/>`;
 if(names.length>1)seg.forEach(g=>{if(g.w)s+=`<line class="ring" x1="${c}" y1="${c}" x2="${(c+Math.cos(g.a0)*Ro).toFixed(1)}" y2="${(c+Math.sin(g.a0)*Ro).toFixed(1)}"/>`});
 s+=`<text x="${c+3}" y="${(c-rad(CUT[0])-3).toFixed(1)}">${CUT[0]}</text><text x="${c+3}" y="${(c-rad(CUT[1])-3).toFixed(1)}">${CUT[1]}</text>`;
 const cnt={};const dots={hot:"",warm:"",cold:"",research:"",out:""};
 DATA.forEach(r=>{const g=seg[r.sl||0],h1=hsh(r.key),h2=hsh(r.key+"~"),rim=r.band==="research"||r.band==="out";cnt[r.band]=(cnt[r.band]||0)+1;
  const ang=g.a0+(0.12+0.76*((h1%1009)/1009))*g.w,rr=rim?Ro*(0.93+0.06*((h2%997)/997)):rad((+r.total||0)+((h2%997)/997)*0.9);
  const sz=r.band==="hot"?3.2:r.band==="warm"?2.6:2;
  (dots[r.band]??=""),dots[r.band]+=`<circle data-k="${esc(r.key)}" class="f-${esc(r.band)}" cx="${(c+Math.cos(ang)*rr).toFixed(1)}" cy="${(c+Math.sin(ang)*rr).toFixed(1)}" r="${sz}"><title>${esc(r.company)}: ${esc(r.total)}, ${esc(r.band)}${CH.slice?" · "+esc(names[r.sl||0]):""}</title></circle>`});
 s+=["out","research","cold","warm","hot"].map(b=>dots[b]||"").join("");
 if(names.length>1)seg.forEach((g,i)=>{if(!g.w)return;const m=g.a0+g.w/2,x=c+Math.cos(m)*(Ro+16),y=c+Math.sin(m)*(Ro+16),an=Math.cos(m)>0.25?"start":Math.cos(m)<-0.25?"end":"middle";
  s+=`<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="${an}">${esc(names[i])}</text><text class="n" x="${x.toFixed(1)}" y="${(y+10).toFixed(1)}" text-anchor="${an}">${n[i]}</text>`});
 const rim=(cnt.research||0)+(cnt.out||0);
 return `<div class="chart"><h2>The list as a target<small>${DATA.length} accounts</small></h2><svg viewBox="-56 0 ${Z+112} ${Z}" role="img" aria-label="${esc(`A round target of ${DATA.length} accounts: ${cnt.hot||0} hot, ${cnt.warm||0} warm, ${cnt.cold||0} cold, and ${rim} research or out on the rim. A higher total sits closer to the center.${CH.slice?" The slices are by "+CH.slice.label+".":""}`)}">${s}</svg>`+
  `<ul class="leg"><li><span class="sw b-hot"></span><b>${cnt.hot||0}</b> hot</li><li><span class="sw b-warm"></span><b>${cnt.warm||0}</b> warm</li><li><span class="sw b-cold"></span><b>${cnt.cold||0}</b> cold</li><li><span class="sw b-out"></span><b>${rim}</b> research or out, on the rim</li></ul>`+
  `<p class="leg">Closer to the center means a higher total.${CH.slice?" Slices are by "+esc(CH.slice.label)+".":""} Click a dot to open its row.</p></div>`}
function bandsSvg(){
 const T=CH.top,N=Math.max(10,Math.min(50,Math.round(T))),bw=300/N,H=80,bins=[...Array(N)].map(()=>({hot:0,warm:0,cold:0}));let off=0;
 DATA.forEach(r=>{if(!(r.band in bins[0])){off++;return}const i=Math.min(N-1,Math.floor(Math.max(0,+r.total||0)/T*N));bins[i][r.band]++});
 let mx=1;bins.forEach(b=>{mx=Math.max(mx,b.hot+b.warm+b.cold)});let s="";
 bins.forEach((b,i)=>{let y=H;["cold","warm","hot"].forEach(k=>{if(!b[k])return;const h=H*b[k]/mx;y-=h;s+=`<rect class="f-${k}" x="${(i*bw+.5).toFixed(2)}" y="${y.toFixed(1)}" width="${Math.max(1,bw-1).toFixed(2)}" height="${h.toFixed(1)}" rx="1"><title>${b[k]} ${k} between ${f1(i*T/N)} and ${f1((i+1)*T/N)}</title></rect>`})});
 CUT.forEach(t=>{const x=Math.min(300,Math.max(0,t/T*300));s+=`<line class="cut" x1="${x}" x2="${x}" y1="0" y2="${H}"/><text x="${x}" y="${H+12}" text-anchor="middle">${t}</text>`});
 s+=`<text x="0" y="${H+12}">0</text><text x="300" y="${H+12}" text-anchor="end">${T}</text>`;
 const c={};DATA.forEach(r=>{c[r.band]=(c[r.band]||0)+1});
 return `<div class="chart"><h2>Totals by band<small>${DATA.length-off} scored</small></h2><svg viewBox="0 0 300 ${H+16}" role="img" aria-label="${esc(`A bar graph of totals from 0 to ${T}: ${c.hot||0} hot, ${c.warm||0} warm, ${c.cold||0} cold. Hot from ${CUT[0]}, warm from ${CUT[1]}.`)}">${s}</svg>`+
  `<ul class="leg"><li><span class="sw b-hot"></span><b>${c.hot||0}</b> hot, ${CUT[0]}+</li><li><span class="sw b-warm"></span><b>${c.warm||0}</b> warm, ${CUT[1]} to under ${CUT[0]}</li><li><span class="sw b-cold"></span><b>${c.cold||0}</b> cold</li></ul>`+
  `<p class="leg">${off?`${off} research and out rows are not on the graph. `:""}Each bar is one slice of the total; the dashed lines are the cut-offs.</p></div>`}
function charts(){const B=document.getElementById("charts");if(!CH||!B)return;B.innerHTML=(CH.kind!=="bands"?targetSvg():"")+(CH.kind!=="target"?bandsSvg():"")}
const chB=document.getElementById("charts");
if(chB)chB.addEventListener("click",e=>{const d=e.target.closest("circle[data-k]");if(!d)return;open=d.dataset.k;band=null;q="";document.getElementById("q").value="";render();
 const tr=[...document.querySelectorAll("tr.row")].find(t=>t.dataset.k===open);if(tr)tr.scrollIntoView({block:"center",behavior:"smooth"})});
const when=s=>{const d=new Date(s);if(!s||isNaN(d))return esc(s||"");return d.toLocaleString([],/T/.test(s)?{month:"short",day:"numeric",year:"numeric",hour:"numeric",minute:"2-digit"}:{month:"short",day:"numeric",year:"numeric",timeZone:"UTC"})};
function runCard(r,cls){const c=r.counts||{},tot=BORD.reduce((t,k)=>t+(+c[k]||0),0);
 return `<div class="run ${cls}"><h3>${esc(r.label)}<small>${when(r.at)}${r.agree!=null?" · agreed with the hand check "+esc(r.agree)+"%":""}</small></h3>`+
  `<div class="rbar">${tot?BORD.map(k=>c[k]?`<i class="b-${k}" style="width:${100*c[k]/tot}%" title="${k} ${c[k]}"></i>`:"").join(""):""}</div>`+
  `<div class="rc">${BORD.map(k=>`<span>${k} <b>${(+c[k]||0).toLocaleString()}</b></span>`).join("")}</div>${r.note?`<p>${esc(r.note)}</p>`:""}</div>`}
function history(){const H=document.getElementById("runs");if(!RUNS||!H)return;let h="";
 if(whatIf){const c={};DATA.forEach(r=>{c[r.band]=(c[r.band]||0)+1});h+=runCard({label:"What-if now (not saved)",counts:c,note:"The weights in the Try other weights panel. Back to model weights to return to the saved run."},"wi")}
 h+=RUNS.map((r,i)=>runCard(r,i===0?"cur":"")).join("");H.innerHTML=h}'''


def slice_spec(model, rows, col):
    """Which slice of the target each row sits in: (label, names, index per row), or (None, problem).
    A text column gives one slice per value (the eight most common, the rest as "other"); a number column is cut by the
    steps of the model's bands rule on that column. Blank or unknown cells go to "unknown"."""
    brief = model.get("brief") or {}
    ch = model.get("chart") or {}
    label = str((ch.get("slice_label") if ch.get("slice_by") == col else None) or (brief.get("fields") or {}).get(col) or col.replace("_", " "))
    rules = [r for p in model["parts"].values() for r in p["rules"] if r.get("column") == col]
    vals = [str(r.get(col, "")).strip() for r in rows]
    known = [v for v in vals if v and v.lower() not in ("unknown", "n/a", "none")]
    if not known:
        return None, f"column {col!r} is empty"
    def isnum(v):
        try:
            float(v.replace(",", ""))
            return True
        except ValueError:
            return False
    if all(isnum(v) for v in known):
        br = next((r for r in rules if r["type"] == "bands"), None)
        if not br:
            return None, f"{col!r} holds numbers; add a bands rule on it to the model, or slice by a text column"
        steps = sorted(br["steps"], key=lambda x: x.get("min", float("-inf")))
        def nice(x):
            x = float(x)
            return f"{int(x):,}" if x.is_integer() else f"{x:g}"
        names = [(f"{nice(st['min'])} to {nice(st['max'])}" if "max" in st else f"{nice(st['min'])}+") if "min" in st
                 else f"up to {nice(st['max'])}" for st in steps]
        idx = []
        for v in vals:
            i = None
            if v and isnum(v):
                x = float(v.replace(",", ""))
                i = next((k for k, st in enumerate(steps) if st.get("min", float("-inf")) <= x <= st.get("max", float("inf"))), None)
            idx.append(i)
        if any(i is None for i in idx):
            names.append("unknown")
            idx = [len(names) - 1 if i is None else i for i in idx]
        return (label, names, idx), None
    labels = {}
    for r in rules:
        labels.update(r.get("names") or {})
    labels.update((brief.get("value_labels") or {}).get(col) or {})
    from collections import Counter
    top = [v for v, _ in Counter(known).most_common(8)]
    names = [str(labels.get(v, v.replace("_", " "))) for v in top]
    if any(v and v not in top and v in known for v in vals):
        names.append("other")
    if any(not v or v not in known for v in vals):
        names.append("unknown")
    idx = [top.index(v) if v in top else names.index("other") if v in known else names.index("unknown") for v in vals]
    return (label, names, idx), None


def rule_top(r):
    """The most points a rule can give; 0 for a rule that can only take points away."""
    t = r["type"]
    if t == "map":
        return max(list(r["points"].values()) + [r.get("default", 0), 0])
    if t == "flag":
        return max(r["points"], 0)
    if t in ("bands", "ratio"):
        return max([s["points"] for s in r["steps"]] + [0])
    if t == "count_of":
        return max(min(r["each"] * len(r["any"]), r.get("max", 99)), 0)
    return 0


def rule_points(r):
    """[where, points] for every positive value of a rule: what a slider scales, named so a person can find it."""
    t = r["type"]
    if t == "map":
        out = [[f'"{k}"', v] for k, v in r["points"].items() if v > 0]
        return out + ([["default", r["default"]]] if r.get("default", 0) > 0 else [])
    if t == "flag":
        return [["points", r["points"]]]
    if t in ("bands", "ratio"):
        return [[f"step {s.get('min', '')}..{s.get('max', '')}", s["points"]] for s in r["steps"] if s["points"] > 0]
    if t == "count_of":
        return [["each", r["each"]], ["max", r.get("max", 99)]]
    return []


def rule_low(r):
    """The fewest points a rule can give (negative for a penalty)."""
    t = r["type"]
    if t == "map":
        return min(list(r["points"].values()) + [r.get("default", 0), 0])
    if t == "flag":
        return min(r["points"], 0)
    if t in ("bands", "ratio"):
        return min([s["points"] for s in r["steps"]] + [0])
    if t == "count_of":
        return min(r["each"], 0)
    return 0


def weights_data(model, rows, p, as_of, store_key):
    """Per-rule points for every scored row, for the what-if panel. Returns ((spec, per_row), None) or (None, problem).
    The panel is only built when the model reproduces every part, total, band and confidence on the file, so it never
    shows numbers that disagree with the table."""
    parts, key = list(model["parts"]), model.get("key", "domain")
    spec = {"parts": [], "bands": model["bands"], "store": store_key}
    for k in parts:
        rules = model["parts"][k]["rules"]
        sl = [{"id": f"{k}.{i}", "label": r.get("label", r.get("column", "")), "d": rule_top(r),
               "pts": rule_points(r), "neg": rule_low(r) < 0}
              for i, r in enumerate(rules) if rule_top(r) > 0]
        fixed = any(rule_low(r) < 0 for r in rules)
        spec["parts"].append({"k": k, "max": model["parts"][k]["max"], "rules": sl, "fixed": fixed})
    per_row, bad = [], []
    for r in rows:
        day = as_of or parse_date(r.get(p + "scored_on")) or dt.date.today()
        s_row = score_row(r, model, day)
        for col, have in (("total", s_row["total"]), ("band", s_row["band"]), ("confidence", s_row["confidence"])):
            want = r.get(p + col, "")
            same = (abs(float(want or 0) - float(have)) <= 0.05) if col == "total" else str(want) == str(have)
            if not same:
                bad.append(f"{r.get(key)} {col}: file {want!r}, model {have!r}")
        if s_row["band"] == "out":
            per_row.append(None)
            continue
        wt = {}
        for k in parts:
            s, lines, fixed = model["parts"][k], [], 0.0
            for i, rule in enumerate(s["rules"]):
                got = apply_rule(r, rule, day)[0]
                if got > 0 and rule_top(rule) > 0:
                    lines.append([f"{k}.{i}", got])
                else:
                    fixed += got  # penalties stay at the model's value
            have = round(max(0.0, min(fixed + sum(v for _, v in lines), s["max"])), 1)
            want = r.get(p + k, "")
            try:
                ok = abs(float(want) - have) <= 0.05
            except ValueError:
                ok = False
            if not ok:
                bad.append(f"{r.get(key)} {k}: file {want!r}, model {have}")
            wt[k] = {"f": round(fixed, 2), "l": lines}
        per_row.append(wt)
    if bad:
        return None, f"{len(bad)} value(s) differ, first: {bad[0]}"
    return (spec, per_row), None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True); ap.add_argument("--file", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--evidence"); ap.add_argument("--title", default="Ranked accounts")
    ap.add_argument("--theme", help="theme.json from brand_theme.py; leave out for the built-in look")
    ap.add_argument("--as-of", help="the date score.py used for recency (its --as-of); default: each row's scored_on")
    ap.add_argument("--no-weights", action="store_true", help="leave out the Try other weights panel")
    ap.add_argument("--chart", choices=["target", "bands", "both", "none"], default="none",
                    help="a picture of the whole list: a round target, a bar graph of totals by band, both, or none")
    ap.add_argument("--slice-by", help="the column for the target's slices; default: the model's chart.slice_by")
    ap.add_argument("--runs", help="the score history log_run.py writes (runs.jsonl)")
    ap.add_argument("--graph", action="store_true", help="a scoring graph at the top: each part's rules feed the score, the score feeds the bands")
    a = ap.parse_args()
    model = json.loads(Path(a.model).read_text(encoding="utf-8-sig"))
    theme = json.loads(Path(a.theme).read_text(encoding="utf-8-sig")) if a.theme else None
    key, parts = model.get("key", "domain"), list(model["parts"])
    rows, cols = read(a.file)
    sets = sorted({int(m.group(1)) for c in cols if (m := re.match(r"S(\d+)-total$", c))})
    if not sets:
        sys.exit("no scored set on the file; run score.py --write first")
    p = f"S{sets[-1]}-"
    ev, sig_spec = {}, None  # sig_spec: the model's plain words for "All signals"; None leaves the section out
    if a.evidence:
        for e in csv.DictReader(open(a.evidence, newline="", encoding="utf-8-sig")):
            ev.setdefault(e[key], []).append(e)
        brief = model.get("brief") or {}
        sig_spec = {"fields": brief.get("fields") or {}, "values": brief.get("value_labels") or {}}
    order = {b: i for i, (b, _) in enumerate(BANDS)}
    data = []
    for r in rows:
        data.append({"key": r[key], "company": r.get("company", r[key]), "band": r.get(p + "band", ""),
                     "total": r.get(p + "total", ""), "confidence": r.get(p + "confidence", ""),
                     "parts": {x: r.get(p + x, "") for x in parts}, "why": r.get(p + "why", ""),
                     "brief": r.get("brief", ""), "owner": r.get("owner", ""), "champion": r.get("champion", ""),
                     "owner_basis": r.get("owner_basis", ""), "evidence": ev.get(r[key], [])})
    ch_spec, ch_note = None, "none"
    if a.chart != "none":
        ch_spec = {"kind": a.chart, "top": sum(model["parts"][x]["max"] for x in parts), "slice": None}
        ch_note = a.chart
        col = a.slice_by or (model.get("chart") or {}).get("slice_by")
        if a.chart != "bands" and col:
            got, problem = slice_spec(model, rows, col)
            if got:
                ch_spec["slice"] = {"label": got[0], "names": got[1]}
                for d, i in zip(data, got[2]):
                    d["sl"] = i
                ch_note += f", sliced by {col}"
            else:
                ch_note += f", no slices ({problem})"
    runs = None
    if a.runs:
        runs = [json.loads(line) for line in open(a.runs, encoding="utf-8-sig") if line.strip()]
        runs = [r for _, r in sorted(enumerate(runs), key=lambda x: (str(x[1].get("at", "")), x[0]), reverse=True)]
    wt_spec, note = None, "left out (--no-weights)"
    if not a.no_weights:
        as_of = dt.date.fromisoformat(a.as_of) if a.as_of else None
        slug = re.sub(r"[^a-z0-9]+", "-", a.title.lower()).strip("-")[:60]
        sig = json.dumps([model.get("name", ""), {k: [r.get("label", r.get("column", "")) for r in v["rules"]]
                                                     for k, v in model["parts"].items()}], sort_keys=True)
        store = f"tam-weights:{slug}:{hashlib.sha1(sig.encode()).hexdigest()[:10]}"  # a model edit starts a fresh set
        got, problem = weights_data(model, rows, p, as_of, store)
        if got:
            wt_spec, per_row = got
            for d, w in zip(data, per_row):
                d["wt"] = w
            note = "on"
        else:
            note = f"left out, because the model does not reproduce the scores on the file ({problem}); rescore, or pass the --as-of the scoring run used"
    gr_spec = None
    if a.graph:  # the same rule ids as the what-if panel, so both move the same weights
        gr_spec = {"top": sum(model["parts"][x]["max"] for x in parts), "bands": model["bands"],
                   "parts": [{"k": k, "max": model["parts"][k]["max"], "q": model["parts"][k].get("question", ""),
                              "rules": [{"id": f"{k}.{i}", "label": r.get("label", r.get("column", "")), "d": rule_top(r)}
                                        for i, r in enumerate(model["parts"][k]["rules"]) if rule_top(r) > 0]} for k in parts]}
    data.sort(key=lambda d: (order.get(d["band"], 9), -float(d["total"] or 0)))
    b = model["bands"]
    legend = ("<table><tr><th>Band</th><th>Rule</th><th>What happens</th></tr>"
              f"<tr><td><span class='chip hot'>hot</span></td><td>total {b['hot']} or more, medium or high confidence</td><td>personal outreach now</td></tr>"
              f"<tr><td><span class='chip warm'>warm</span></td><td>{b['warm']} to below {b['hot']}, medium or high confidence</td><td>after hot is done</td></tr>"
              f"<tr><td><span class='chip cold'>cold</span></td><td>below {b['warm']}, medium or high confidence</td><td>nurture only</td></tr>"
              "<tr><td><span class='chip research'>research</span></td><td>low confidence: no page read yet, or too little data</td><td>not handed over until a page is read</td></tr>"
              "<tr><td><span class='chip out'>out</span></td><td>disqualified (anti-ICP, customer, partner, competitor)</td><td>kept so nobody researches it again</td></tr></table>"
              "<p>Each part has a maximum: " + ", ".join(f"{x} {model['parts'][x]['max']}" for x in parts) +
              ". Fit and prize come from what the company is; the other parts only rank within that. Click any row for the brief and the receipt behind every point" + (", and All signals: every fact found on a public page, with its source" if sig_spec else "") + ".</p>")
    sub = f"{len(rows):,} accounts, scored by {model.get('name', 'the model')}"
    foot = "Built from public sources. Every point has a receipt; click a row to see it."
    if theme and theme.get("client"):
        sub = f"Prepared for {theme['client']}. " + sub
        foot += f" Colors and type follow {theme['client']}'s website" + (f", read {theme['read_on']}." if theme.get("read_on") else ".")
    out = PAGE
    for k, v in theme_css(theme).items():
        out = out.replace(k, v)
    out = (out.replace("__TITLE__", html.escape(a.title))
           .replace("__SUB__", html.escape(sub)).replace("__FOOT__", html.escape(foot))
           .replace("__PARTHEADS__", "".join(f'<th class="n">{html.escape(x.capitalize())}</th>' for x in parts))
           .replace("__LEGEND__", legend)
           .replace("__BANDS__", json.dumps(BANDS))
           .replace("__PARTS__", json.dumps(parts))
           .replace("__CHARTS__", '<section class="charts" id="charts" aria-label="Charts of the whole list"></section>' if ch_spec else "")
           .replace("__HISTORY__", '<div class="sbar"><span><b>Score history</b>every run of the model, newest first</span></div><section class="runs" id="runs" aria-label="Score history"></section>' if runs else "")
           .replace("__CHJS__", CHJS)
           .replace("__GRJS__", GRJS)
           .replace("__GRAPH__", '<section class="graph" id="graph" aria-label="Scoring graph: how the parts add up to the score and the bands"></section>' if gr_spec else "")
           .replace("__MAINCLS__", ' class="wide"' if gr_spec else "")
           .replace("__GR__", json.dumps(gr_spec, ensure_ascii=False).replace("</", "<\\/"))
           .replace("__CH__", json.dumps(ch_spec, ensure_ascii=False).replace("</", "<\\/"))
           .replace("__RUNS__", json.dumps(runs, ensure_ascii=False).replace("</", "<\\/"))
           .replace("__CUT__", json.dumps([model["bands"]["hot"], model["bands"]["warm"]]))
           .replace("__PANEL__", PANEL if wt_spec else "")
           .replace("__WTJS__", WTJS if wt_spec else "")
           .replace("__WT__", json.dumps(wt_spec).replace("</", "<\\/"))
           .replace("__SIG__", json.dumps(sig_spec, ensure_ascii=False).replace("</", "<\\/"))
           .replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    Path(a.out).write_text(out, encoding="utf-8")
    print(f"wrote {a.out} ({len(data)} accounts, {('theme for ' + str(theme.get('client') or theme.get('name') or 'a custom look')) if theme else 'built-in look'}; "
          f"weights panel {note}; chart {ch_note}; score history {len(runs) if runs else 'off'}; scoring graph {'on' if gr_spec else 'off'})")


if __name__ == "__main__":
    main()
