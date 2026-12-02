<div align="center">

<img src="docs/images/hero.png" alt="TAM builder: three ranked account pages, one per market, each in its own colors" width="100%">

[![License: MIT](https://img.shields.io/badge/license-MIT-0f766e.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B%2C%20standard%20library-1d3b53.svg)](#quick-start)
[![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-d97706.svg)](SKILL.md)
[![Stages](https://img.shields.io/badge/stages-9-1d3b53.svg)](#how-it-works)

**Give it a company's website. Get back a ranked list of the accounts they should sell to first, with the reason for every score.**

</div>

Most target account lists are a spreadsheet of logos with a score nobody can explain. Here every account says why it ranks, who likely owns the decision and what is still unknown. A rep can trust it, and a RevOps lead can change a weight and rerun it in seconds.

It's a skill for Claude Code (or any agent that reads `SKILL.md`). The agent does the reading and writing. Small Python scripts do the checking and the math, so every fact can be traced back to a quote on a public page.

## What you get

- **A ranked list, not a pile.** Every account lands in hot, warm, cold, research or out, so sales knows who to call this week and who to leave alone.
- **A reason for every score.** Open any row and you see the points line by line: "fit 33 = 12 B2B software + 12 size (640) + ...". No black box.
- **Quotes that check out.** Facts come from public pages, word for word. A script throws out any quote that isn't on the saved page, so nothing made up gets into the list.
- **A short brief for each top account,** plus the likely owner and champion. A checker makes sure every number in a brief matches the facts it was written from.
- **A page in the client's own look.** It reads the client's homepage for colors, fonts and corner shape, builds a light and a dark theme, and checks the contrast. It's one HTML file that opens from disk.
- **Weights you can drag in the meeting.** When sales asks "what if timing mattered more?", move the slider and the list re-sorts on the spot. The panel then tells you which model edits give the same result.
- **Use the tools you already pay for, or none.** Before it starts, it asks y or n for Clay, Sumble, Apollo, Exa, Apify and a CRM export. It uses the ones you have and falls back to free public pages for the rest, so a missing tool never stops the build.
- **Accounts, never people.** No names, emails or profile links go in the list or the page. Finding contacts is a separate, private step.
- **A person signs off** after stages 1, 4, 7 and 8. Nothing gets sent or synced to a CRM without a yes.

## See it

Three demo pages built with this skill, and the capstone page it grew out of. Binwright is the full-size one, in the built-in canvas look; the two client demos take on their client's colors.

<table>
<tr>
<td colspan="2"><img src="docs/images/binwright.png" alt="Binwright demo page: the scoring graph, with part cards and sliders feeding the score, feeding a full bar graph of 1,582 scored totals and the band counts"><br><b>Binwright</b> (invented): bin slotting and pick-path software for mid-size distributors. 1,800 made-up distributors scored on fit (what they distribute, how many warehouses, size), need (catalog size, how stock is tracked), timing (warehouse hiring, a new site) and access (a connected ERP, a webinar, a shared trade show). The scoring graph on top, the built-in canvas look, both charts and a score history of four runs.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/dispatchly.png" alt="Dispatchly demo page, light theme"><br><b>Dispatchly</b> (invented): scheduling software for home-services contractors like heating, plumbing and electrical shops. A short list of 24 made-up companies in the client's light theme.</td>
<td width="50%"><img src="docs/images/tracewell.png" alt="Tracewell demo page, dark theme"><br><b>Tracewell</b> (invented): pipeline monitoring for data teams. A short list of 22 made-up companies; the site is dark so the page opens dark.</td>
</tr>
<tr>
<td colspan="2"><img src="docs/images/wispr.png" alt="Wispr Flow TAM page header showing the four score parts"><br><b>Wispr Flow</b>: the real run this skill grew out of, my independent GTM Engineer School capstone. 1,987 live accounts scored on public signals only, rendered by the earlier capstone script before this skill's page renderer existed. The header explains the four score parts in plain words before anyone sees a number.</td>
</tr>
</table>

The three invented demos are in [`demos/`](demos/) (`python3 demos/make_demos.py` rebuilds them). Every company there uses a `.example` domain.

### Scoring graph

`--graph` draws the model at the top of the page: each part is a card with its question, its points and a slider per rule; the parts feed the Score card (the formula and the top six), and the score feeds the Bands card (a bar graph of every total, the band counts and the cut-offs). Move a slider and the whole page re-scores in the browser. Nothing on disk changes.

### Pick a chart

<img src="docs/images/charts.png" alt="The round target and the totals bar graph side by side" width="100%">

`--chart target`, `--chart bands` or `--chart both`. The target puts every account on one board: closer to the center is a higher total, the rings are the hot and warm cut-offs, the slices are a column you pick (what each company distributes, here), and research or disqualified rows wait on the rim. Click a dot to open its row. The bar graph shows where the totals bunch up, which helps when you set the cut-offs. Both move with the weights panel. The skill asks which one you want.

### Score history

<img src="docs/images/history.png" alt="Score history: every run of the model, newest first, each with a stacked band bar and a short note" width="100%">

Every run of the model, newest first: what it was called, when it ran, one bar of its band counts, and a sentence on what changed and why. `scripts/log_run.py` adds a run each time the model or the data changes, so anyone can see why a company moved.

### Open a row

<img src="docs/images/account.png" alt="An open account row with brief, likely owner and the line-by-line score" width="100%">

The brief, the likely owner and why, the score part by part, and "All signals": every fact found with its quote, the date it was read and a link to the page, plus what was checked and came up empty.

### Try other weights

<img src="docs/images/weights.png" alt="The Try other weights panel with one slider per rule" width="100%">

One slider per rule, plus the hot and warm cut-offs. Presets like "Timing counts double" for a quick what-if. Nothing on disk changes until you edit the model.

## Quick start

**1. See the worked example** (Python 3.8+, standard library only, no keys):

```bash
git clone https://github.com/holmi3/gtme-skills
cd gtme-skills/skills/tam-builder/example
bash run_example.sh
open output/ranked.html        # or xdg-open / start
```

That rescores 28 invented accounts for Relaydesk (a made-up support tool), checks 13 extracted facts against the saved pages, checks 14 briefs and rebuilds the page. [`example/README.md`](example/README.md) walks through each file and has four ways to try breaking it.

**2. Install the skill.** Copy this folder into your agent's skills directory:

```bash
cp -r gtme-skills/skills/tam-builder ~/.claude/skills/
```

**3. Ask for a TAM.** In Claude Code:

```text
Build a TAM for acme.com. They sell to mid-size logistics companies in the US.
```

It first asks which data platforms you have (y or n for each), then starts stage 0: it reads the client's site, drafts a context layer with a source on every line, and asks you only what the pages couldn't answer.

**Run a single step yourself.** Each script works on its own:

```bash
python3 scripts/fetch_pages.py --domains accounts.csv --preset account --out pages --limit 10   # read public pages politely
python3 scripts/apply_evidence.py --model model.json --extractions extractions.jsonl \
  --pages pages --accounts accounts.csv --evidence-out evidence.csv --report evidence_check.csv --dry-run
python3 scripts/score.py --model model.json --file accounts.csv                 # dry run: spread and top 10
python3 scripts/score.py --model model.json --file accounts.csv --write         # write the scores
python3 scripts/render_page.py --model model.json --file accounts.csv --evidence evidence.csv \
  --theme theme.json --out ranked.html
```

Every script has `--help` with the full story.

## How it works

```mermaid
flowchart LR
    SU["Setup · which data<br/>tools you have (y/n)"] --> S0
    S0["0 · Learn the client<br/>from their site"] --> S1["1 · ICP and model ✋"]
    S1 --> S2["2 · Account universe"]
    S2 --> S3["3 · Read pages,<br/>check quotes"]
    S3 --> S4["4 · Score and tune ✋"]
    S4 --> S5["5 · Briefs and owner"]
    S5 --> S6["6 · Page in the<br/>client's look"]
    S6 --> S7["7 · Hand check ✋"]
    S7 --> S8["8 · Export ✋"]
```

✋ = a person signs off before the next stage.

The score has four parts, 100 points in all by default: **fit** (is this the kind of company that buys?), **prize** (how big could the deal be?), **awareness** (do they already use something like this?) and **timing** (is now a good moment?). The weights live in a JSON file, not in the code, so a change is a one-line edit and a rerun. Before rolling a model out, it's tuned on a small test set of strong, decent and bad accounts until they separate. [`SKILL.md`](SKILL.md) has every stage in full.

## How it stays honest

- **A model reads, a script counts.** The agent turns a page into a value from a closed list, with a quote. `score.py` turns values into points. Nobody types a score.
- **Unknown stays unknown.** A blank is never filled with an average. Not enough read? The account goes to research, not hot.
- **Polite reading.** It obeys robots.txt, pauses between requests, reads a few pages per company and never logs in.
- **Disqualified, not deleted.** An account that's out keeps its reason, so nobody researches it twice.

## What's in the folder

| Path | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | the nine stages the agent follows |
| [`scripts/`](scripts/) | fetching, quote checking, scoring, briefs, theme and page (Python standard library, plus one browser script that reads the client's look) |
| [`references/`](references/) | the prompts and notes each stage uses, and the [model format](references/model-format.md) |
| [`skills/scored-lead-model/`](skills/scored-lead-model/) | how the scoring model is designed |
| [`skills/score-tuning/`](skills/score-tuning/) | the tuning loop: change one thing, rerun, log it |
| [`context-layer-template/`](context-layer-template/) | the blank "company brain" stage 0 fills in for each client |
| [`example/`](example/) | the full worked run on Relaydesk, invented data |
| [`demos/`](demos/) | the three invented demo pages shown above |
| [`themes/`](themes/) | the built-in canvas look, for pages that are not for a client |

Everything it needs is in this folder, so you can copy it on its own.

## FAQ

**Do I need paid data tools?** No. It runs on public pages. At the start it asks y or n for Clay, Sumble, Apollo, Exa, Apify and a CRM export. Each yes is used in stages 2 and 3, and each no gets a free fallback ([the full table](references/data-platforms.md)). A yes is not a blank check: any paid step at scale starts with a 10-row sample and a cost.

**Does it find contacts?** No, on purpose. It ranks companies. Who to email comes later, in your CRM or a private sheet, not in this list.

**Can I use my own scoring?** Yes. Edit `model.json`. Rules can map values to points, give points for a yes, use number ranges, ratios or counts, and weight recent hiring higher than old.

**Will it work with agents other than Claude Code?** Any agent that reads a `SKILL.md` and can run Python. The scripts don't depend on the agent at all.

## Author

Built by Aaron Holmblad ([github.com/holmi3](https://github.com/holmi3)). MIT licensed, see [LICENSE](LICENSE).
