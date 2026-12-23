# Ranked sample: a short, honest account list for one seller

A ranked sample is a small version of the TAM (about 40 to 100 accounts, or about 200 for a larger run) built for one seller from public pages only, to show in an outreach message or a first meeting: "here is who you should call first, and why". It skips the interview, the tuning loop and the briefs of the full build, so its rules carry the weight. Every rule below came from a review that caught a real mistake.

`sample/rank_sample.py` scores, orders and checks the rows. The page comes from the kit in `page/`, in a design made for this seller (`bespoke-page.md`). `sample/example/` runs the whole thing on an invented seller with its own invented website.

## Steps

1. **Read the seller's own pages and infer who they sell to.** Quote two or three lines word for word, with the page. Write the result as an *inferred profile* and say what is an assumption (usually the size scale). Never call it "your ICP": you were not told it.
2. **Pick the score.** Two halves, 50 points each: company size (employees, or locations when the seller sells per site) and the best dated event of the year that touches what the seller sells. Write both ladders in `rules.json` (format in `sample/example/rules.json`). An event from last year gets a small fixed score, not a current-year score.
3. **Build the candidate list.** Find companies with a dated event that fits the offer (newsrooms, press releases, filings, trade press). For each: a word-for-word quote, its URL, the publisher and the date. One company per row, one canonical domain (lower case, no `www`).
4. **Size each row from a public, dated source** (a filing, a company page, a public profile with a date). Write the as-of date, or "not stated". No public size means the row goes to the *Size not found* group: no score, no tier, listed last. A page that refuses a script is not a missing size: use another public source (the annual report, a filing, the newsroom) before you call a well-known company *Size not found*. Never fill it from a paid platform value with no public link.
5. **Exclude before you rank, and say why.** The seller itself, companies it names as customers, sponsors or partners, its owners and resellers, and rival vendors go in `excluded` with a reason. Search the seller's site, blog and newsroom for each ranked name one by one: customer pages miss a lot.
6. **Run `rank_sample.py`.** It moves any row that fails a check into `excluded` with the reason, scores the rest, orders them and stops if the top rows are not clean. It also warns when the list is flat: too many ties at the top, most rows in one tier or one event type. Then split the event ladder or widen the search; a list where everyone scores 100 ranks nobody.
7. **Customer-fit check.** Score the seller's named customers blind with the same size rule, next to a few small firms that should not fit (the example computes it from `sample/example/customers.json`). Report the medians and the misses on the page. If customers do not score where the sample sits, the size rule is wrong: fix it before anyone sees the page.
8. **Design, build and test the page.** Follow `bespoke-page.md`: study the seller's live site first, then turn the rows into `data.json` with `page/from_sample.py`, design the page, build it and run `page/tests.js` until it passes.
9. **Fresh review.** Someone who did not build it re-opens every link in the top rows and a spread of the rest, checks each quote is on its page, each size matches its source and date, and the page says nothing the data cannot back. They also answer the two design questions in `bespoke-page.md`. At most two correction rounds; then ship what passes and list what is open.

## Rules (each one caught a real mistake)

| Rule | Why it exists | How it is held |
|---|---|---|
| The event and the size belong to the same company. A brand or unit event needs that unit's size, or the row goes to Size not found. | A small startup's event was once paired with a large company of a similar name, and a store brand's event borrowed its parent's headcount. | `rank_sample.py` (`unit` + `size_scope`) |
| Every shown size has a public link and an as-of date (or "date not stated"). | Unlinked platform sizes were off by 2x or more against public filings. | `rank_sample.py` |
| A row with no openable source is excluded, not kept with a note. | Links that did not open were left in; a reader cannot check them. | `rank_sample.py` |
| Every event has a dated year, and last year's event scores as last year's event. | An old event scored like a current one and lifted a row into the top tier. | `rank_sample.py` (`event_year`, `old_event_sigs`) |
| Drop rows whose event has nothing to do with the seller's offer. | Off-topic events (a store opening for a phone-system seller) filled the list. | judgment: set `off_offer` on the row and `rank_sample.py` excludes it |
| The first five rows are scored, whole-company, and have no rival named. | A switch play once sat at #1. | `rank_sample.py --top-clean` |
| Switch plays (a rival names the account on a public page) get a tag and sit last in their tier, after clean and unit rows, with the rival's page linked. Any row with a rival named is a switch play. | Readers need to see why the row is different. | `rank_sample.py` order, `page/tests.js` |
| No person names in URLs. | A quote link carried an executive's name in its slug. | `rank_sample.py --names` (a private, local file; never commit it) |
| No builder notes on the page or in its embedded data. | Working notes ("blocking", "backfill") were found inside the page's JSON. | `rank_sample.py`: only `PUBLIC_FIELDS` reach the page, and a word list is checked in their text (not in quotes); the method text you write is review only |
| No "ICP" on the page; say "inferred profile". | You were not given the seller's ICP. | `page/build.py`, `page/tests.js` |
| Contacts are "a next step", never included or downloadable; the CSV holds the rows on screen and nothing else. | The page must not promise what it does not hold. | contacts: review only; the CSV: `page/tests.js` |
| Unknown size is its own group, never the lowest tier. | Missing data is not a low score. | `rank_sample.py`, `page/tests.js` |
| No "not a customer" claims; say "status unknown" when the seller's pages were checked and nothing was found. | Public pages do not list every customer. | `page/build.py` |
| Use the seller's own rules on the #1 row (for example, a unit president is not a company-wide buyer). | A top row once failed the seller's own definition. | review only (step 9) |

## What a sample says and does not say

- Say: "ranked account sample", "Prepared <month> · source dates shown", the count per tier, the date every link was re-opened.
- Do not say: "whole TAM", "your ICP", "verified" without a date, or any number not in the data.
- In the outreach message, describe the sample in one line from the data (how many companies, ranked by what), and end on one yes/no question, for example "Want the full list?".
