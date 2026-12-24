# Ranked sample kit

A small, checked account list for one seller, as one page you can open from disk. The method and its rules are in [`../references/ranked-sample.md`](../references/ranked-sample.md).

| File | What it does |
|---|---|
| `check_rows.py` | holds every row against its saved source page: quote, company name, date, size, the fact behind every other scoring point, and whether the seller already names the company. `--check` runs its own test |
| `rank_sample.py` | scores on the points in `rules.json` (size, the dated event, and two or three more picked for that seller's sales leader), orders and checks every row; failed rows move to `excluded` with the reason |
| `customer_test.py` | scores the companies the seller names as customers next to others from the same industries, and says how often a customer comes out higher. `--check` runs its own test |
| `fetch_icons.py` | saves each company's public site icon into `icons.json` |
| `make_sample.py` | runs every step in order, from rows to screenshots, and stops at the first problem |
| [`../page/`](../page/README.md) | the page: working parts, build, tests and screenshots. Each seller gets its own design |
| `example/` | an invented seller, Cordlark: its data, its invented website (`site/`), the design made from that site (`design/`) and the page (`ranked.html`) |

## Run the example
```
python3 example/make_example.py
node ../page/tests.js example/ranked.html
```
Python 3.8+ (standard library) and Node with Playwright. To install Playwright and set `NODE_PATH`, see [`../page/README.md`](../page/README.md) (one-time setup in a separate tools folder). `make_example.py` runs `rank_sample.py`, prints what it excluded and why, and builds `ranked.html`. Open it next to `example/site/index.html`.

## Make one for a real seller
Keep the data format of `rules.json`, `accounts_in.json` and `customers.json`, and take every quote, URL, size and date from public pages. Save those pages, check the rows and build:
```
python3 ../scripts/fetch_pages.py --domain <their domain> --preset client --out <folder>/pages          # the seller's own site
python3 ../scripts/fetch_pages.py --domain <news site> --paths /news/<article> --out <folder>/pages     # each source page
python3 make_sample.py <folder> --seller <their domain> --data     # rows and scores
python3 make_sample.py <folder> --seller <their domain>            # the whole page, once there is a design
```
Design the page from the seller's own live site ([`../references/bespoke-page.md`](../references/bespoke-page.md)); don't start from Cordlark's look. Keep any `--names` file (people's names to keep out of URLs) outside the repo, and pass it to `make_sample.py`.

Key checker rules before you build:
- `check_rows.py` requires `pub_date` to match the saved page's `PUBLISHED` header or visible date (otherwise pass `date_q` quoting the event date on the page), and requires `size_q` to quote exact words on `size_url` (or `tim_url`) that contain the row's size number.
- `check_rows.py` rejects an event or size quote that says "not", "never" or "no longer", or that comes right after one on its page. It misses a "not" that stands further off, or that "..." skips, so the facts review still looks for those. If the "not" is the event itself ("will not renew its phone contract"), say why in `neg_note`. A fact's quote in `accounts_in.json` only gets a warning; in `customers.json` nothing flags it, so read those yourself.
- `customer_test.py` requires both `customers` and `others` to be completely disjoint from `accounts_in.json` (no shared company name or domain).
