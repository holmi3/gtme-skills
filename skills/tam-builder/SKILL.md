---
name: tam-builder
description: Build a scored, ranked TAM (total addressable market) account list for a client company from public signals, end to end - learn the client from their website into a context layer, define the ICP and exclusions, build the account universe, read public pages and keep only quotes that check out, score with a deterministic formula, tune it on a known test set, write a brief and likely owner per top account, and build a ranked page designed for that client from its own live website. Use when asked to build a TAM, a target account list, an ICP-scored account list, account tiers for sales, or "which accounts should we go after first and why".
---

# TAM builder

A TAM is not a list of logos. It is a ranked list where every account says why it ranks, who likely owns the decision, and what is still unknown, built so a rep trusts it and a RevOps lead can change a weight and rerun it in seconds.

This skill runs the whole flow, from a client's homepage to a ranked page designed for that client, in nine stages with a human checkpoint after stages 1, 4, 7 and 8. It builds a context layer from `context-layer-template/`, reuses the scoring approach of `skills/scored-lead-model/` and the tuning loop of `skills/score-tuning/`, and ships the scripts to run it (`scripts/` and `page/`; Python 3 standard library, plus Node with Playwright to study a site and test a page). A complete worked example on invented data is in `example/` (`bash example/run_example.sh`).

```
client website --> 0 context layer + theme --> 1 ICP and model --> 2 universe --> 3 pages, extraction, quote check
  --> 4 score and tune --> 5 briefs and owner --> 6 working page, then the page you show --> 7 hand check --> 8 export
```

## Ground rules (every stage)
- **Public sources, plus the data platforms the owner said yes to** (see Setup), or an approved internal source the owner names. Read politely: robots.txt, a pause between requests, a few pages per company, never behind a login. Every fact gets `[source: <url>, read YYYY-MM-DD]` (or `[source: <platform>, <query or column>, pulled YYYY-MM-DD]` for a platform value) in an evidence file. Passive reads: no logins, no probing, no form submissions.
- **Accounts before contacts.** This skill builds and scores companies. People's names, emails and profile URLs never go into the list, the repo or the page; a later, separate step finds contacts in a CRM or a private sheet.
- **Never invent.** A missing value is `unknown`. "Not found after reading <page>" is a finding; "not checked" is not, and never appears in a brief.
- **A model reads, a script counts.** LLMs turn pages into closed-list values with a quote and a confidence. `scripts/score.py` turns values into points from a JSON model. Nobody types a score.
- **Spend is approved.** Before any paid enrichment or model run at scale: run 10 rows, show the cost and the output, then ask. Test "missing data" on value columns, never on URL or ID columns.
- **Nothing sends, nothing syncs** to a CRM without the owner's explicit go.

## Setup: which data platforms do you have?
Before stage 0, ask the owner y or n for each common data platform (Clay, Sumble, Apollo, Exa, Apify, a CRM export, and anything else they name), using the question in `references/data-platforms.md`. Stage 0 writes the answers to `<client>-context/research/platforms.md` right after it copies the template (`references/context-from-website.md`, step 1). Test each `y` with one small call. Stages 2 and 3 use a platform only when it is `y`; for every `n` they use the free fallback in that file, so the build never stops for a missing tool. A `y` is not approval to spend: paid runs still start with 10 rows and a cost.

## Stage 0: learn the client from their website
Follow `references/context-from-website.md`:
1. `python scripts/fetch_pages.py --domain <client-domain> --preset client --out <client>-context/research/pages` saves the client's homepage, pricing, customers, product, integrations, trust, about and careers pages as text (robots.txt obeyed, a pause between requests, nothing behind a login). Pages a script cannot read are read with a browser tool and registered with `--import-text`.
2. Run `scripts/theme_probe.js` on the homepage in a browser tool, save the JSON, and `python scripts/brand_theme.py --probe homepage_probe.json --client "<Client>" --out theme.json` for the working page (`references/client-theme.md`). For the page you show, run `node page/study_site.js https://<client-domain> <folder>/study` and look at every screenshot (`references/bespoke-page.md`).
3. Draft the context layer files (company, positioning, personas, ICP, signals, competitors, suppression) from the saved pages, every line tagged with its source page or `[assumption]`, and every assumption a `QUESTIONS.md` line.
4. Show the client the draft on one screen, then run the template's bootstrap interview, each question opening with the drafted answer and its source.

## Stage 1: ICP, offer and exclusions (checkpoint)
Start from the stage 0 context layer (`context/icp.md`, `positioning.md`, `personas.md`, `signals.md`, `suppression.md`) and interview the owner one question at a time on what the pages could not say. Settle:
- the offer and point of difference, before any list
- segments, with the one public signal that defines each, and which segment goes first
- size tiers (primary, confirm-floor, above-ceiling, under-floor) and territory
- anti-ICP and suppression: the company itself, customers (by motion), partners, competitors and builders, under the size floor, regions out of scope
- closed lists for every column an agent will fill (industry, work mode, tool in use)
- the score parts and their maxima, four or five, picked for the leader who will use the list (how: "Picking the points" in `references/ranked-sample.md`; a starting point is fit 40, prize 25, awareness 15, timing 20), and the band cut-offs, set from the team's weekly capacity

Write `scoring_model.md` (spec in words) and `model.json` (the same thing as data, format in `references/model-format.md`). **Stop for approval.**

## Stage 2: universe
Build one file, `accounts.csv`, one row per root domain (lower case, no `www`). Use the platforms marked `y` in `platforms.md` and the free fallbacks for the rest (`references/data-platforms.md`). Sources, cheapest first: job-post and technology searches per segment, company search by firmographics, lookalikes of the best known accounts (round two, not round one), public customer and partner pages. Details in `references/universe.md`.
- Keep a `list_source` column (which search or list each row came from) and `segments_all` (every segment it appeared in).
- Dedupe by domain; fold subsidiaries and product domains into the parent only when the product is sold by the parent.
- Move competitors and builders into `competitors.csv` and out-of-territory rows into their own file. Disqualify, never delete, everything else: a disqualified row keeps `exclusion_reason` so nobody researches it again.
- Record the count per source and per segment in `research/YYYY-MM-DD-universe.md`.

## Stage 3: pages, extraction and the quote check
Fill the columns the model reads. Prefer a column a `y` platform already returns over a page read, and a page read over a model guess; with no platform, every column comes from saved pages. For page reads:
1. **Read.** `python scripts/fetch_pages.py --domains accounts.csv --preset account --out pages --limit 10` first; look at `pages/index.csv` and a few saved files, then run the rest (hot and warm candidates first if the list is large). It obeys robots.txt, waits between requests, saves text only, and follows each homepage's own link to careers. Blocked or JavaScript-drawn pages: read them with a browser tool and register them with `--import-text`.
2. **Extract.** Writers (people, or model subagents in shards of about 50 domains) use `references/page-extraction-prompt.md`: one line per fact with a closed-list value, a word-for-word quote, the page URL and a confidence. Nothing else.
3. **Check and apply.** `python scripts/apply_evidence.py --model model.json --extractions extractions.jsonl --pages pages --accounts accounts.csv --evidence-out evidence.csv --report evidence_check.csv` keeps a line only if its quote is on the saved page, its value is on the closed list and its number is in its quote. It fills blank cells, reports conflicts with values already on the list for a person to settle, writes the kept lines to `evidence.csv`, and sets the model's read column (`page_read`) on every domain with a saved page; confidence depends on it. Run with `--dry-run` first.
4. **Coverage.** Report filled share per column: a signal empty on most rows is tracked, not scored, until coverage improves. "Not found after reading <page>" (`none_found` with a `[checked]` note) is a finding; a page never read is not.

## Stage 4: score and tune (checkpoint)
1. Pick a test set before scoring: 5 strong (real customers or obvious fits), 5 decent, 5 bad, as `test_group` on copies of those rows in `test_set.csv`.
2. `python scripts/score.py --model model.json --file test_set.csv --write` (baseline set S1), then `--groups`.
3. Follow `skills/score-tuning/SKILL.md`: judge every row against the rubric with a fact, name the cause (weight, input or test group), change one thing, rerun with `--next`, log it. Stop when strong > decent > bad with a gap of at least 5, or after three changes with the blocker written down.
4. Roll out: `python scripts/score.py --model model.json --file accounts.csv --write`. The main file carries one set only, the accepted model.
5. Log the run: `python scripts/log_run.py --model model.json --file accounts.csv --runs runs.jsonl --label "v2, size ceiling added" --note "<what changed, why, and what it did>"`. It counts the bands the model gives the whole list and appends one line to the score history. Log every model or data change from here on (a tuning step rolled out, a data refresh, a hand-check fix), with a plain note a rep can read.

Show the owner the iteration log, the band counts and the top 25. **Stop for approval.**

## Stage 5: briefs and likely owner
For hot and warm rows only:
1. `python scripts/brief_facts.py --model model.json --file accounts.csv --evidence evidence.csv --out facts.jsonl` builds one fact pack per row: what the company is, the reasons it ranks (strongest first, points removed), signals, the likely owner from the model's first-match `owner_rules`, and what is unknown.
2. Writers (people, or model subagents in shards of about 150 rows) write one paragraph per pack from the pack alone, using `references/brief-writer-prompt.md`.
3. `python scripts/check_briefs.py --model model.json --facts facts.jsonl --briefs briefs.csv` fails any brief with a number not in its pack, score language, internal wording, a dash, a link, a missing owner title, the wrong length, or a duplicate. Fix and rerun until it passes, then add `--apply accounts.csv`.
4. The same writers fill two more columns for the page you show: `why_line`, one plain line on the best reason to call now, and `why_seller`, why that matters to the client. Every row on that page needs a `why_line`, the ones without a brief too.

The owner is a title, never a person, and every owner basis that rests on judgment ends `[assumption]`.

## Stage 6: two pages
The **working page** is for tuning and for working the full list. The **page you show** is for anyone at the client or a prospect, and it is the default whenever someone outside the build will open it.

### 6a. The working page
`python scripts/render_page.py --model model.json --file accounts.csv --evidence evidence.csv --out ranked.html --title "..." --theme theme.json --as-of <the date score.py used>`

One self-contained file: band tiles that filter, search, the ranked table, and per account the brief, the owner, a receipt for every point and "All signals" (every line in `evidence.csv` with its confidence, date, quote and link, then what was checked with nothing found and what is unknown). It reads data only and never changes a score. Field and value names use the plain words in the model's `brief.fields` and `brief.value_labels`. Compare it with the client's homepage before anyone uses it (`references/client-theme.md`).

- **Try other weights.** A closed panel with a slider per rule and the band cut-offs. It re-scores in the browser and lists the model.json edits that give the same ranking; the ones the owner wants go into the model and back through stage 4. It appears only when the model reproduces every part, total, band and confidence on the file, so pass the same `--as-of` as the scoring run (`--no-weights` leaves it out).
- **Chart.** Ask the owner which one they want and pass `--chart`. `target`: every account is a dot, a higher total sits closer to the center, the rings are the cut-offs and the slices are one column (`--slice-by`, or `chart.slice_by` in the model). `bands`: a bar graph of totals with the cut-offs as dashed lines, good for setting them. `both`, or `none` (the default).
- **Scoring graph.** `--graph` draws the model at the top: a card per part with its question, points and sliders, wired into a Score card and a Bands card. Best on a few hundred accounts or more.
- **Score history.** `--runs runs.jsonl` lists every run of the model, newest first, with its band counts and note. After the stage 7 hand check, log the next run with `--agree <percent marked right band>`.

For an internal list, `--theme themes/canvas.json` gives a built-in look. `demos/binwright/` shows the whole set on 1,800 invented distributors.

### 6b. The page you show
Follow `references/bespoke-page.md` and use the kit in `page/`. The kit holds the working parts (scoring, cut-offs, points bar, filters, list, open rows, CSV) and no look at all, so each client gets a design of its own:
1. Look at the stage 0 study of the client's live site again: every screenshot, then `study.json`. If it is more than a few weeks old, run it again.
2. Write the five notes in `design.json` before any code: palette, type, signature detail, the big picture and why it fits this client, and the headline finding.
3. `python page/from_tam.py --model model.json --file accounts.csv --evidence evidence.csv --page <folder>/page.json --out <folder>/data.json`
4. Design it: `words.json`, `screen.html`, `look.css`, `look.js` (`page/README.md` is the contract). Draw the big picture two ways, toward a center like a target and outward, and keep the one that looks better and reads faster. If the person asks for height or a line, draw that one instead; `references/bespoke-page.md` says when else to try them.
5. `python page/build.py <folder> --out <folder>/page.html`, then `node page/tests.js` and `node page/finish.js` until both pass, then `node page/shots.js` and look at every size.
6. A reviewer who did not build it sees the page, the client's site and your best earlier page side by side. Is it as good as the best one? Does it look like this client and not like the earlier page? Either "no" goes back. A second reviewer reads every `why_line` and `why_seller` against `evidence.csv` and lists each claim the quotes don't make.

Never reuse an earlier page's look or picture in new colors. `demos/dispatchly/`, `demos/tracewick/` and `sample/example/` each hold an invented client's website next to the page made from it.

Both pages are for that client. Do not publish one that imitates a company to anyone else, and leave the logo out unless the client provides it.

## Stage 7: hand check (checkpoint)
Follow `references/hand-check.md`: a fixed-seed sample of 25 hot accounts, one claim and its link per account, checked by a person. Record good, stale (a closed job post), wrong. Fix the input or the rule behind each wrong row, rerun stages 4 to 6, and note the result in the research log. **Stop for the owner's sign-off.** Do not quote an accuracy number before a hand check.

## Stage 8: export and handoff (checkpoint)
- `accounts.csv` sorted by band then total, with a short data dictionary (`README.md` next to it) and the page.
- A one-paragraph summary: universe size, band counts, what the score rests on, what it does not know, the date it was built and when it goes stale.
- Ask the owner before anything leaves the folder: emailing it, sharing a link, or a CRM import. Contacts are a separate, later step.

## Ranked sample (a short list for outreach or a first meeting)
When the ask is a small list for one seller to show in a message or a first call, not a full build, follow `references/ranked-sample.md` and use the kit in `sample/`. It infers the seller's profile from its own pages (and says so: never "your ICP"), scores four or five points picked for that seller's sales leader (company size and the best dated event are always two), puts accounts with no public size in their own "Size not found" group, tests the score on the customers the seller names (`sample/customer_test.py`), and makes one tested page in a design made for that seller (`references/bespoke-page.md`). `sample/rank_sample.py` turns each review lesson into a check: a row with no openable source, a size with no public link or date, a unit event scored with the parent's size, or last year's event scored as this year's is moved to `excluded` with the reason, and the build stops if a switch play or a unit row would sit in the top five. `sample/example/` runs it on an invented seller, with that seller's website next to the page.

## Refreshing
Rerunning is cheap by design: change a weight and rerun stage 4 onward. Re-pull the fluid signals (timing) on a schedule; fit and prize change rarely. After a refresh, rebuild the page you show from new `data.json`; the design stays, and the counts in its words update themselves. Any change to the model goes through the iteration log, never a hand edit to a score column.

## Files
| Path | What |
|---|---|
| `scripts/fetch_pages.py` | polite public-page reader: presets for the client and for accounts, robots.txt, saved text plus an index, `--import-text` for browser reads |
| `scripts/apply_evidence.py` | checks every extracted fact against its saved page and the closed lists, fills the list, reports conflicts |
| `scripts/theme_probe.js` | page JavaScript that reads a homepage's computed colors, fonts and main button |
| `scripts/brand_theme.py` | probe in, `theme.json` out: light and dark tokens, contrast checked and fixed, review notes |
| `scripts/score.py` | the scorer: JSON model in, S<n>- column sets out, `--next`, `--groups`, `--test`, `--check` |
| `scripts/brief_facts.py` | fact packs and likely owner for hot and warm rows |
| `scripts/check_briefs.py` | holds every brief to its pack; `--apply` writes briefs onto the list |
| `scripts/render_page.py` | the working page, with `--theme` for the client's look, an "All signals" section per account built from `--evidence`, a what-if weights panel, `--chart target|bands|both`, a scoring graph from `--graph` and a score history from `--runs` |
| `scripts/log_run.py` | appends one run (label, time, band counts, plain note) to the score history `runs.jsonl` |
| `page/` | the kit for the page you show: `study_site.js` (look at a live site), `from_tam.py` and `from_sample.py` (data in), `build.py`, `tests.js`, `finish.js` (what still looks like a draft), `shots.js`, `get_fonts.py`, and `engine.js` (the working parts). Contract in `page/README.md` |
| `themes/canvas.json` | a built-in look for working pages that are not for a client |
| `references/context-from-website.md` | stage 0: the context layer and theme from the client's website |
| `references/page-extraction-prompt.md` | the prompt that turns saved pages into checked facts |
| `references/bespoke-page.md` | the page you show: the bar, the steps and how to find the big picture |
| `references/client-theme.md` | the working page in the client's colors |
| `references/model-format.md` | the model JSON: parts, rule types, disqualify, confidence, bands, owner rules, brief settings |
| `references/data-platforms.md` | the y/n question for data platforms, what each is used for and its free fallback |
| `references/universe.md` | building and cleaning the universe |
| `references/brief-writer-prompt.md` | the prompt for brief writers |
| `references/hand-check.md` | the hand check procedure |
| `references/ranked-sample.md` | the ranked sample: steps, and the rules each review lesson became |
| `sample/` | the ranked sample: `check_rows.py` (rows against their saved pages), `rank_sample.py` (score, order, checks), `customer_test.py` (does the score put the seller's own customers on top), `fetch_icons.py`, `make_sample.py` (all steps in one command) and `example/` (Cordlark, an invented seller with its website, design and page) |
| `example/` | the whole flow on invented data |
| `demos/` | `dispatchly/` and `tracewick/`: an invented client's website, the design made from it and the page you show. `binwright/`: the working page on 1,800 accounts, with the scoring graph, both charts and a score history |

## Credits
The TAM method (breadth list first, formula scoring, readable bands for sales, hand check before any accuracy number) was learned in Jared Waxman's GTM Engineer School.
