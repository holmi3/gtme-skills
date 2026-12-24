<div align="center">

<img src="docs/images/hero.png" alt="TAM builder: three ranked account pages for three invented companies, each designed from that company's own website" width="100%">

[![License: MIT](https://img.shields.io/badge/license-MIT-0f766e.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B%2C%20standard%20library-1d3b53.svg)](#quick-start)
[![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-d97706.svg)](SKILL.md)
[![Stages](https://img.shields.io/badge/stages-9-1d3b53.svg)](#how-it-works)

**Give it a company's website. Get back a ranked list of the accounts they should sell to first, with the reason for every score.**

</div>

Most target account lists are a spreadsheet of logos with a score nobody can explain. Here every account says why it ranks, who likely owns the decision and what is still unknown. A RevOps lead can change a weight and rerun it in seconds.

It's a skill for Claude Code (or any agent that reads `SKILL.md`). The agent reads and writes; small Python scripts check and count, so every fact traces back to a quote on a public page.

**How the score gets tested.** The [short ranked sample](sample/) comes with [`customer_test.py`](sample/customer_test.py). It scores companies the seller names as customers next to companies from the same industries that it doesn't name, and counts how often the customer comes out higher. A coin flip gets 50%. On Cordlark's invented data the score gets 77% (6 customers, 10 others), and company size alone gets 63%. The test leaves out the reason to call now and the phone system in use, 55 of the 100 points, because a customer has already bought. Invented companies say nothing about real accuracy, so [run it on your own seller](references/ranked-sample.md#the-customer-test).

## What you get

- **A ranked list.** Every account lands in hot, warm, cold, research or out, so sales knows who to call this week and who to leave alone.
- **A reason for every score.** Open a row and see the points line by line: "fit 33 = 12 B2B software + 12 size (640) + ...".
- **Quotes that check out.** Facts come word for word from public pages. A script throws out any quote that isn't on the saved page.
- **A short brief for each top account,** plus the job titles likely to own the decision and to push for it. A checker makes sure every number in a brief matches the facts it came from.
- **A page designed for that one company.** The agent opens their live site, studies how it looks, and designs the page from it: their colors and type, and one big picture where every account is a mark. The next company gets a new design. One HTML file that opens from disk.
- **A working page for your own team,** with a slider for every scoring rule, charts and a history of every run.
- **Weights you can drag in the meeting.** Move the points or the cut-offs and the list ranks again on the spot. On the working page, a panel says which model edits give the same result.
- **The tools you already pay for, or none.** It asks y or n for Clay, Sumble, Apollo, Exa, Apify and a CRM export, uses the ones you have and falls back to free public pages for the rest.
- **Accounts, never people.** The list says which job title to look for, like "Head of Support", and never who holds it. No names, emails or profile links go in the list or the page. Finding contacts is a separate, private step.
- **A short ranked sample for outreach,** when a full build is too much: 40 to 200 accounts for one seller, size plus a dated event, every size and quote linked, on a page made for that seller ([`sample/`](sample/)).
- **A person signs off** after stages 1, 4, 7 and 8. Nothing is sent or synced to a CRM without a yes.

## See it

### The page a client sees

Three invented companies, each with its own invented website (left) and the account page made from it (right). The working parts are the same in all three, and the design is new each time.

<table>
<tr>
<td><img src="docs/images/cordlark.png" alt="Cordlark's invented homepage beside its account page, where the accounts are cords on a telephone switchboard"><br><b>Cordlark</b>: cloud phones and contact centers. The picture is a switchboard, and each account is a cord. <a href="sample/example/">Files</a></td>
</tr>
<tr>
<td><img src="docs/images/dispatchly.png" alt="Dispatchly's invented homepage beside its account page, where the accounts are buildings in a small town"><br><b>Dispatchly</b>: scheduling for home-services contractors like heating, plumbing and electrical shops. The picture is a town, and each account is a building. <a href="demos/dispatchly/">Files</a></td>
</tr>
<tr>
<td><img src="docs/images/tracewick.png" alt="Tracewick's invented homepage beside its account page, where the accounts are traces on a circuit board"><br><b>Tracewick</b>: pipeline monitoring for data teams. The picture is a circuit board, and each account is a trace. <a href="demos/tracewick/">Files</a></td>
</tr>
</table>

Every company, quote and number in them is made up, on `.example` domains. How a page gets made is in [`references/bespoke-page.md`](references/bespoke-page.md).

### The working page

<table>
<tr>
<td><img src="docs/images/binwright.png" alt="Binwright demo page: the scoring graph, with part cards and sliders feeding the score, feeding a full bar graph of 1,582 scored totals and the band counts"><br><b>Binwright</b> (invented): bin slotting and pick-path software for mid-size distributors. 1,800 made-up distributors scored on fit, need, timing and access, with the scoring graph, both charts and a score history of four runs. <code>python3 demos/make_demos.py</code> rebuilds it.</td>
</tr>
<tr>
<td><img src="docs/images/wispr.png" alt="Wispr Flow TAM page header showing the four score parts"><br><b>Wispr Flow</b>: the real run this skill grew out of, my independent GTM Engineer School capstone: 1,987 live accounts scored on public signals only, rendered by the earlier capstone script. The header explains the four score parts in plain words before anyone sees a number.</td>
</tr>
</table>

The next five are parts of the working page.

### Scoring graph

`--graph` draws the model at the top of the page: each part is a card with its question, its points and a slider per rule. The parts feed the Score card (the formula and the top six), which feeds the Bands card (a bar graph of every total, the band counts and the cut-offs). Move a slider and the page re-scores in the browser; nothing on disk changes.

### Pick a chart

<img src="docs/images/charts.png" alt="The round target and the totals bar graph side by side" width="100%">

`--chart target`, `--chart bands` or `--chart both` (the skill asks which). The target puts every account on one board: closer to the center is a higher total, the rings are the hot and warm cut-offs, the slices are a column you pick (here, what each company distributes), and research or disqualified rows wait on the rim. Click a dot to open its row. The bar graph shows where totals bunch up, which helps when setting cut-offs. Both move with the weights panel.

### Score history

<img src="docs/images/history.png" alt="Score history: every run of the model, newest first, each with a stacked band bar and a short note" width="100%">

Every run of the model, newest first: its name, when it ran, a bar of its band counts and a sentence on what changed. `scripts/log_run.py` adds a run each time the model or data changes, so anyone can see why a company moved.

### Open a row

<img src="docs/images/account.png" alt="An open account row with brief, likely owner and the line-by-line score" width="100%">

The brief, the likely owner and why, the score part by part, and "All signals": every fact found with its quote, the date it was read and a link to the page, plus what was checked and came up empty.

### Try other weights

<img src="docs/images/weights.png" alt="The Try other weights panel with one slider per rule" width="100%">

One slider per rule, plus the hot and warm cut-offs, and presets like "Timing counts double". Nothing on disk changes until you edit the model.

## Quick start

**1. See the worked example** (Python 3.8+, standard library only, no keys):

```bash
git clone https://github.com/holmi3/gtme-skills
cd gtme-skills/skills/tam-builder/example
bash run_example.sh
open output/ranked.html        # macOS; on Linux use xdg-open output/ranked.html & or open in a browser
```

That rescores 28 invented accounts for Relaydesk (a made-up support tool), checks 13 extracted facts against the saved pages, checks 14 briefs and rebuilds the page. [`example/README.md`](example/README.md) walks through each file and has four ways to break it.

To build and open one of the pages a client sees:

```bash
python3 ../demos/dispatchly/make.py
open ../demos/dispatchly/ranked.html
```

**2. Install the skill.** From the `gtme-skills/` repo root (if you are still in `example/`, run `cd ../../..` first), copy this folder into your agent's skills directory:

```bash
mkdir -p ~/.claude/skills
cp -r skills/tam-builder ~/.claude/skills/
```

**3. Ask for a TAM.** In Claude Code:

```text
Build a TAM for acme.com. They sell to mid-size logistics companies in the US.
```

It asks which data platforms you have, then starts stage 0: it reads the client's site, drafts a context layer with a source on every line, and asks only what the pages couldn't answer.

**Run a single step yourself.** From the `gtme-skills/` repo root, on the worked example's files (pass `--as-of 2026-01-15` so recency multipliers match the example's fixed date):

```bash
cd skills/tam-builder
python3 scripts/apply_evidence.py --model example/model_v3.json --extractions example/input/extractions.csv \
  --pages example/input/pages --accounts example/output/accounts.csv \
  --evidence-out example/output/evidence.csv --report example/output/evidence_check.csv   # add --dry-run to check without writing
python3 scripts/score.py --model example/model_v3.json --file example/output/accounts.csv --as-of 2026-01-15          # dry run: spread and top 10
python3 scripts/score.py --model example/model_v3.json --file example/output/accounts.csv --as-of 2026-01-15 --write  # write the scores
python3 scripts/render_page.py --model example/model_v3.json --file example/output/accounts.csv \
  --evidence example/output/evidence.csv --theme example/output/theme.json --as-of 2026-01-15 --title "Relaydesk target accounts (invented example)" \
  --chart both --slice-by industry --runs example/output/runs.jsonl --out example/output/ranked_single.html
# On real domains (not the invented .example domains), fetch public pages politely:
python3 scripts/fetch_pages.py --domain acme.com --preset client --out pages
```

Every Python script in `scripts/` and `sample/` has `--help`.

## How it works

```mermaid
flowchart LR
    SU["Setup · which data<br/>tools you have (y/n)"] --> S0
    S0["0 · Learn the client<br/>from their site"] --> S1["1 · ICP and model ✋"]
    S1 --> S2["2 · Account universe"]
    S2 --> S3["3 · Read pages,<br/>check quotes"]
    S3 --> S4["4 · Score and tune ✋"]
    S4 --> S5["5 · Briefs and owner"]
    S5 --> S6["6 · Working page, then<br/>the page they see"]
    S6 --> S7["7 · Hand check ✋"]
    S7 --> S8["8 · Export ✋"]
```

✋ = a person signs off before the next stage.

The score has four parts, 100 points by default: **fit** (is this the kind of company that buys?), **prize** (how big could the deal be?), **awareness** (do they already use something like this?) and **timing** (is now a good moment?). Weights live in a JSON file, so a change is a one-line edit and a rerun. Before rollout, the model is tuned on a small test set of strong, decent and bad accounts until they separate. [`SKILL.md`](SKILL.md) has every stage in full.

## Where the accounts come from

With no paid tools, the agent finds candidates by web search: job posts that name the problem or a rival tool, and the customer and partner pages of the seller's rivals. Then it reads each company's own site and public job board.
A search can't list every company of a given size and industry the way a paid database can. Expect a shorter list, with more accounts marked "research" because a page didn't say enough. [What each tool adds, and its free fallback](references/data-platforms.md).

## How it stays honest

- **A model reads, a script counts.** The agent turns a page into a value from a closed list, with a quote. `score.py` turns values into points. Nobody types a score.
- **Unknown stays unknown.** A blank is never filled with an average. Not enough read? The account goes to research, not hot.
- **Polite reading.** It obeys robots.txt, pauses between requests, reads a few pages per company and never logs in.
- **Disqualified, not deleted.** An account that's out keeps its reason, so nobody researches it twice.

## What's in the folder

| Path | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | the nine stages the agent follows |
| [`scripts/`](scripts/) | fetching, quote checking, scoring, briefs and the working page (Python standard library, plus one browser script that reads the client's colors) |
| [`page/`](page/) | the page kit: the working parts of the page a client sees, plus the scripts that study a site, build and test. Needs Node with Playwright to study and test |
| [`references/`](references/) | the prompts and notes each stage uses, and the [model format](references/model-format.md) |
| [`skills/scored-lead-model/`](skills/scored-lead-model/) | how the scoring model is designed |
| [`skills/score-tuning/`](skills/score-tuning/) | the tuning loop: change one thing, rerun, log it |
| [`context-layer-template/`](context-layer-template/) | the blank "company brain" stage 0 fills in for each client |
| [`example/`](example/) | the full worked run on Relaydesk, invented data |
| [`demos/`](demos/) | Dispatchly, Tracewick and Binwright, shown above |
| [`sample/`](sample/) | the short ranked sample, with Cordlark as the example, plus [`sample/customer_test.py`](sample/customer_test.py) to test whether real customers outscore same-industry peers |
| [`themes/`](themes/) | the built-in canvas look, for working pages that are not for a client |

Everything it needs is in this folder; copy it on its own.

## FAQ

**Do I need paid data tools?** No. It runs on public pages, with [a shorter list](#where-the-accounts-come-from). At the start it asks y or n for Clay, Sumble, Apollo, Exa, Apify and a CRM export. Each yes is used in stages 2 and 3, and each no gets a free fallback ([the full table](references/data-platforms.md)). A yes is not a blank check: any paid step at scale starts with a 10-row sample and a cost.

**Does it find contacts?** No, on purpose. It ranks companies. Who to email comes later, in your CRM or a private sheet, not in this list.

**Can I use my own scoring?** Yes. Edit `model.json`. Rules can map values to points, give points for a yes, use number ranges, ratios or counts, and weight recent hiring higher than old.

**Will it work with agents other than Claude Code?** Any agent that reads a `SKILL.md` and can run Python. The scripts don't depend on the agent at all.

## Author

Built by Aaron Holmblad ([github.com/holmi3](https://github.com/holmi3)). MIT licensed, see [LICENSE](LICENSE).
