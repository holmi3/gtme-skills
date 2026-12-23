"""marks.py: one small invented favicon per company, drawn on a 32 by 32 grid. make.py turns each into an SVG data URI.

An entry is (frame, frame color, drawing). Frames: s square, r rounded, q very rounded, c circle, h hexagon, n none.
Every drawing is used once, and each fits its company's name or trade.
"""
from math import cos, pi, sin

p = lambda d, f, x="": f"<path d='{d}' fill='{f}'{x}/>"                                     # filled shape
l = lambda d, k, w=3, x=" stroke-linecap='round' stroke-linejoin='round'": f"<path d='{d}' fill='none' stroke='{k}' stroke-width='{w}'{x}/>"   # drawn line
b = lambda d, k, w=3: l(d, k, w, "")                                                        # drawn line, square ends
o = lambda x, y, r, f: f"<circle cx='{x}' cy='{y}' r='{r}' fill='{f}'/>"
g = lambda x, y, r, k, w=3: f"<circle cx='{x}' cy='{y}' r='{r}' fill='none' stroke='{k}' stroke-width='{w}'/>"
e = lambda x, y, rx, ry, f, t=0: f"<ellipse cx='{x}' cy='{y}' rx='{rx}' ry='{ry}' fill='{f}' transform='rotate({t} {x} {y})'/>"
v = lambda x, y, rx, ry, k, w=2.5, t=0: f"<ellipse cx='{x}' cy='{y}' rx='{rx}' ry='{ry}' fill='none' stroke='{k}' stroke-width='{w}' transform='rotate({t} {x} {y})'/>"
q = lambda x, y, w, h, f, r=0: f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{f}'{f' rx={chr(39)}{r}{chr(39)}' if r else ''}/>"
ring = lambda n, r, at=0: [(round(16 + r * cos(2 * pi * i / n + at), 1), round(16 + r * sin(2 * pi * i / n + at), 1)) for i in range(n)]

FRAMES = {"s": "<rect width='32' height='32' fill='{0}'/>", "r": "<rect width='32' height='32' rx='6' fill='{0}'/>", "q": "<rect width='32' height='32' rx='11' fill='{0}'/>",
          "c": "<circle cx='16' cy='16' r='16' fill='{0}'/>", "h": "<path d='M16 0 30 8v16l-14 8L2 24V8z' fill='{0}'/>", "n": ""}

MARKS = {
 # ---- software
 "Quillmark": ("s", "#ffffff", p("M27 4C14 4 7 11 7 23c12 1 19-6 20-19z", "#3d3bd9") + l("M4 28 19 13", "#1d1a6b", 2)),
 "Stackharbor": ("n", "", p("M16 3 30 10.500 16 18 2 10.500z", "#5fe0c5") + b("M2.500 16 16 23l13.500-7M2.500 21.500 16 28.500l13.500-7", "#2fa892", 3)),
 "Hollowell": ("s", "#121212", b("M6.500 6.500h6v6.500h7V6.500h6v19h-6V19h-7v6.500h-6z", "#c8f542", 2.2)),
 "Shiftlark": ("c", "#ffcf33", p("M5 12l6-1c1-4 6-5 9-2 1 5 4 9 8 12l-8 1-2 5-2-4C9 22 8 17 9 14z", "#1c2b59") + o(13.5, 11.5, 1.1, "#ffcf33")),
 "Quenbrook Software": ("r", "#efe9ff", g(15, 15, 8, "#6a35c9", 5) + l("M17 19c3 0 3 6 9 6", "#25b7d3", 4)),
 "Rotaplan": ("n", "", "".join(p("M16 16V3c6 0 9 4 9 8z", f, f" transform='rotate({a} 16 16)'") for a, f in ((0, "#ff7a59"), (90, "#ffd166"), (180, "#ff7a59"), (270, "#ffd166")))),
 "Mapleforge": ("s", "#fff4ee", p("M16 3l3 6 4-2-1 7 6-2-2 5 3 2-8 5v2l-4-1v5h-2v-5l-4 1v-2l-8-5 3-2-2-5 6 2-1-7 4 2z", "#d3222a")),
 "Ferrous Labs": ("s", "#2c3138", q(2.5, 2.5, 27, 27, "#e8692c") + b("M8 24V9.500h8M8 16.500h6.500", "#2c3138", 3.2) + b("M18 19.500h7.200a3.800 3.800 0 1 0-1.400 3.400", "#2c3138", 2.4)),
 "Brambleworks": ("n", "", "".join(o(x, y, 4.2, f) for x, y, f in ((10, 15, "#b36bff"), (16, 13.5, "#8d3fe0"), (22, 15, "#b36bff"), (13, 20.5, "#8d3fe0"), (19, 20.5, "#b36bff"), (16, 26, "#8d3fe0"))) + p("M16 10c-6 1-8-2-8-5 4-1 7 1 8 5 1-4 4-6 8-5 0 3-2 6-8 5z", "#6fd36a")),
 "Gantrypoint": ("s", "#ffc400", b("M4 9h24M8 9v19M24 9v19", "#171717", 3) + b("M16 9v7", "#171717", 2) + l("M16 16.500a3.500 3.500 0 1 1-3.500 3.500", "#171717", 2.6)),
 "Tenterhook": ("q", "#0c7c7c", l("M18 5v14a6 6 0 1 1-12 0l4 1M18 5h7", "#ffe9c7", 3.6)),
 "Quorumly": ("n", "", "".join(o(x, y, 3.4, "#ffffff" if i < 5 else "#6f8cff") for i, (x, y) in enumerate(ring(8, 11.5, -pi / 2))) + o(16, 16, 4, "#6f8cff")),
 "Clauseworth": ("s", "#1f3d36", p("M15 6h10v3h-2v17h-3V9h-2.500v17h-3v-9.200A5.500 5.500 0 0 1 15 6z", "#f3e6c4")),
 "Gullwick Systems": ("c", "#dff1f8", l("M4 14c5-4 9-2 12 5 3-7 7-9 12-5", "#0b4a6f", 3.4) + p("M13.500 18.500h5L16 24z", "#ff9d2e")),
 "Cobblestack": ("s", "#31403a", e(16, 24.5, 11, 4.2, "#a9b7a4") + e(16.5, 16.5, 8, 3.8, "#d9dfc9") + e(15.5, 9, 5, 3.4, "#ffffff")),
 "Ticketfen": ("s", "#ffffff", p("M3 9h26v4.500a2.700 2.700 0 0 0 0 5.400V23H3v-4.100a2.700 2.700 0 0 0 0-5.400z", "#e5306d", " transform='rotate(-18 16 16)'") + l("M18 9.500l3 9.500", "#ffffff", 1.8, " stroke-dasharray='2.200 2.200'")),
 "Trowelwise": ("r", "#d9572b", p("M4 28 7 11.500 20.500 25z", "#fff3e4") + l("M13 19l4.500-4.500V11l3-.5", "#fff3e4", 2) + l("M21 11l5.500-5.500", "#5b1f0c", 5)),
 "Sandgrove": ("s", "#f7dfb5", l("M16 28V6", "#2b7a4b", 5.5) + l("M16 20h-7v-6M16 17h7v-7", "#2b7a4b", 3.8)),
 "Yardarm Software": ("n", "", p("M17 3v20h11C27 14 23 7 17 3z", "#ffffff") + p("M14 8v15H5c1-6 4-11 9-15z", "#ff6b57") + l("M4 28h24", "#7fd0ff", 3)),
 "Osierworks": ("s", "#6e4a22", "".join(q(x, y, 8, 4, "#e9c98a", 1.5) for x, y in ((3, 4), (20, 4), (11.5, 14), (3, 24), (20, 24))) + "".join(q(x, y, 4, 8, "#c6964c", 1.5) for x, y in ((13.5, 3.5), (5, 12), (22, 12), (13.5, 20.5)))),
 "Harrowgate Apps": ("r", "#17171f", "".join(q(x, y, 6, 6, "#ff5fa2" if (x, y) == (20.5, 5.5) else "#5b5b75", 1.5) for x in (5.5, 13, 20.5) for y in (5.5, 13, 20.5))),
 "Plumbob": ("s", "#fff27a", b("M16 0v11", "#22242a", 2) + p("M10.500 11h11v5L16 29l-5.500-13z", "#22242a")),
 "Bindery One": ("n", "", p("M15 8C11 5 6 5 2 6v19c4-1 9-1 13 2zM17 8c4-3 9-3 13-2v19c-4-1-9-1-13 2z", "#f5efe2") + p("M23 3h4v12l-2-2-2 2z", "#ff4d4d")),
 "Latchford": ("s", "#e4e7ea", b("M9 5v20h15", "#30455c", 6) + o(22, 11, 3.6, "#e2a100")),
 "Pebblepoint": ("n", "", p("M16 2c7 0 11 5 11 11 0 7-7 11-11 17C12 24 5 20 5 13 5 7 9 2 16 2z", "#9fd4b1") + o(16, 12.5, 4.3, "#234a35")),
 "Marlowdesk": ("n", "", p("M3 5h26v18H16l-7 6v-6H3z", "#4fc3ff") + l("M10 13c2 5 10 5 12 0", "#0a2f4a", 2.8)),
 "Pinfold": ("s", "#7dbb5a", "".join(o(x, y, 5, "#ffffff") for x, y in ((11, 14), (17, 11.5), (22, 15), (19, 19), (13, 19))) + e(8, 16, 3.2, 4.2, "#22262b", 20) + b("M14 23v5M20 23v5", "#22262b", 2.4)),
 "Glassline Analytics": ("c", "#0d3b66", l("M7 21l6-7 5 4 7-9", "#7ef0ff", 2.6) + "".join(o(x, y, 2.4, "#ffffff") for x, y in ((7, 21), (13, 14), (18, 18), (25, 9)))),
 "Wrenfield": ("s", "#5a3b8c", b("M4 8l6 16 6-13 6 13 6-16", "#ffd9f2", 4)),
 "Checksum House": ("s", "#f4f4f4", b("M24 11V7H8.500l8 9-8 9H24v-4", "#111111", 3.4)),
 # ---- finance
 "Lumen Ledger": ("s", "#10294d", p("M6 16a10 10 0 0 1 20 0z", "#ffd23f") + b("M5 20.500h22M5 25.500h14", "#ffffff", 2.6)),
 "Remitwell": ("s", "#1f5fe0", l("M5 11.500h19M18.500 5.500l6 6-6 6", "#ffffff", 3) + l("M27 21.500H9M14 16.500l-5.500 5 5.500 5", "#8ff0c0", 3)),
 "Twelvefold Pay": ("n", "", "".join(l(f"M{a[0]} {a[1]}L{z[0]} {z[1]}", "#ff9a3d" if i % 3 else "#ffffff", 2.8) for i, (a, z) in enumerate(zip(ring(12, 6.5), ring(12, 13.5))))),
 "Ashlar Credit": ("s", "#f3e3d3", "".join(q(x, y, w, 6.5, f) for x, y, w, f in ((3, 4, 12, "#a4442a"), (17, 4, 12, "#c96a4a"), (3, 12.7, 5, "#c96a4a"), (10, 12.7, 12, "#a4442a"), (24, 12.7, 5, "#a4442a"), (3, 21.4, 12, "#c96a4a"), (17, 21.4, 12, "#a4442a")))),
 "Garnet Street": ("s", "#ffffff", p("M9 5h14l6 8-13 15L3 13z", "#8e1230") + p("M11 13h10l-5 15zM9 5l2 8 5-8 5 8 2-8z", "#d63a5c")),
 "Penhithe": ("s", "#0f4a3c", p("M16 28 8 14l4-9h8l4 9z", "#e8c15a") + b("M16 28V16", "#0f4a3c", 1.8) + o(16, 14.5, 2.4, "#0f4a3c")),
 "Kitefin": ("s", "#bfe6ff", p("M19 3l8 9-13 8-3-11z", "#f0433a") + p("M19 3l-5 17-3-11z", "#a81f2c") + l("M14 20c-5 1-1 5-5 5-3 0-2 3-5 4", "#a81f2c", 2)),
 "Pennywharf": ("s", "#113b4a", o(16, 11.5, 8, "#d9824a") + g(16, 11.5, 5, "#f7c79b", 1.6) + l("M3 24c3-3 5-3 8 0s5 3 8 0 6-3 10 0", "#86d3e6", 2.8)),
 "Floatbridge": ("s", "#ffffff", b("M2 21h28", "#16324f", 3) + b("M4 21a12 13 0 0 1 24 0", "#f05a28", 3) + b("M10 21v-9M16 21V8M22 21v-9", "#f05a28", 1.8) + b("M2 26.500h28", "#9cc6e8", 2.4)),
 "Duesmark": ("n", "", p("M7 2h18v28l-9-7-9 7z", "#3ddc97") + l("M11.500 12l3.500 3.500L21 9", "#0b3b2a", 3)),
 "Halfcrown": ("s", "#2a1a4a", p("M4 25V9l6 6 6-9v19z", "#ffcc4d") + b("M16 7l6 8 5-5v14H16", "#ffcc4d", 2)),
 "Vaultmere": ("s", "#c9d1d9", g(16, 16, 10, "#26313d", 3) + b("M16 6v20M6 16h20M9 9l14 14M23 9 9 23", "#26313d", 1.8) + o(16, 16, 4, "#26313d")),
 "Tallyhoe": ("s", "#fbf6e9", l("M7 7v18M13 7v18M19 7v18M25 7v18", "#2e5e2e", 2.8) + l("M3 22 29 10", "#c33c2e", 2.8)),
 "Stowmere Freight Bank": ("s", "#0a5a8a", p("M4 19h24l-4 8H8z", "#ffffff") + q(8, 12, 5, 5.5, "#ffb52e") + q(14, 12, 5, 5.5, "#ff6f4d") + q(14, 5.5, 5, 5.5, "#ffb52e") + q(20, 12, 4, 5.5, "#8fe0c0")),
 "Underpost Insurance": ("s", "#ffe3ea", p("M3 16a13 12 0 0 1 26 0c-2-2-5-2-6.500 0-2-2-4.500-2-6.500 0-2-2-4.500-2-6.500 0C8 14 5 14 3 16z", "#c2185b") + l("M16 16v8.500a2.700 2.700 0 0 1-5.400 0", "#5a0b2b", 2.4)),
 "Coinbury": ("c", "#3a2a12", "".join(e(16, y, 8.5, 3.4, f) for y, f in ((22, "#c98a1b"), (19.5, "#ffd76a"), (16, "#c98a1b"), (13.5, "#ffd76a"), (10.5, "#c98a1b"), (8.5, "#ffe9a8")))),
 "Nettle Finance": ("r", "#d8f26b", b("M8.500 26V6.500l15 19V6", "#1f3a12", 5)),
 "Sablecrest": ("s", "#eceff3", p("M2 26 12 8l6 10 4-6 8 14z", "#15181d") + p("M12 8l3.500 6-2 1.500L12 14l-2 2-1.500-1.700z", "#eceff3")),
 # ---- marketplaces
 "Orbitcart": ("c", "#2f1b69", o(16, 16, 6, "#ff8ad1") + v(16, 16, 13, 4.6, "#ffffff", 2, -28) + o(26.5, 9, 2.4, "#ffe066")),
 "Parcelpine": ("s", "#1d6b45", p("M16 3l7 9h-3.500l5.500 7h-4l5 6H6l5-6H7l5.500-7H9z", "#ffffff") + q(14, 25, 4, 4.5, "#d9a066")),
 "Tidewater Markets": ("s", "#0077b6", "".join(l(f"M-1 {y}c4-5 8-5 11 0s7 5 11 0 8-5 12 0", f, 3) for y, f in ((9, "#caf0f8"), (16.5, "#ffffff"), (24, "#90e0ef")))),
 "Secondloft": ("s", "#f2c6a0", p("M8 6h16a2 2 0 0 1 2 2v7H6V8a2 2 0 0 1 2-2z", "#7a2e1d") + p("M3 14h5v5h16v-5h5v10H3z", "#a8432b") + b("M7 24v4M25 24v4", "#3d160d", 2.6)),
 "Grainbourse": ("s", "#4b3411", l("M16 29V8", "#f2c94c", 2) + "".join(e(16 + 5 * s, y, 2.5, 4.4, "#f2c94c", 38 * s) for y in (11, 17, 23) for s in (-1, 1)) + e(16, 5.5, 2.3, 3.8, "#f2c94c")),
 "Oxbow Commerce": ("q", "#e6f4ea", l("M2 9h11c10 0 12 3 12 8s-3 8-8 8-8-3-8-6 2-4 5-4", "#13795b", 4)),
 "Cargonest": ("n", "", q(2, 17, 13, 11, "#ff9f1c") + q(17, 17, 13, 11, "#2ec4b6") + q(9.5, 4, 13, 11, "#ffffff") + b("M13.500 5v9M18.500 5v9M6 18v9M11 18v9M21 18v9M26 18v9", "#2b1533", 1.2)),
 "Barrowgate": ("s", "#274c2b", b("M5 6v21M27 6v21M5 10h22M5 17h22M5 24h22M5 24 27 10", "#f6f1d5", 2.4)),
 "Rentledge": ("c", "#ff6f61", g(11.5, 12, 5, "#ffffff", 3.4) + l("M15 15.500 25 25M21 21l3-3", "#ffffff", 3.4)),
 "Juniper Rail": ("s", "#20303c", b("M12 3 6 29M20 3l6 26", "#ffffff", 2.4) + b("M11 8h10M9.500 14h13M8 20.500h16M6.500 27h19", "#f59e42", 2.6)),
 "Thimbleshop": ("n", "", o(16, 16, 14, "#ff9ec7") + g(16, 16, 10.5, "#c23b78", 1.6) + "".join(o(x, y, 2, "#7a1846") for x in (12.5, 19.5) for y in (12.5, 19.5))),
 "Hobbinet": ("s", "#b3261e", q(7, 6, 18, 15, "#fbe9c9", 3) + q(10, 9, 5, 5, "#b3261e") + q(17, 9, 5, 5, "#b3261e") + o(16, 17.5, 1.8, "#b3261e") + p("M5 22h22l-3 5H8z", "#241f1c")),
 "Stallfinder": ("n", "", "".join(p(f"M{x} 4h6v9a3 3 0 0 1-6 0z", f) for x, f in ((1, "#ff5a4f"), (7, "#ffffff"), (13, "#ff5a4f"), (19, "#ffffff"), (25, "#ff5a4f"))) + b("M5 18v10h22V18", "#ffd9a0", 3)),
 "Reelandrod": ("s", "#f2f7f9", p("M4 16c5-8 14-8 19-2l6-5v14l-6-5c-5 6-14 6-19-2z", "#2a7f9e") + o(10, 15, 1.7, "#f2f7f9") + l("M15 11.500c2 3 2 6 0 9", "#f2f7f9", 1.8)),
 "Gavelstone": ("s", "#efe6da", q(6, 8, 15, 8, "#6b3b1e", 1.5).replace("/>", " transform='rotate(-35 13 12)'/>") + l("M16 14l10 9", "#6b3b1e", 3.4) + q(4, 25, 16, 3.5, "#c08a57")),
 "Crateful": ("s", "#4a1029", p("M9 4h14c1 8-1 13-7 13S8 12 9 4z", "#ffd7de") + p("M9 9h14.200c-.5 5-2.700 8-7.200 8s-6.700-3-7-8z", "#e0315a") + b("M16 17v9M10.500 27h11", "#ffd7de", 2.4)),
 # ---- health
 "Carewick": ("s", "#fff1e6", p("M16 2c1 7 9 10 9 18a9 9 0 0 1-18 0c0-5 3-7 5-10 1 2 2 3 3 3 2-3 1-7 1-11z", "#ff6a3d") + p("M16 28a5 5 0 0 1-5-5c0-4 4-5 5-8 1 3 5 4 5 8a5 5 0 0 1-5 5z", "#ffc857")),
 "Auricle Health": ("q", "#5b4bdb", l("M10 13a7 7 0 1 1 13 4c-2 3-5 4-5 7a4 4 0 0 1-7 2", "#ffffff", 3) + l("M14 14a3 3 0 1 1 4 3.500", "#b9ffdd", 2.6)),
 "Claimsmere": ("n", "", p("M16 2l12 4v9c0 8-5 12-12 15C9 27 4 23 4 15V6z", "#8fb8ff") + p("M16 2l12 4v9c0 8-5 12-12 15z", "#3f6fe0")),
 "Pulsegrove": ("r", "#0b2b26", l("M2 17h7l3-9 5 17 4-12 2 4h7", "#3dffa2", 2.6)),
 "Linden Trials": ("c", "#eaf6d9", p("M16 27C6 20 5 13 8 9c3-3 7-2 8 2 1-4 5-5 8-2 3 4 2 11-8 18z", "#4f9a2f") + l("M16 28V13M16 20l4-4M16 22l-4-4", "#eaf6d9", 1.6)),
 "Tansy Health": ("n", "", "".join(o(x, y, 4.2, "#ffffff") for x, y in ring(6, 9)) + o(16, 16, 6, "#ffc800")),
 "Mendham Labs": ("s", "#dfe9ff", p("M13 4h6v8l7 13a2 2 0 0 1-2 3H8a2 2 0 0 1-2-3l7-13z", "#ffffff") + p("M10 18h12l4 7.500a2 2 0 0 1-2 2.500H8a2 2 0 0 1-2-2.500z", "#2f55d4") + b("M11 4h10", "#14235c", 2.6) + l("M13 5v7L6.500 25a2 2 0 0 0 1.500 3h16a2 2 0 0 0 1.500-3L19 12V5", "#14235c", 1.8)),
 "Vitalcote": ("s", "#ffffff", "<g transform='rotate(-40 16 16)'>" + p("M16 10h7a6 6 0 0 1 0 12h-7z", "#00a6a6") + p("M16 10H9a6 6 0 0 0 0 12h7z", "#ff7f50") + "</g>"),
 "Restwell Sleep": ("c", "#24305e", l("M5 14c5 7 17 7 22 0M10 19l-2 4M16 20.500V25M22 19l2 4", "#f8e9a1", 2.6)),
 "Bellwater": ("s", "#00b4d8", p("M16 3c5 7 9 11 9 16a9 9 0 0 1-18 0c0-5 4-9 9-16z", "#ffffff") + l("M12 20a4 4 0 0 0 4 4", "#00b4d8", 2.4)),
 "Ovalis": ("n", "", v(16, 16, 13.5, 8.5, "#ffb3a7", 3, -30) + e(16, 16, 7, 4, "#ff6b6b", -30)),
 "Dosegate": ("s", "#ffffff", p("M12 4h8v8h8v8h-8v8h-8v-8H4v-8h8z", "#12a150") + b("M16 10v12M10 16h12", "#ffffff", 2.4)),
 "Scriptwell": ("r", "#f6d6ff", p("M5 14h22c0 6-3 9-6 10l1 4H10l1-4c-3-1-6-4-6-10z", "#7b2d8b") + l("M17 13 24 4", "#7b2d8b", 3.4)),
 # ---- media
 "Larkrise": ("s", "#ff7f3f", "".join(b(f"M{x} 25V{t}", "#ffffff", 3) for x, t in ((5.5, 20), (10.7, 14), (16, 7), (21.300, 14), (26.500, 20)))),
 "Nightdesk News": ("s", "#0e1330", p("M20 4a12 12 0 1 0 8 18A11 11 0 0 1 20 4z", "#ffffff") + p("M25 7l1.200 3 3 1.200-3 1.200L25 15.500l-1.200-3.100-3-1.200 3-1.200z", "#ff4f64")),
 "Sundog Sports": ("s", "#2b2d42", o(16, 16, 5.5, "#ffd60a") + l("M7 7.500a12.500 12.500 0 0 0 0 17M25 7.500a12.500 12.500 0 0 1 0 17", "#ff9e00", 3)),
 "Quarterlight": ("s", "#1b4d5c", p("M15 4v11H4A11 11 0 0 1 15 4z", "#ffe9a3") + p("M17 4a11 11 0 0 1 11 11H17zM4 17h11v11A11 11 0 0 1 4 17zM17 17h11a11 11 0 0 1-11 11z", "#4b8696")),
 "Marquee and Vine": ("s", "#ffffff", p("M16 4 29 14H3z", "#7a1fa2") + p("M16 4l4 10h-8z", "#f48fb1") + p("M4 14h5v13H4zM23 14h5v13h-5z", "#7a1fa2") + p("M9 14h14v13h-3c0-6-2-8-4-9-2 1-4 3-4 9H9z", "#f48fb1")),
 "Broadsheet Nine": ("s", "#ffffff", q(0, 0, 32, 4, "#111111") + g(16, 14, 5, "#111111", 4.4) + b("M21 13c1 8-3 13-9.500 13.500", "#111111", 4.4)),
 "Driftwood Media": ("c", "#e8dcc6", p("M12 8.500 24 16l-12 7.500z", "#54402a") + l("M7 10v12", "#54402a", 2.6)),
 "Saltmarsh Media": ("s", "#cfe3cf", b("M9 30V13M16 30V9M23 30V15", "#3c5a3c", 1.8) + "".join(q(x, y, 4.4, 9, "#7a4a24", 2.2) for x, y in ((6.8, 7), (13.8, 3), (20.8, 9))) + l("M16 28c1-5 3-7 5-8M9 28c-1-4-2-5-4-6", "#3c5a3c", 1.8)),
}
