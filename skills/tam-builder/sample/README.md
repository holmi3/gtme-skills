# Ranked sample kit

A small, checked account list for one seller, as one page you can open from disk, test and film. The method and its rules are in [`../references/ranked-sample.md`](../references/ranked-sample.md).

| File | What it does |
|---|---|
| `rank_sample.py` | scores (size ladder + event ladder from `rules.json`), orders, and checks every row; failed rows move to `excluded` with the reason |
| `build_page.py` | fills `rankpage.html` with your theme CSS and config; one self-contained HTML file |
| `rankpage.html` | the page: fit-tier tiles, a score histogram, filters, search, an account sheet with the quote and its sources, a CSV preview and download, the method section, and a recording mode (`?rec=1`) |
| `tests.js` | Playwright tests at 1280 px and 390 px: counts, order, filters, search, details, CSV against the screen, download, no sideways scroll, no "ICP" |
| `record.js` | films the page itself at a square phone size for the GIF |
| `scenes.py` | checks the film: first frame is a working page, caption hold times, cuts and still holds |
| `example/` | an invented seller (Callbright): 19 invented candidates (15 ranked, 4 stopped by the checks) and invented customers for the customer-fit check |

## Run the example
```
cd example
python3 make_example.py
node ../tests.js "$PWD/ranked_sample.html" "$PWD/accounts.json" tests_result.json
```
Python 3.8+ (standard library) and Node with Playwright. `make_example.py` runs `rank_sample.py`, prints what it excluded and why, and writes `ranked_sample.html`.

## Film it
```
node ../record.js "$PWD/ranked_sample.html" frames 15 400
python3 ../scenes.py frames scenes.json            # needs Pillow
ffmpeg -framerate 15 -i frames/f%04d.jpg -vf "fps=12,scale=600:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none" sample.gif
ffmpeg -framerate 15 -i frames/f%04d.jpg -vf "scale=800:-2" -c:v libx264 -crf 20 -pix_fmt yuv420p sample.mp4
```
The recording is driven by `rec_timeline` in the config (cursor moves, clicks, scrolls, captions) and ends on `end_html`, so the GIF shows the real page, not a mock-up.

## Make one for a real seller
Copy `example/`, replace `rules.json`, `accounts_in.json`, the theme and the method text, and keep every quote, URL, size and date from public pages. Keep any `--names` file (people names to keep out of URLs) outside the repo.
