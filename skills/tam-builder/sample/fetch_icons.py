#!/usr/bin/env python3
"""fetch_icons.py: save each account's public site icon, embedded, so the page opens with no outside request. Standard library only.

    python3 fetch_icons.py --accounts accounts_in.json --out icons.json

It asks DuckDuckGo's icon service, then the company's own homepage, and sends nothing but the domain. Icons already in the
file are kept. It lists who is still missing: a row without an icon shows the company's first letter, so find those by hand.
Check a few by eye. An icon service can answer with a stand-in picture.
"""
import argparse, base64, concurrent.futures as cf, html, json, re, urllib.request
from pathlib import Path
from urllib.parse import urljoin

UA = "tam-builder-icon-reader/1.0 (reads one public icon per company)"
KINDS = [(b"\x89PNG", "png"), (b"\x00\x00\x01\x00", "x-icon"), (b"\xff\xd8\xff", "jpeg"), (b"GIF8", "gif"), (b"RIFF", "webp")]
MAX = 60_000                                        # bytes; a bigger file is a logo or a photo


def read(url, limit):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=12) as r:
        return r.read(limit + 1)


def embed(raw):
    """A data: URI, or None when this is not a small picture. SVG is left out: it can carry script."""
    kind = next((k for magic, k in KINDS if raw.startswith(magic) and (k != "webp" or raw[8:12] == b"WEBP")), None)
    return f"data:image/{kind};base64,{base64.b64encode(raw).decode()}" if kind and 100 < len(raw) <= MAX else None


def candidates(domain):
    yield f"https://icons.duckduckgo.com/ip3/{domain}.ico"
    home = f"https://{domain}/"
    links = [t for t in re.findall(r"<link\b[^>]*>", read(home, 400_000).decode("utf-8", "replace"), re.I) if re.search(r"rel=(?:[\"'][^\"']*icon|\S*icon)", t, re.I)]
    for t in sorted(links, key=lambda t: "apple" not in t)[:4]:
        m = re.search(r"href=(?:[\"']([^\"']+)|([^\s>\"']+))", t)
        url = urljoin(home, html.unescape(m[1] or m[2])) if m else ""
        if re.match(r"https?://", url):             # a page must not point this script at a local file
            yield url


def icon(domain):
    tries = candidates(domain)
    while True:
        try:
            got = embed(read(next(tries), MAX))
        except StopIteration:
            return domain, None
        except Exception:                           # refused, missing or slow: try the next place
            continue
        if got:
            return domain, got


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--accounts", required=True, type=Path); ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    have = json.loads(a.out.read_text(encoding="utf-8")) if a.out.exists() else {}
    domains = {re.sub(r"^www\.", "", x["domain"].lower()) for x in json.loads(a.accounts.read_text(encoding="utf-8"))["accounts"] if x.get("domain")}
    # .example domains are reserved for invented companies: there is nothing to ask for
    with cf.ThreadPoolExecutor(6) as pool:
        got = dict(pool.map(icon, sorted(d for d in domains - set(have) if not d.endswith(".example"))))
    have.update({d: u for d, u in got.items() if u})
    a.out.write_text(json.dumps(have, indent=0) + "\n", encoding="utf-8")
    print(f"{len(domains & set(have))} of {len(domains)} icons. Missing: {', '.join(sorted(domains - set(have))) or 'none'}")


if __name__ == "__main__":
    main()
