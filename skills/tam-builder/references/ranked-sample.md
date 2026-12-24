# Ranked sample: a short, honest account list for one seller

A ranked sample is a small version of the TAM (about 40 to 100 accounts, or about 200 for a larger run) built for one seller from public pages only, to show in an outreach message or a first meeting: "here is who you should call first, and why". It skips the interview, the tuning loop and the briefs of the full build, so its rules carry the weight. Every rule below came from a review that caught a real mistake.

`sample/rank_sample.py` scores, orders and checks the rows. The page comes from the kit in `page/`, in a design made for this seller (`bespoke-page.md`). `sample/example/` runs the whole thing on an invented seller with its own invented website.

## Steps

1. **Read the seller's own pages and infer who they sell to.** Quote two or three lines word for word, with the page. Write the result as an *inferred profile* and say what is an assumption (usually the size scale). Never call it "your ICP": you were not told it.
2. **Pick the scoring points.** Four or five, 100 together, chosen for the person who will read the list: the leader who owns pipeline at the seller. See [Picking the points](#picking-the-points). Company size and the best dated event of the year are always two of them. Write them all in `rules.json` (format in `sample/example/rules.json`), with the job title they were picked for in `picked_for`, never a name. An event from last year gets a small fixed score, not a current-year score.
3. **Build the candidate list.** Find companies with a dated event that fits the offer (newsrooms, press releases, filings, trade press). For each: a word-for-word quote, its URL, the publisher and the date. Growth counts as a reason: new sites, a merger or a new technology chief all fit when the added sites, teams or systems would need what the seller sells. Then look for each of the other scoring points on its own: the page that told you about the event rarely says what system they run. Each one found goes in the row's `facts` under the point's key: `value`, `q` (the quote), `url`, `publisher` and `date` (`2026-06`, or "not stated"). Leave out the key of a point you can't find. Save the text of every source page, and the seller's own site, with `scripts/fetch_pages.py` (commands in `sample/README.md`). One company per row, one canonical domain (lower case, no `www`).
4. **Size each row from a public, dated source** (a filing, a company page, a public profile with a date). Copy the words that give the number into `size_q`, save the page they are on, and write the as-of date, or "not stated". No public size means the row goes to the *Size not found* group: no score, no tier, listed last. A page that refuses a script is not a missing size: use another public source (the annual report, a filing, the newsroom) before you call a well-known company *Size not found*. Never fill it from a paid platform value with no public link.
5. **Exclude before you rank, and say why.** The seller itself, companies it names as customers, sponsors or partners, its owners and resellers, and rival vendors go in `excluded` with a reason. Search the seller's site, blog and newsroom for each ranked name one by one: customer pages miss a lot.
6. **Check the rows, then run `rank_sample.py`.** `sample/check_rows.py` holds each row against its saved page: the quote, the company's name, the date, the size, the fact behind every other scoring point, and the seller's own customer pages. An event or size quote that says "not", "never" or "no longer", or that comes right after one on its page, stops the run (a "not" further off, or skipped by "...", is for the facts review); a fact that does gets a warning, because "we do not book online yet" can be the fact. A row with a size carries `size_q`, the page's own words for every number it uses. Three optional fields help too: `date_q` (its words for the event's date, when that isn't the publishing date), `seller_note` (why a mention on the seller's site is about something else) and `neg_note` (why the "not" is the event itself, as in "will not renew its phone contract"). Then `rank_sample.py` moves any row that fails a check into `excluded` with the reason, scores the rest, orders them and stops if the top rows are not clean. It also warns when the list is flat: too many ties at the top, most rows in one tier or one event type, a point found for under half the accounts, or a point that gives nearly everyone the same. Then split the event ladder or widen the search; a list where everyone scores 100 ranks nobody.
7. **Test the score on the seller's own customers.** The seller already told you who buys, so see whether your points put companies like that on top. See [The customer test](#the-customer-test). Run it once, when the points are final, and put the result on the page, good or bad.
8. **Design, build and test the page.** Follow `bespoke-page.md`: study the seller's live site first, then turn the rows into `data.json` with `page/from_sample.py`, design the page, build it and run `page/tests.js` and `page/finish.js` until both pass. `sample/make_sample.py <folder> --seller <domain>` runs every script from step 6 on, in order, and stops at the first problem.
9. **Two fresh reviews, by people or agents who did not build it.** *Facts*: read every row's `why`, `why_seller`, event type and the headline numbers next to the saved source page, and list each claim the page does not make. Then re-open every link in the top rows and a spread of the rest, and match each size to its source and date. *Looks*: the two design questions in `bespoke-page.md`. At most two correction rounds; then ship what passes and list what is open.

## Picking the points
Two points read as a demo. A sales leader argues about which signal counts most, so show the signals they would argue about, each with its weight.

1. **Think as that leader.** Read the seller's homepage, case studies and, if there is one, the open job post for the role. What do its best customers have in common before they buy? What makes a deal stall? Write down the six or seven questions this person would ask about an account before giving it to a rep.
2. **Keep four or five.** Size and the reason to call now stay. For the rest, keep a question only if:
   - the answer changes who gets called first
   - a public page can answer it for most accounts. Read ten accounts to find out before you score everyone
   - it is not the same fact as another point. One quote earns points once
3. **Weigh them by the argument, not evenly.** The point this seller wins or loses on gets the most. Write the question in `asks`, and in `because` one line on why this seller cares, from its own pages or marked as an assumption.
4. **Give each point a closed list of three to five values**, best first, in words a rep would use. A value says what was found ("More than one phone system"), not how good it is ("Strong fit").
5. **Set the cut-offs last.** Every added point that some rows are missing lowers the totals, so look at the real spread before you say where High fit starts.

| Seller | Points beyond size and the reason to call | What answers them |
|---|---|---|
| phones and contact centers (Cordlark) | phones today, calls to answer | job posts, help pages, annual reports |
| scheduling for home-services crews | how they dispatch today, branches to join up | careers pages, "a day at work" posts |
| pipeline monitoring for data teams | tools in the data stack, public trouble with data, size of the data team | job posts, engineering blogs, status pages |
| security software | rules they must meet, a public incident or finding, security roles open | filings, trust pages, job posts |

Pick again for every seller. These are examples, and a point copied from another page is usually the wrong one. A relationship or intent signal (visits, a past champion) belongs in the seller's own CRM: you can't see it from outside, so don't score it.

## The customer test
`sample/customer_test.py` scores the seller's named customers next to companies it does not name, and reports how often a customer comes out higher. 50% is a coin flip. It writes `customer_test.json`; the format of the input, `customers.json`, is in `sample/example/`.

1. **Customers** are companies the seller names as buyers: the logo wall and the case studies. A logo wall is often only pictures, so read it by eye, type the names into a text file and save it under its own address. With the page's own address you would overwrite the saved page:
   ```
   python3 scripts/fetch_pages.py --import-text logos.txt --url "https://<seller>/?logo-wall" --out <folder>/pages
   ```
   Take every customer you can find a size for, not the ones that look good. One you leave out or can't size counts as not scored, and the page says how many. A partner, integration or reseller page lists people it works with, not people who buy.
2. **Others** come from a public list of the same industries, taken at a fixed step (every 30th name), and `others_from` says which list and which step. Don't pick them by hand: small firms that would obviously never buy make any score look good. Neither `customers` nor `others` may overlap with `accounts_in.json` (no shared company name or domain).
3. **Look equally hard at both.** Ten of each is a fair start, and under five the script gives no result. Give each row a size and its facts with quotes, as in steps 3 and 4, but never from the seller's own site: a case study exists because they bought. No event is needed.
4. **Leave out what buying changes.** The event is always left out. If a point scores the tool the seller replaces, set `"changes_once_bought": true` on it in `rules.json`: the seller's customers now run the seller's own product, so they would all score low on it for the wrong reason.
5. **Hold the rows first, score last.** `make_sample.py --data` checks these rows against their pages and shows no score. When the points are final, run the test once:
   ```
   python3 sample/customer_test.py --customers <folder>/customers.json --accounts <folder>/accounts_in.json --rules <folder>/rules.json \
     --pages <folder>/pages --seller <their domain> --out <folder>/customer_test.json
   ```
6. **Don't tune to it.** A low result is a finding to report, not a reason to move points or swap companies until it passes. If either changes for another reason, the earlier result stays on file and the page has to show it.

`words.json` shows the result with `{test:...}` ([keys](../page/README.md#a-company-folder)). Say on the page what it can't show: the points it left out are untested, logo walls favor big names, and ten customers is a rough check. The scored customers stay in their own small table, out of the ranking, the picture and the CSV.

## Rules (each one caught a real mistake)

| Rule | Why it exists | How it is held |
|---|---|---|
| `why` says only what the source page says. Announced, planned, in pilot and live are four different things. So are "agreed to buy" and "closed". | In a test with several models, every page that got a facts check claimed something its sources did not. | review only (step 9, facts); `check_rows.py` holds the quote, name and date |
| `why_seller` is an offer or a question, never a new fact about the account. Write "Ask who runs phones at the shops it bought", not "The shops still run their own phones". | This line had the most made-up claims: it sounds like insight, so it gets believed. | review only (step 9, facts) |
| The event and the size belong to the same company. A brand or unit event needs that unit's size, or the row goes to Size not found. | A small startup's event was once paired with a large company of a similar name, and a store brand's event borrowed its parent's headcount. | `rank_sample.py` (`unit` + `size_scope`) |
| Every shown size has a public link and an as-of date (or "date not stated"). | Unlinked platform sizes were off by 2x or more against public filings. | `rank_sample.py`; `check_rows.py` holds the number to its quote |
| A row with no openable source is excluded, not kept with a note. | Links that did not open were left in; a reader cannot check them. | `rank_sample.py` |
| Every event has a dated year, and last year's event scores as last year's event. | An old event scored like a current one and lifted a row into the top tier. | `rank_sample.py` (`event_year`, `old_event_sigs`) |
| Four or five scoring points, picked for the leader who reads the list, with visible weights that add up to 100. | A list on size and one event looks like a demo: a sales leader also asks what the account runs today. | `rank_sample.py` (three to six points, the maxima add up, warns on thin or flat points); which points is judgment |
| Every scoring point has its own quote and link. A point with no fact earns 0, and the page says it was not found. | A guessed "probably on an old system" reads as research. | `rank_sample.py` (value on the list, quote, link, date, no quote used twice), `check_rows.py` (quote on its page) |
| The score is tested on companies the seller names as customers, next to others from the same industries, and the page shows the result. | A test against a few tiny firms always passed, so it proved nothing. | `customer_test.py` (who is a customer, sources, no company used twice, changes after a test, companies not scored); `page/build.py` (once there is a `customers.json`, the result or the lack of one is on the page); how the others were picked is review only |
| Drop rows whose event has nothing to do with the seller's offer. | Off-topic events (a store opening for a phone-system seller) filled the list. | judgment: set `off_offer` on the row and `rank_sample.py` excludes it. It warns when that takes out more than a fifth of the list, because good growth events get dropped this way too |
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
