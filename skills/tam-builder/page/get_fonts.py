#!/usr/bin/env python3
"""get_fonts.py: fetch an open font from the Fontsource packages on npm into a company folder. Standard library only.

    python3 get_fonts.py <company-folder> "Work Sans" 400 600 [--italic]

Saves the latin woff2 files and the font's license in <company-folder>/fonts/ and prints the lines for design.json.
A company's own paid font is never copied from its site: pick the closest open one.
"""
import argparse, io, json, re, tarfile, urllib.request
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("folder", type=Path); ap.add_argument("family"); ap.add_argument("weights", nargs="+", type=int); ap.add_argument("--italic", action="store_true")
a = ap.parse_args()
slug, style = re.sub(r"\W+", "-", a.family.lower()).strip("-"), "italic" if a.italic else "normal"
get = lambda u: urllib.request.urlopen(u, timeout=60).read()
meta = json.loads(get(f"https://registry.npmjs.org/@fontsource/{slug}/latest"))
tar = tarfile.open(fileobj=io.BytesIO(get(meta["dist"]["tarball"])))
names, out = set(tar.getnames()), a.folder / "fonts"
out.mkdir(parents=True, exist_ok=True)
for w in a.weights:
    f = f"{slug}-latin-{w}-{style}.woff2"
    if f"package/files/{f}" not in names:
        have = sorted({int(m[1]) for n in names if (m := re.search(rf"-latin-(\d+)-{style}\.woff2$", n))})
        raise SystemExit(f"{a.family} has no {style} {w}; it has {have}")
    (out / f).write_bytes(tar.extractfile(f"package/files/{f}").read())
    print(json.dumps({"family": a.family, "weight": w, "style": style, "file": f}))
lic = next((n for n in names if n.lower().endswith("license")), None)
if lic:
    (out / f"LICENSE-{slug}.txt").write_bytes(tar.extractfile(lic).read())
print(f"license: {meta.get('license')}")
