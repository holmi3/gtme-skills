/* The account page: the town, the work-order rows and the open ticket. The drawing kit (STREET) is above. */
(() => {
const S = STREET, P = S.P, esc = TAM.esc, D = TAM.data;
const hue = {leader: P.tomato, merger: P.blue, hiring: P.leaf, phone: P.butter, none: P.stone};
const TRADE = {'Heating and cooling': 'hvac', 'Plumbing': 'plumbing', 'Electrical': 'electrical', 'Multi-trade': 'multi_trade', 'Roofing': 'roofing'};
const CREW = {'150 or more': 53, '75 to 149': 43, '25 to 74': 34, '8 to 24': 25, 'Under 8': 20, 'Not found': 30};
const WIDE = [['Heating and cooling', 'Electrical'], ['Plumbing', 'Multi-trade', 'Roofing']], MID = [['Heating and cooling'], ['Plumbing', 'Roofing'], ['Electrical', 'Multi-trade']], SLIM = D.groups.map(g => [g]).sort((a, b) => Object.keys(TRADE).indexOf(a[0]) - Object.keys(TRADE).indexOf(b[0]));
const PLAIN = /^(heating|air|comfort|home|climate|mechanical|plumbing|drain|rooter|pipeworks|electric|wiring|services|roofing|works|pros|&)$/i;
const short = n => { const out = []; for (const w of n.split(' ')) { if (out.length && PLAIN.test(w) || out.length === 2) break; out.push(w); } return out.join(' '); };
const ROAD = 34, WALK = 8;
let lots = [], rows = [], still = null, sig = '', last = 0, geo = {}, vans = [];

/* every contractor keeps its lot; only the height, the wall and the lights change */
function layout({w, h, accounts}) {
  const plan = w >= 1000 ? WIDE : w >= 620 ? MID : SLIM, strip = document.querySelector('.key'), key = strip.offsetHeight + 10, rh = (h - key) / plan.length, wide = Math.min(w, 1448), pad = parseFloat(getComputedStyle(strip).paddingLeft) - 6;
  const u = Math.max(.72, Math.min(1.15, rh / 226)), head = 27 * u, max = rh - ROAD - WALK - head; geo = {w, h, u, max, key, rh, scale: max / 100, x0: (w - wide) / 2 + pad, x1: (w + wide) / 2 - pad};
  lots = []; rows = plan.map((groups, i) => { const ground = key + rh * (i + 1) - ROAD - WALK, blocks = groups.map(g => ({g, list: accounts.filter(a => a.group === g).map(a => ({a, k: S.seed('lot' + a.id + 'c')()})).sort((p, q) => p.k - q.k).map(p => p.a)}));
    const gap = w >= 1000 ? 5 : w >= 620 ? 4 : 2.5, corner = w >= 1000 ? 52 : w >= 620 ? 44 : 30, sum = blocks.reduce((s, b) => s + b.list.reduce((t, a) => t + CREW[a.facets.crew], 0) + (b.list.length - 1) * 0, 0), n = blocks.reduce((s, b) => s + b.list.length, 0), k = Math.min(1.24, (geo.x1 - geo.x0 - corner * blocks.length - gap * n) / sum);
    let x = geo.x0; for (const b of blocks) { b.x = x; b.pole = x + corner * .42; x += corner; for (const a of b.list) { const bw = CREW[a.facets.crew] * k; lots.push({a, x, w: bw, row: i, gap}); a._lot = lots[lots.length - 1]; x += bw + gap; } }
    return {ground, blocks, end: x}; });
  still = null; sig = ''; vans = rows.map((r, i) => vans[i]?.n === rows.length ? {...vans[i], x: Math.min(vans[i].x, w)} : {x: -60 - i * 50, dir: 1, n: rows.length});
}
const want = a => a.held === 'out' ? 9 / geo.scale * geo.u : a.held ? 42 : a.total;
function backdrop(c) { /* the rest of town, far away */
  rows.forEach((r, i) => { const top = i ? rows[i - 1].ground + WALK + ROAD : 0; if (i) { c.fillStyle = i % 2 ? '#CFE8F6' : '#DFF1FB'; c.fillRect(0, top, geo.w, r.ground - top); }
    const rnd = S.seed('far' + i); c.fillStyle = i % 2 ? '#BEDDEF' : '#CDE6F4'; for (let x = -10; x < geo.w; ) { const w = (18 + rnd() * 34) * geo.u, h = (.16 + rnd() * .34) * geo.max; c.fillRect(x, r.ground - h, w, h); if (rnd() > .6) { c.beginPath(); c.moveTo(x, r.ground - h); c.lineTo(x + w / 2, r.ground - h - w * .4); c.lineTo(x + w, r.ground - h); c.fill(); } x += w + (rnd() > .7 ? 14 * geo.u : 0); } });
  const y = rows[0].ground - geo.max; for (const [x, dy, s] of [[.09, 22, .95], [.37, 6, 1.15], [.66, 26, .9], [.9, 10, 1.1]]) S.cloud(c, geo.w * x, y + dy, s * geo.u); }
function wires(c, cut) { rows.forEach(r => { const poles = [...r.blocks.map(b => b.pole), r.end + 6]; for (const [k, lw] of [['hot', 1.7], ['warm', 1.2]]) { const y = r.ground - cut[k] * geo.scale; c.beginPath(); c.moveTo(0, y); c.lineTo(geo.w, y); c.strokeStyle = k === 'hot' ? P.ink : '#4F6E89'; c.lineWidth = lw; c.stroke(); } r.poles = poles; }); }
function pole(c, x, r, cut) { const u = geo.u, y = k => r.ground - cut[k] * geo.scale; S.line(c, [[x, r.ground], [x, y('hot') - 9 * u]], '#6A4B35', 3.4 * u); for (const k of ['hot', 'warm']) { S.line(c, [[x - 9 * u, y(k) + 2], [x + 9 * u, y(k) + 2]], '#6A4B35', 2.6 * u); } }
function town(c, s, grow) {
  const {u, scale} = geo; backdrop(c); wires(c, s.cut);
  rows.forEach(r => r.blocks.forEach(b => pole(c, b.pole, r, s.cut)));
  if (geo.x0 > 60) rows.forEach((r, i) => { for (let x = geo.x0 - 26, j = 0; x > -20; x -= 38 + (j % 3) * 14, j++) { S.tree(c, x, r.ground, u, (j + i) % 3); S.tree(c, geo.w - x, r.ground, u, (j + i + 1) % 3); } });
  rows.forEach((r, i) => r.blocks.forEach(b => S.tree(c, b.pole + 14 * u, r.ground, u * .8, i ? 0 : 2)));
  rows.forEach((r, i) => { for (let x = r.end + 14, j = 0; x < geo.x1; x += 22 + (j * 7) % 17, j++) S.tree(c, x, r.ground, u * [1, .78, 1.12][j % 3], (i + j * 2) % 3); });
  for (const l of lots) { const {a} = l, on = s.match(a), k = grow(l), h = Math.max(4, a._h * scale * k), hot = a.tier === 'hot', nm = hot && l.w > 25 * u && h > 100 * u ? short(a.name) : '';
    S.building(c, {x: l.x, y: rows[l.row].ground, w: l.w, h, u, trade: TRADE[a.group], hue: hue[a.tag], paint: a.held === 'out' ? 'lot' : a.held ? 'frame' : !on ? 'line' : a.tier === 'cold' ? 'trim' : 'full', line: !on, seed: a.id, lit: hot ? .55 : 0, name: nm}); }
  rows.forEach((r, i) => { c.fillStyle = '#EAF1F5'; c.fillRect(0, r.ground, geo.w, WALK); c.fillStyle = P.road; c.fillRect(0, r.ground + WALK, geo.w, ROAD); S.line(c, [[0, r.ground], [geo.w, r.ground]], P.ink, 1.6); S.line(c, [[0, r.ground + WALK], [geo.w, r.ground + WALK]], P.ink, 1.6);
    const y = r.ground + WALK + ROAD - 9; c.textAlign = 'left'; c.textBaseline = 'alphabetic'; const words = r.blocks.map(b => { c.font = '700 15px Overpass'; const w = c.measureText(b.g).width; c.fillStyle = '#fff'; c.fillText(b.g, b.x + 6, y); c.font = '400 15px Overpass'; c.fillStyle = '#BFD6E6'; const t = `${b.list.filter(s.match).length} ${b.list.filter(s.match).length === 1 ? 'shop' : 'shops'}`; c.fillText(t, b.x + 13 + w, y); return [b.x - 8, b.x + 26 + w + c.measureText(t).width]; });
    c.fillStyle = '#8FB0C6'; for (let x = 6; x < geo.w; x += 40) if (!words.some(([p, q]) => x + 20 > p && x < q)) c.fillRect(x, y - 6, 20, 2); });
  const near = Math.max(0, (26 - (s.cut.hot - s.cut.warm) * scale) / 2); /* keep the two numbers apart when the cut-offs sit close */
  rows.forEach(r => r.blocks.forEach(b => { for (const k of ['hot', 'warm']) S.plate(c, b.pole, r.ground - s.cut[k] * scale + (k === 'hot' ? -near : near), String(s.cut[k]), 13, {fill: k === 'hot' ? P.ink : '#fff', ink: k === 'hot' ? '#fff' : P.ink, edge: k === 'hot' ? '#fff' : P.ink}); })); }

TAM.picture({
  label: 'Streets of buildings. Each building is one contractor and each street is a trade. The taller the building, the higher the score; the wider it is, the bigger the crew. Wall color shows the reason to call. Power lines hang at the tier cut-offs. The list below holds the same accounts.',
  ms: 1500, live: true, layout,
  at(a) { const l = a._lot; return {x: l.x + l.w / 2, y: rows[l.row].ground - Math.max(6, (a._h ?? want(a)) * geo.scale * .45)}; },
  hit(x, y) { return lots.find(l => { const g = rows[l.row].ground; return x >= l.x - l.gap / 2 && x < l.x + l.w + l.gap / 2 && y <= g + WALK + 14 && y >= g - Math.max(26, l.a._h * geo.scale) - 24 * geo.u; })?.a || null; },
  draw(c, s) { if (!c || !rows.length) return;
    const calm = s.time === 0, dt = calm ? 1 : Math.min(.1, (s.time - last) / 1000); last = s.time; let moving = s.t < 1;
    for (const {a} of lots) { const to = want(a); if (a._h === undefined || calm) a._h = to; else if (Math.abs(to - a._h) > .05) { a._h += (to - a._h) * (1 - Math.exp(-dt * 11)); moving = true; } else a._h = to; }
    const now = JSON.stringify([s.cut, s.w, lots.map(l => l.a.tier[0] + (s.match(l.a) ? 1 : 0)).join('')]);
    if (moving || now !== sig || !still) { still ??= document.createElement('canvas'); const d = Math.min(2, devicePixelRatio || 1); still.width = s.w * d; still.height = s.h * d; const b = still.getContext('2d'); b.scale(d, d); town(b, s, l => S.ease(Math.max(0, Math.min(1, (s.t - .55 * (l.x / geo.w)) / .45)))); sig = moving ? '' : now; }
    c.drawImage(still, 0, 0, s.w, s.h);
    /* one van a street: it waits at the best account and drives to the one you point at */
    rows.forEach((r, i) => { const v = vans[i], best = s.accounts.find(a => a._lot.row === i && a.total !== null && s.match(a)), go = s.hot && s.hot._lot.row === i ? s.hot : best; if (go) { const to = go._lot.x + go._lot.w / 2, gap = to - v.x; if (calm) v.x = to; else if (Math.abs(gap) > .5) { v.x += Math.sign(gap) * Math.min(Math.abs(gap), Math.max(26, Math.min(1500, Math.abs(gap) * 5)) * dt); if (Math.abs(gap) > 3) v.dir = Math.sign(gap); } }
      S.van(c, v.x, r.ground + WALK + 12, 1.12 * geo.u, {dir: v.dir}); });
    if (s.hot) { const l = s.hot._lot, g = rows[l.row].ground, h = Math.max(12 * geo.u, s.hot._h * geo.scale) + 3; c.lineJoin = 'round'; c.strokeStyle = '#fff'; c.lineWidth = 7; c.strokeRect(l.x - 3.5, g - h, l.w + 7, h); c.strokeStyle = P.ink; c.lineWidth = 3; c.strokeRect(l.x - 3.5, g - h, l.w + 7, h); }
  },
});

/* ---- rows and the open ticket ---- */
const T = TAM.templates, no = n => String(n).padStart(3, '0');
const HOUSE = '<svg class="dot" viewBox="0 0 18 18" aria-hidden="true"><path d="M2 16.500V7L9 1.500 16 7v9.500z" fill="var(--c)" stroke="currentColor" stroke-width="1.600" stroke-linejoin="round"/><path d="M7 16.500V11h4v5.500" fill="currentColor"/></svg>';
T.tag = (t, n) => `${HOUSE}<span class="t">${esc(t.label)}</span> <span class="n">${n}</span>`;
T.tier = (t, n) => { const c = TAM.state.cut, i = D.tiers.indexOf(t); return `<span class="n">${n}</span><span class="t">${esc(t.label)}</span><span class="r">${i < 0 ? esc(t.note) : i === 0 ? `${c.hot} and up` : i === 1 ? `${c.warm} to ${c.hot - 1}` : `under ${c.warm}`}</span>`; };
const row = T.row; T.row = a => a.held ? row(a).replace(`>${esc(TAM.tagOf(a.tag).label)}<`, `>${esc(a.held === 'out' ? a.note : 'Not scored yet')}<`) : row(a);
T.icon = a => `<span class="icon"><img src="${esc(a.icon)}" alt=""></span>`;
const box = (name, title, body) => body ? `<section class="cell ${name}"><header>${title}</header>${body}</section>` : '';
T.detail = a => { const e = a.evidence[0], y = e && T.when(e, a);
  return `<div class="spine" aria-hidden="true"><span>Work order ${no(a.rank)}</span></div><div class="form">` +
    `<section class="cell said"><header>In their own words</header>${T.quote(e, a)}</section>` +
    `<section class="cell matters"><header>${esc(TAM.tierOf(a.held)?.matters || `Why it matters to ${D.seller}`)}</header><p>${esc(a.why_seller)}</p>${a.owner ? `<p class="owner"><b>Start with the ${esc(a.owner)}.</b> <small>${esc(a.owner_basis[0].toUpperCase() + a.owner_basis.slice(1))}.</small></p>` : ''}${a.note ? `<p class="note">${esc(a.note)}</p>` : ''}</section>` +
    (a.held ? '' : `<div class="parts">${D.parts.map(p => T.part(p, a)).join('')}</div>`) + (y ? `<div class="cell dated${a.evidence.length < 2 ? ' only' : ''}">${y}</div>` : '') + (a.evidence.length > 1 ? `<div class="cell also">${T.more(a)}</div>` : '') + '</div>'; };

/* ---- the key: five small lots, drawn by the same hand ---- */
function key() { document.querySelectorAll('#read canvas').forEach(el => { const k = el.dataset.b, d = Math.min(2, devicePixelRatio || 1); const tall = {hot: 90, warm: 76, cold: 68, frame: 52, lot: 20}[k]; el.style.height = tall + 'px'; el.width = 76 * d; el.height = tall * d; const c = el.getContext('2d'); c.scale(d, d); const g = tall - 3;
  if (k === 'hot' || k === 'warm') S.line(c, [[0, g - (k === 'hot' ? 62 : 48)], [76, g - (k === 'hot' ? 62 : 48)]], P.ink, 1.3);
  S.building(c, {x: 17, y: g, w: 42, h: {hot: 74, warm: 56, cold: 40, frame: 40, lot: 10}[k], u: 1, trade: {hot: 'hvac', warm: 'multi_trade', cold: 'plumbing'}[k] || 'hvac', hue: {hot: P.tomato, warm: P.leaf}[k] || P.blue, paint: {cold: 'trim', frame: 'frame', lot: 'lot'}[k] || 'full', seed: 'key' + k, lit: k === 'hot' ? .55 : 0, name: k === 'hot' ? 'Name' : ''}); S.line(c, [[4, g], [72, g]], P.ink, 1.6); }); }

/* ---- the end of the road ---- */
function curb() { const el = document.getElementById('curb'), d = Math.min(2, devicePixelRatio || 1), w = el.clientWidth, h = el.clientHeight; el.width = w * d; el.height = h * d; const c = el.getContext('2d'); c.scale(d, d); const g = h - 46, u = 1.5, r = S.seed('curb');
  S.cloud(c, w * .2, 52, 1.3); S.cloud(c, w * .71, 44, 1.7); const mid = Math.min(w, 1448), x1 = (w + mid) / 2 - 40; let x = (w - mid) / 2 + (w > 700 ? 36 : 14); const kinds = [['roofing', 'stone', 64, 'full'], ['tree', 0], ['hvac', 'tomato', 72, 'trim'], ['tree', 2], ['tree', 0], ['roofing', 'blue', 58, 'trim'], ['tree', 2], ['multi_trade', 'butter', 66, 'full'], ['tree', 0], ['tree', 2], ['tree', 0]];
  for (let i = 0; x < x1 - 70; i++) { const [t, a, hh, p] = kinds[i % kinds.length]; if (t === 'tree') { S.tree(c, x + 12, g, u * (.8 + r() * .5), a); x += 34; } else { S.building(c, {x, y: g, w: 74, h: hh, u, trade: t, hue: P[a], paint: p, seed: 'end' + x, lit: .5}); x += 86; } }
  c.fillStyle = '#EAF1F5'; c.fillRect(0, g, w, 9); c.fillStyle = P.road; c.fillRect(0, g + 9, w, 60); S.line(c, [[0, g], [w, g]], P.ink, 2); S.line(c, [[0, g + 9], [w, g + 9]], P.ink, 2); c.fillStyle = '#8FB0C6'; for (let i = 8; i < w; i += 60) c.fillRect(i, h - 8, 30, 3); S.van(c, w > 700 ? w * .8 : w - 80, g + 26, 2.5, {name: 'Dispatchly'}); }
document.fonts.ready.then(() => Promise.all([...document.fonts].map(f => f.load().catch(() => 0)))).then(() => { curb(); key(); }); let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(curb, 90); });
})();
