# Page kit: one engine, a new design for every company

The engine holds the working parts: scoring, cut-offs, the points bar, filters, the list, open rows, the CSV and the hover card. It has no color, font or layout, so a page can't come out looking like the last one. You write the look for each company, after studying its live site. The method and the bar are in [`../references/bespoke-page.md`](../references/bespoke-page.md); this file is the contract between the two sides.

| File | What it does |
|---|---|
| `study_site.js` | screenshots a homepage on desktop and phone, and lists its colors, fonts, corners, borders, buttons and drawing methods |
| `get_fonts.py` | fetches an open font and its license from npm |
| `from_sample.py`, `from_tam.py` | turn a ranked sample or a full scored list into `data.json` |
| `build.py` | joins the engine with one company folder into a single file; stops when the page would miss the bar |
| `tests.js` | checks the built page against its data at five widths |
| `finish.js` | finds what still looks like a draft: a small or low picture, cut-off names, half-empty cards, tier numbers off their rail |
| `shots.js` | screenshots for the design check, with a side-by-side sheet |
| `engine.js`, `base.css` | the working parts, and the few structural styles they need |

```
node page/study_site.js https://<company> <folder>/study
python3 page/get_fonts.py <folder> "Work Sans" 400 600
python3 page/build.py <folder> --out <folder>/page.html
node page/tests.js <folder>/page.html
node page/finish.js <folder>/page.html
node page/shots.js <folder>/page.html <folder>/shots --beside <folder>/study/desktop-1.png
```
Python 3.8+ (standard library) and Node with Playwright. To install Playwright once in a separate tools folder (without adding dependencies to this repo):

```bash
mkdir -p ~/.tam-tools && npm --prefix ~/.tam-tools install playwright && ~/.tam-tools/node_modules/.bin/playwright install chromium
export NODE_PATH=~/.tam-tools/node_modules
```

## A company folder

| File | Holds |
|---|---|
| `data.json` | written by `from_sample.py` or `from_tam.py`; never edited by hand |
| `design.json` | `site`, `studied_on`, `built_by`, `title`, `fonts` (`family`, `weight`, `style`, `file` in `fonts/`), and `note`: one line each for `palette`, `type`, `signature`, `picture`, `finding` |
| `words.json` | every sentence on the page, HTML allowed. Needs `headline`, `byline`, `method`. Counts are written `{n:all}`, `{n:tag=leader,merger}`, `{n:held=nosize}`, `{n:facet.size=10,000+}` and filled from the data; `;` joins conditions. With a customer test in the data, `{test:share}`, `{test:others_from}`, `{test:left_out}` and `{test:table}` have to appear; `build.py` asks for more when something was left out or changed, and lists every key |
| `look.css` | the whole look, including `--tag-<key>`, `--tier-<key>` and `--part-<key>` colors on `:root`. `url(art/x.jpg)` is embedded |
| `screen.html` | the page's own layout, with the mounts below |
| `look.js` | the big picture, and any row, open row, chip or hover card template this design changes |

A scoring point's line in `receipt` is `{text, url, quote, note}`: the open row shows the finding, links it, and puts the quote and its source under it. The points bar and the row bars take three to six points; with four or more, use short labels and a small handle, so that every weight can be read without dragging.

## Mounts in `screen.html`
`data-word="<key>"` shows a sentence. `data-tam="..."` puts a working part in that element: `tiers` (counts that filter), `tags` (event legend that filters), `picture`, `cuts` (score graph with a handle per cut-off), `reset-cuts`, `points` (what earns the 100, with dividers), `reset-points`, `filters`, `search` (an `<input>`), `clear`, `count`, `rows`, `csv` (a `<button>`). Put `data-sticky` on a header that sticks.

## Classes the engine writes
- Tiers `.tier > .n .t .r`, legend `.chip > .dot .t .n`; pressed ones have `aria-pressed="true"`. `--c` is always that item's color.
- Score graph `.bins > .bin > .block(.off)`, `.rail > .seg, .cut`. Give `.bins` a height, `.rail` and `.seg` a height, `.cut` a size and a position on the rail.
- Points bar `.pt(.thin) > .t b`, `.grip`. Give the bar a height; `.thin` is a part too narrow for its label. `.slim` is one too narrow for its number, so the number sits above the bar: give `.pt.slim b` a color that reads there.
- Filters `.pop(.on) > .open, .menu > label`.
- List `.group > .head > .dot .t small .chev`, then `.item(.on) > .row > .rank .icon .who(.name .badge .sub) .reason(.tag .line) .fact .score(b .bar .track) .plus`. `.row` is a grid and has no columns until you set them.
- A held group (no score) with `matters` in `data.json` uses that text as the heading over its next step, and shows no time line.
- Open row `.detail > .quote, .explain > .matters .parts(.part) .when(.year > .axis .fade .mark .m) .note .more`.
- Hover card `.tip > .top(.name .n) p dl`, CSV `dialog.csv`, buttons `.btn(.quiet)`, `.next`, `.empty`.

These names are the engine's. In your own markup avoid `.top`, `.bar`, `.mark`, `.row`, `.tag` and `.note`, or your styles will land on its parts.

## The big picture in `look.js`
Draw it two ways, toward a center and outward, then pick ([how](../references/bespoke-page.md#try-it-both-ways-then-pick)). If the person asks for height or a line, draw that one instead ([when else to try them](../references/bespoke-page.md#two-more-options-height-and-a-line)).
```js
TAM.picture({
  label: 'Street map. Each house is one account ...',      // read aloud in place of the drawing
  ms: 1200, live: false,                                   // length of the opening; live: true keeps drawing while it is on screen
  layout({w, h, small, accounts}) {},                      // place every account; called on load and on resize
  draw(c, {t, time, hot, match, cut, share, filtering, small, w, h, accounts}) {},  // c is a 2D context at screen scale; t runs 0 to 1
  at(a) { return {x, y}; },                                // where an account's mark is now
  hit(x, y) { return null; },                              // the account under the pointer
});
```
Every account is one mark, filtered-out marks stay visible but step back, and score and tier must show in the drawing, so read `a.total` and `a.tier` in `draw`, not in `layout`. With `dom: true`, `draw` gets a `<div>` for SVG or HTML instead. Helpers: `TAM.css('--tag-x')`, `TAM.tagOf(key)`, `TAM.tierOf(key)`, `TAM.templates`.
