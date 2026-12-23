# Ranked sample kit

A small, checked account list for one seller, as one page you can open from disk. The method and its rules are in [`../references/ranked-sample.md`](../references/ranked-sample.md).

| File | What it does |
|---|---|
| `rank_sample.py` | scores (size ladder and event ladder from `rules.json`), orders and checks every row; failed rows move to `excluded` with the reason |
| [`../page/`](../page/README.md) | the page: working parts, build, tests and screenshots. Each seller gets its own design |
| `example/` | an invented seller, Callbright: its data, its invented website (`site/`), the design made from that site (`design/`) and the page (`ranked.html`) |

## Run the example
```
python3 example/make_example.py
node ../page/tests.js example/ranked.html
```
Python 3.8+ (standard library) and Node with Playwright. `make_example.py` runs `rank_sample.py`, prints what it excluded and why, and builds `ranked.html`. Open it next to `example/site/index.html`.

## Make one for a real seller
Keep the data format of `rules.json` and `accounts_in.json`, and take every quote, URL, size and date from public pages. Design the page from the seller's own live site ([`../references/bespoke-page.md`](../references/bespoke-page.md)); don't start from Callbright's look. Keep any `--names` file (people's names to keep out of URLs) outside the repo.
