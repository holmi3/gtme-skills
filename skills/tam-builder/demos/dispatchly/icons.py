"""Small invented favicons for the 64 contractors: a shape, a mark and two or three flat colors each, as SVG data URIs."""
from urllib.parse import quote

BACK = {
    "o": '<circle cx="24" cy="24" r="22" fill="{a}"/>', "q": '<rect x="2" y="2" width="44" height="44" fill="{a}"/>', "r": '<rect x="2" y="2" width="44" height="44" rx="11" fill="{a}"/>',
    "s": '<path d="M4 4h40v22c0 10-9 16-20 20C13 42 4 36 4 26z" fill="{a}"/>', "h": '<path d="M24 1l20 11.5v23L24 47 4 35.500v-23z" fill="{a}"/>', "d": '<path d="M24 1l23 23-23 23L1 24z" fill="{a}"/>',
    "p": '<path d="M2 20L24 3l22 17v26H2z" fill="{a}"/>', "n": "", "c": '<circle cx="24" cy="24" r="22" fill="{a}"/><circle cx="24" cy="24" r="17.500" fill="none" stroke="{b}" stroke-width="2"/>', "b": '<rect x="1" y="9" width="46" height="30" rx="4" fill="{a}"/>',
}
MARK = {
    "flame": '<path d="M25 8c2 7 10 10 10 19a11 11 0 0 1-22 0c0-5 3-8 5-11 1 3 2 4 4 5 1-5 0-9 3-13z" fill="{b}"/><path d="M24 26c1 3 5 4 5 8a5 5 0 0 1-10 0c0-3 3-4 5-8z" fill="{c}"/>',
    "drop": '<path d="M24 8c6 9 11 14 11 20a11 11 0 0 1-22 0c0-6 5-11 11-20z" fill="{b}"/>', "twodrop": '<path d="M17 10c5 7 8 11 8 16a8 8 0 0 1-16 0c0-5 3-9 8-16z" fill="{b}"/><path d="M32 18c4 6 7 9 7 14a7 7 0 0 1-14 0c0-5 3-8 7-14z" fill="{c}"/>',
    "bolt": '<path d="M27 6L12 27h9l-2 15 17-22H26z" fill="{b}"/>', "ring": '<circle cx="24" cy="24" r="11" fill="none" stroke="{b}" stroke-width="6"/>', "half": '<path d="M24 11a13 13 0 0 1 0 26z" fill="{b}"/><path d="M24 11a13 13 0 0 0 0 26z" fill="{c}"/>',
    "roof": '<path d="M7 31L24 14l17 17" fill="none" stroke="{b}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>', "tworoof": '<path d="M8 28l16-14 16 14M12 37l12-11 12 11" fill="none" stroke="{b}" stroke-width="5" stroke-linejoin="miter"/>',
    "sun": '<circle cx="24" cy="24" r="8" fill="{b}"/><g stroke="{b}" stroke-width="3.500" stroke-linecap="round"><path d="M24 8v3M24 37v3M8 24h3M37 24h3M12.700 12.700l2 2M33.300 33.300l2 2M35.300 12.700l-2 2M14.700 33.300l-2 2"/></g>',
    "wave": '<path d="M8 20c5-6 11-6 16 0s11 6 16 0M8 31c5-6 11-6 16 0s11 6 16 0" fill="none" stroke="{b}" stroke-width="5" stroke-linecap="round"/>', "bars": '<path d="M12 36V24M20 36V13M28 36V19M36 36V27" stroke="{b}" stroke-width="5.500"/>',
    "leaf": '<path d="M38 10C20 9 10 17 10 28c0 5 3 9 7 10 13 1 21-10 21-28z" fill="{b}"/><path d="M12 38c5-9 11-15 18-19" stroke="{c}" stroke-width="3" fill="none"/>', "star": '<path d="M24 8l5 11 12 1-9 8 3 12-11-6-11 6 3-12-9-8 12-1z" fill="{b}"/>',
    "wrench": '<path d="M33 9a9 9 0 0 0-10 12L10 34l4 5 14-13a9 9 0 0 0 11-11l-6 5-5-1-1-5z" fill="{b}"/>', "bird": '<path d="M8 28c8 1 10-14 22-13 4 0 5 3 10 3-3 3-4 5-5 9-2 8-15 12-27 1z" fill="{b}"/><circle cx="31" cy="20" r="1.800" fill="{a}"/>',
    "moon": '<path d="M29 9a16 16 0 1 0 9 22A14 14 0 0 1 29 9z" fill="{b}"/>', "peak": '<path d="M5 37l13-22 8 13 5-7 12 16z" fill="{b}"/><path d="M18 15l5 8-5 3-5-3z" fill="{c}"/>',
    "tree": '<path d="M24 7l12 25H12z" fill="{b}"/><path d="M24 30v10" stroke="{b}" stroke-width="5"/>', "flower": '<g fill="{b}"><circle cx="24" cy="14" r="7"/><circle cx="34" cy="22" r="7"/><circle cx="30" cy="34" r="7"/><circle cx="18" cy="34" r="7"/><circle cx="14" cy="22" r="7"/></g><circle cx="24" cy="25" r="6" fill="{c}"/>',
    "tee": '<path d="M8 13h32v9H29v17H19V22H8z" fill="{b}"/>', "elbow": '<path d="M13 8v16a11 11 0 0 0 11 11h16" fill="none" stroke="{b}" stroke-width="9"/><path d="M7 11h12M37 29v12" stroke="{c}" stroke-width="5"/>', "nine": '<circle cx="24" cy="19" r="8.500" fill="none" stroke="{b}" stroke-width="6"/><path d="M32.500 19c0 10-4 17-13 21" fill="none" stroke="{b}" stroke-width="6"/>',
    "check": '<path d="M11 25l9 9 18-20" fill="none" stroke="{b}" stroke-width="7"/>', "grid": '<g fill="{b}"><path d="M11 11h11v11H11zM26 26h11v11H26z"/></g><g fill="{c}"><path d="M26 11h11v11H26zM11 26h11v11H11z"/></g>', "plug": '<path d="M16 8v9M32 8v9" stroke="{b}" stroke-width="5"/><path d="M11 17h26v5a13 13 0 0 1-26 0z" fill="{b}"/><path d="M24 34v8" stroke="{b}" stroke-width="5"/>',
    "north": '<path d="M24 7l12 31-12-8-12 8z" fill="{b}"/>', "bulb": '<path d="M24 7a13 13 0 0 1 7 24v3H17v-3a13 13 0 0 1 7-24z" fill="{b}"/><path d="M18 39h12" stroke="{b}" stroke-width="4"/>', "level": '<rect x="7" y="17" width="34" height="14" rx="3" fill="{b}"/><circle cx="24" cy="24" r="4.500" fill="{a}"/>', "river": '<path d="M16 5c12 9-8 14 2 22 6 5 12 8 10 16M28 5c12 9-6 15 3 22 5 4 8 9 6 16" fill="none" stroke="{b}" stroke-width="4.500"/>',
    "flag": '<path d="M13 8v32" stroke="{b}" stroke-width="4"/><path d="M15 9l22 8-22 9z" fill="{b}"/>', "arrow": '<path d="M9 24h25M25 12l12 12-12 12" fill="none" stroke="{b}" stroke-width="6"/>', "bell": '<path d="M10 34c4-3 4-7 4-13a10 10 0 0 1 20 0c0 6 0 10 4 13z" fill="{b}"/><circle cx="24" cy="38" r="3.500" fill="{b}"/>', "anchor": '<path d="M24 12v28M10 27c1 8 7 12 14 12s13-4 14-12M16 20h16" fill="none" stroke="{b}" stroke-width="4.500"/><circle cx="24" cy="9.500" r="4" fill="{b}"/>',
}
W, K, X = "#fff", "#17202b", "#f3efe6"
SET = {
    "Copperline Heating & Air": "s flame #7a2e12 #ff9a4d #fff", "Tallpine Comfort": "o tree #0f4d3a #cfe9a7 #fff", "Ambergate Air": "r moon #ffb020 #2b1b00 #fff", "Larkspur Home Comfort": "o flower #ece9ff #5b49c9 #ffcf3f", "Kettleby Heating": "r flame #1c1f26 #ff5a36 #ffd34d", "Osprey Bend Air": "o bird #0c5f86 #fff #fff",
    "Fennimore & Daughters Heating": "c star #8c1c2c #ffe9c9 #fff", "Halfmoon Climate": "q half #14213d #ffd25e #5677b5", "Stovepipe Hollow Heating": "h elbow #4a4f57 #d9dde2 #ff8a3c", "Nine Mile Comfort": "r nine #00736b #fff #fff", "Wexcombe Air": "q wave #0a58ca #fff #fff", "Bellwether Heating & Cooling": "o bell #b3261e #fff #fff",
    "Granger Creek Air": "p wave #3f6b35 #e9f5df #fff", "Pilot Light Mechanical": "d flame #20324f #6bc5ff #fff", "Thornbury Comfort": "s tee #6b3fa0 #fff #fff", "Juneberry Heating": "o twodrop #fbe3ea #a3154c #d9527f", "Coldwater Flats Air": "h wave #cfeefa #075a7d #fff",
    "Northgate Plumbing Co": "q north #0b3a75 #fff #fff", "Kettle Valley Plumbing": "o drop #e8f3dd #2c7a2f #fff", "Bluebell Plumbing": "r flower #3751d6 #dfe5ff #ffd34d", "Saltbox Plumbing": "p drop #2f4858 #fff #fff", "Ferrule & Flange": "h ring #c2410c #fff #fff", "Marlow Street Plumbing": "b wrench #1b1b1b #f6d44b #fff",
    "Tidebreak Drain & Sewer": "o wave #003f5c #46d0c1 #fff", "Cobbleway Rooter": "r grid #6d5a47 #efe2cf #cdb48f", "Sparrow Run Plumbing": "n bird #8a4b20 #8a4b20 #fff", "Old Mill Pipeworks": "o star #35524a #f2e6b8 #fff", "Wicklow Plumbing": "s drop #1d7a4d #fff #fff", "Threadgill Plumbing": "q tee #d7263d #fff #fff",
    "Gooseneck Plumbing": "o elbow #f2f2ee #23404f #d58936", "Basin & Main": "r half #0f766e #bdf1e8 #fff", "Brightwire Electric": "r bulb #ffd400 #1a1a1a #fff", "Ironleaf Electric": "h leaf #2a2d34 #9bd770 #2a2d34", "Foxglove Electric": "o flower #5e2a7e #f2b8e0 #fff",
    "Thistle Electric": "d bolt #7b2d8b #e6f7a1 #fff", "Lantern Hill Electric": "c bulb #113b3a #ffc857 #fff", "Copper Finch Electric": "r bird #b5562b #fff #fff", "Switchyard Electric": "q bars #ff6a13 #14171c #fff", "Harrow Lane Electric": "p bolt #274690 #fff #fff", "Ohmstead Electric": "o ring #ebe7dc #a4161a #fff",
    "Pennant Electric": "q flag #123c8c #ffcb2e #fff", "Dovetail Wiring": "r plug #3d5a40 #e8f1d4 #fff", "Kilnbrook Electric": "s bolt #a33b20 #ffe3b0 #fff", "Arcadia Flats Electric": "o sun #006d77 #ffd166 #fff",
    "Harborview Home Services": "o anchor #0a2f51 #fff #fff", "Meadowlark Home Pros": "r bird #f0b429 #3a2a00 #fff", "Silvercreek Services": "h river #5b6b7b #fff #fff", "Redfern Mechanical": "o leaf #b02a30 #ffe5dc #b02a30", "Hollow Oak Home Services": "c tree #4b3621 #d7e8a8 #fff", "Plumb & Level": "b level #ffd23f #163a5f #fff",
    "Three Fords Home": "q river #1f6f54 #d8f3e4 #fff", "Waypost Home Services": "d arrow #1746a2 #fff #fff", "Whitlow Row Home Services": "p check #9c2c77 #fff #fff", "Canterfield Home Services": "r roof #48604b #f7f1d6 #fff", "Everyday Works": "o check #ff7a59 #fff #fff", "Lockhaven Home Services": "s anchor #3b3f8f #dfe3ff #fff",
    "Riverbend Roofing": "q roof #0d5c75 #fff #fff", "Slate & Sparrow": "r tworoof #39424e #c8d3df #fff", "Highgable Roofing": "n tworoof #b8301f #b8301f #fff", "Weathervane Roofing": "o arrow #20639b #ffe08a #fff", "Copperhead Ridge Roofing": "h peak #8d3b1f #ffd9b8 #fff", "Tarleton Row Roofing": "b tworoof #2f6f3e #fff #fff",
    "Eavesmark Roofing": "p roof #d08c1d #2a1c00 #fff", "Northlight Roofing": "o star #101d42 #a8e6ff #fff",
}


def icon(name):
    back, mark, a, b, c = SET[name].split()
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">{BACK[back]}{MARK[mark]}</svg>'
    for k, v in (("{a}", a), ("{b}", b), ("{c}", c)):
        svg = svg.replace(k, v)
    return "data:image/svg+xml," + quote(svg, safe="/:=' <>\"").replace('"', "'").replace("<", "%3C").replace(">", "%3E")
