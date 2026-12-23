/* Tracewell's board. One chip, one trace per account, grouped by industry. A trace runs higher the higher its score,
   its pad takes the color of the reason to call, and a company that published a data incident has a broken trace. */
(() => {
const T = TAM, D = T.data, C = {board: '#2b1533', hatch: '#412449', line: '#5a3a62', copper: '#dd8f5f', warm: '#ab6a63', cold: '#704666', off: '#472a51', gold: '#f0b879', silk: '#f4eff6', dim: '#c3b3ca', chip: '#1c0c23', fault: '#ff5130'};
const BODY = "'Stack Sans Text'", HEAD = "'Stack Sans Notch'", LOW = D.scale_min || 0, TAGC = {}, col = a => TAGC[a.tag] ??= T.css('--tag-' + a.tag);
let G = null, traces = [], byId = new Map(), moved = 0, last = {id: null, at: 0};

/* ---- routing ---- */
function layout({w, h, small, accounts}) {
  const flat = w < 620, groups = D.groups.map(g => ({name: g, list: accounts.filter(a => a.group === g).sort((x, y) => (y.total ?? (y.held === 'out' ? -2 : -1)) - (x.total ?? (x.held === 'out' ? -2 : -1)))}));
  const order = (flat ? ['Software', 'Finance', 'Marketplaces', 'Health', 'Media'] : ['Marketplaces', 'Finance', 'Software', 'Health', 'Media']).map(n => groups.find(g => g.name === n));
  const old = byId; traces = []; byId = new Map(); G = {w, h, flat, groups: order, n: accounts.length};
  if (flat) { const gap = 34, top = 6, pitch = (h - top - gap * order.length - 34) / accounts.length; let y = top; Object.assign(G, {pitch, x0: 48, x1: w - 14});
    for (const g of order) { y += gap; g.y0 = y - 4; const mid = y + g.list.length * pitch / 2; g.list.forEach((a, i) => { const ry = y + (i + .5) * pitch; traces.push({a, row: ry, pin: mid + (ry - mid) * .78}); }); y += g.list.length * pitch; g.y1 = y + 2; } G.bottom = y + 6; }
  else { const gap = Math.round(w * .022), left = 40, pitch = (w - left - 9 - gap * (order.length - 1)) / accounts.length, cw = Math.min(300, w * .27), bus = Math.max(2.9, Math.min(4.2, h * .0093)); let x = left;
    for (const g of order) { g.x0 = x - 2; for (const a of g.list) { traces.push({a, x: x + pitch / 2}); x += pitch; } g.x1 = x + 2; x += gap; }
    const cx = left + (w - left) / 2, cl = cx - cw / 2, cr = cx + cw / 2, L = traces.filter(t => t.x < cl + 17).reverse(), R = traces.filter(t => t.x > cr - 10), most = Math.max(L.length, R.length);
    const ch = most * bus + 22, cy = h - ch - 8; Object.assign(G, {pitch, bus, chip: {x: cl, y: cy, w: cw, h: ch}, base: cy - 24, top: 52, left});
    L.forEach((t, k) => { t.side = -1; t.bus = cy + 13 + k * bus; t.c = 9 + k * bus * .56; }); R.forEach((t, k) => { t.side = 1; t.bus = cy + 13 + k * bus; t.c = 9 + k * bus * .56; }); traces.forEach(t => t.side ??= 0); }
  for (const t of traces) { byId.set(t.a.id, t); t.v = old.get(t.a.id)?.v; }
}
const want = a => a.total === null ? null : Math.max(0, Math.min(1, (a.total - LOW) / (100 - LOW)));
const yOf = v => v === null ? G.base : G.base - 20 - v * (G.base - 20 - G.top), xOf = v => v === null ? G.x0 + 40 : G.x0 + 62 + v * (G.x1 - G.x0 - 62);
const level = s => { const v = (s - .5 - LOW) / (100 - LOW); return G.flat ? xOf(v) : yOf(v); };
const end = t => G.flat ? [xOf(t.v), t.row] : [t.x, yOf(t.v)];
function path(t) { const e = end(t); if (G.flat) { const d = t.row - t.pin, x = G.x0 + 4 + (Math.abs(d) < .1 ? 0 : 2); return [[28, t.pin], [x, t.pin], [x + Math.abs(d), t.row], e]; }
  if (!t.side) return [[t.x, G.chip.y - 9], e]; const x0 = t.side < 0 ? G.chip.x - 9 : G.chip.x + G.chip.w + 9; return [[x0, t.bus], [t.x - t.side * t.c, t.bus], [t.x, t.bus - t.c], e]; }
const long = p => p.slice(1).reduce((s, q, i) => s + Math.hypot(q[0] - p[i][0], q[1] - p[i][1]), 0);
function part(p, from, to) { /* the piece of a route between two distances along it */ const out = []; let at = 0; for (let i = 1; i < p.length; i++) { const a = p[i - 1], b = p[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1e-6, s = Math.max(0, (from - at) / l), e = Math.min(1, (to - at) / l);
    if (s < 1 && e > 0 && e > s) { if (!out.length) out.push([a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s]); out.push([a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e]); } at += l; } return out; }
const spot = (p, d) => part(p, d, d + .01)[0] || p[p.length - 1];

/* ---- drawing ---- */
const stroke = (c, p, color, w, dash) => { if (p.length < 2) return; c.beginPath(); p.forEach((q, i) => i ? c.lineTo(...q) : c.moveTo(...q)); c.strokeStyle = color; c.lineWidth = w; c.setLineDash(dash || []); c.stroke(); c.setLineDash([]); };
const text = (c, s, x, y, color, font, align = 'left') => { c.font = font; c.fillStyle = color; c.textAlign = align; c.textBaseline = 'alphabetic'; c.fillText(s, x, y); };
const box = (c, x, y, w, h, k) => { c.beginPath(); c.moveTo(x + k, y); c.lineTo(x + w, y); c.lineTo(x + w, y + h); c.lineTo(x, y + h); c.lineTo(x, y + k); c.closePath(); };
let hatch = null;
function pour(c, x, y, w, h) { /* the hatched copper pour marks the Call first area */ if (h < 3 || w < 3) return; c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip(); c.strokeStyle = C.hatch; c.lineWidth = 1.6; c.beginPath(); for (let i = -h; i < w + h; i += 11) { c.moveTo(x + i, y); c.lineTo(x + i + h, y + h); c.moveTo(x + i, y + h); c.lineTo(x + i + h, y); } c.stroke(); c.restore(); }
function pad(c, x, y, a, on, big = 1) { const r = Math.min(5.6, G.pitch * .47) * big, k = on ? col(a) : C.off; c.lineWidth = r * .5;
  if (a.held === 'out') { c.strokeStyle = on ? C.dim : C.off; c.lineWidth = 1.7; c.beginPath(); c.moveTo(x - r * .7, y - r * .7); c.lineTo(x + r * .7, y + r * .7); c.moveTo(x + r * .7, y - r * .7); c.lineTo(x - r * .7, y + r * .7); c.stroke(); return; }
  const kind = a.held || a.tier; c.beginPath(); c.arc(x, y, kind === 'hot' ? r : kind === 'warm' ? r * .78 : r * .62, 0, 7); c.fillStyle = kind === 'cold' || kind === 'hot' ? k : C.board; c.fill();
  if (kind === 'warm') { c.strokeStyle = k; c.lineWidth = r * .46; c.stroke(); } if (kind === 'research') { c.strokeStyle = k; c.lineWidth = 1.3; c.stroke(); } }
function trace(c, t, on, grow) { const a = t.a, p = path(t), l = long(p), upto = l * grow, base = a.held ? C.cold : {hot: C.copper, warm: C.warm, cold: C.cold}[a.tier], k = on ? base : C.off, w = (a.tier === 'hot' ? 2.3 : 1.8) * (G.flat ? .9 : 1);
  if (a.tag === 'incident' && !a.held) { const run = G.flat ? (p[3][0] - p[2][0]) : Math.abs(p[p.length - 1][1] - p[p.length - 2][1]), cut = l - Math.max(16, Math.min(run * .42, 74)); t.cut = cut; stroke(c, part(p, 0, Math.min(upto, cut - 5)), k, w); stroke(c, part(p, cut + 5, upto), on ? C.fault : C.off, w); return p; }
  t.cut = null; stroke(c, part(p, 0, upto), k, w); return p; }
const gem = (c, x, y, r, color) => { c.beginPath(); c.moveTo(x, y - r); c.lineTo(x + r, y); c.lineTo(x, y + r); c.lineTo(x - r, y); c.closePath(); c.fillStyle = C.board; c.fill(); c.strokeStyle = color; c.lineWidth = 1.8; c.stroke(); };

function board(c, cut) { const {w, h} = G, hot = level(cut.hot), warm = level(cut.warm); c.lineJoin = 'miter'; c.lineCap = 'butt';
  if (G.flat) { for (const g of G.groups) { pour(c, hot, g.y0, G.x1 + 8 - hot, g.y1 - g.y0); text(c, g.name, 0, g.y0 - 8, C.silk, `600 15px ${BODY}`); c.strokeStyle = C.line; c.lineWidth = 1; c.beginPath(); c.moveTo(0, g.y0 - .5); c.lineTo(G.x1 + 8, g.y0 - .5); c.stroke(); }
    c.save(); c.strokeStyle = C.dim; c.lineWidth = 1; c.setLineDash([2, 4]); c.beginPath(); for (const x of [hot, warm]) for (const g of G.groups) { c.moveTo(x, g.y0 + 3); c.lineTo(x, g.y1); } c.stroke(); c.restore();
    text(c, String(cut.hot), hot, G.bottom + 13, C.silk, "500 14px 'Sometype Mono'", 'center'); text(c, String(cut.warm), warm, G.bottom + 13, C.silk, "500 14px 'Sometype Mono'", 'center'); text(c, 'score', 0, G.bottom + 13, C.dim, `400 14px ${BODY}`); return; }
  for (const g of G.groups) { const x = g.x0 - 5, wd = g.x1 - g.x0 + 10, y = 24, hh = G.base + 11 - y; c.save(); box(c, x, y, wd, hh, 12); c.clip(); pour(c, x, y, wd, hot - y); c.restore(); box(c, x + .5, y + .5, wd - 1, hh, 12); c.strokeStyle = C.line; c.lineWidth = 1.2; c.stroke();
    text(c, g.name, x + 1, 15, C.silk, `600 15px ${BODY}`); }
  c.save(); c.strokeStyle = C.dim; c.lineWidth = 1; c.setLineDash([2, 4]); for (const [y, s] of [[hot, cut.hot], [warm, cut.warm]]) { c.beginPath(); for (const g of G.groups) { c.moveTo(g.x0 - 4, Math.round(y) + .5); c.lineTo(g.x1 + 4, Math.round(y) + .5); } c.stroke(); text(c, String(s), G.left - 12, y + 5, C.silk, "500 15px 'Sometype Mono'", 'right'); } c.restore();
  }
function chip(c, k) { const {x, y, w, h} = G.chip; c.fillStyle = C.gold; for (const t of traces) { if (!t.side) c.fillRect(t.x - 2, y - 10, 4, 12); else c.fillRect(t.side < 0 ? x - 10 : x + w - 2, t.bus - G.bus * .32, 12, G.bus * .64); }
  box(c, x, y, w, h, 14); c.fillStyle = C.chip; c.fill(); c.strokeStyle = C.silk; c.lineWidth = 1.4; c.stroke(); c.beginPath(); c.arc(x + 19, y + 21, 3.4, 0, 7); c.fillStyle = C.silk; c.fill();
  const m = y + h / 2, big = h > 112; c.letterSpacing = '-0.6px'; text(c, 'Tracewell', x + w / 2, m - (big ? 14 : 13), C.silk, `400 ${big ? 29 : 25}px ${HEAD}`, 'center'); c.letterSpacing = '0px';
  text(c, 'One trace is one company.', x + w / 2, m + (big ? 13 : 9), C.dim, `400 14px ${BODY}`, 'center'); if (w > 285) text(c, 'The higher it runs, the higher the score.', x + w / 2, m + (big ? 33 : 27), C.dim, `400 14px ${BODY}`, 'center');
  else { text(c, 'The higher it runs,', x + w / 2, m + (big ? 33 : 27), C.dim, `400 14px ${BODY}`, 'center'); text(c, 'the higher the score.', x + w / 2, m + (big ? 53 : 45), C.dim, `400 14px ${BODY}`, 'center'); } }
function names(c, match) { /* the best account of each industry is named on the board */ for (const g of G.groups) { const a = [...g.list].filter(a => a.total !== null && match(a)).sort((x, y) => y.total - x.total)[0]; if (!a) continue; const t = byId.get(a.id), [x, y] = end(t), ly = 40, r = Math.min(5.6, G.pitch * .47) + 2; c.font = `400 14px ${BODY}`; const wd = c.measureText(a.name).width;
    const right = x + 14 + wd < g.x1 + 4, s = right ? 1 : -1; if (!right && x - 14 - wd < g.x0) continue; if (y - r < ly + 3) { /* already at label height */ const lx = x + s * (r + 5); c.fillStyle = C.board; c.fillRect(right ? lx - 3 : lx - wd - 3, y - 9, wd + 6, 18); text(c, a.name, lx, y + 5, C.silk, `400 14px ${BODY}`, right ? 'left' : 'right'); continue; }
    c.strokeStyle = C.silk; c.lineWidth = 1; c.beginPath(); c.moveTo(x, y - r); c.lineTo(x, ly + 4); c.lineTo(x + s * 8, ly - 4); c.stroke(); const lx = x + s * 12; c.fillStyle = C.board; c.fillRect(right ? lx - 3 : lx - wd - 3, ly - 13, wd + 6, 18); text(c, a.name, lx, ly + 1, C.silk, `400 14px ${BODY}`, right ? 'left' : 'right'); } }

function draw(c, s) { if (!G) return; let still = true;
  for (const t of traces) { const v = want(t.a); if (v === null) t.v = null; else if (t.v == null || !s.time || s.t < 1) t.v = v; else if (Math.abs(v - t.v) > .002) { t.v += (v - t.v) * .2; still = false; } else t.v = v; }
  board(c, s.cut); const hot = s.hot && byId.get(s.hot.id); if (s.hot?.id !== last.id) last = {id: s.hot?.id ?? null, at: s.time};
  const grow = t => { const k = G.flat ? t.row / G.h : Math.abs(t.x - G.w / 2) / G.w * 2; return 1 - (1 - Math.max(0, Math.min(1, s.t * 1.9 - k * .85))) ** 3; };
  if (hot) c.globalAlpha = .5; for (const on of [false, true]) for (const t of traces) if (s.match(t.a) === on) trace(c, t, on, grow(t)); 
  if (G.flat) for (const t of traces) { c.fillStyle = s.match(t.a) ? C.gold : C.off; c.fillRect(0, t.pin - G.pitch * .21, 28, G.pitch * .42); }
  for (const t of traces) { if (grow(t) < .97) continue; const on = s.match(t.a), e = end(t); if (t.cut && (on || !s.filtering)) gem(c, ...spot(path(t), t.cut), Math.min(4.6, G.pitch * .42), on ? C.fault : C.off); pad(c, ...e, t.a, on); } c.globalAlpha = 1;
  if (!G.flat) { chip(c); if (s.t === 1 && !hot && G.pitch > 9) names(c, s.match); }
  /* a small pulse leaves the chip on a broken trace and stops at the break, like the one on the homepage */
  if (s.time && s.t === 1 && !hot) { const broken = traces.filter(t => t.cut && s.match(t.a)); if (broken.length) { const n = Math.floor(s.time / 2100), k = s.time % 2100 / 1500, t = broken[n * 7 % broken.length]; if (k < 1) { const p = path(t), q = spot(p, t.cut * k * (2 - k)); c.beginPath(); c.arc(...q, 3, 0, 7); c.fillStyle = C.silk; c.fill(); } } }
  if (hot) { const p = path(hot), l = long(p), k = s.time ? Math.min(1, (s.time - last.at) / 260) : 1, tint = hot.a.tag === 'incident' ? C.fault : C.silk; stroke(c, part(p, 0, l * k), C.board, 7); stroke(c, part(p, 0, hot.cut ? Math.min(l * k, hot.cut - 6) : l * k), C.silk, 3); if (hot.cut) { stroke(c, part(p, hot.cut + 6, l * k), tint, 3); gem(c, ...spot(p, hot.cut), 6, C.fault); }
    const e = end(hot); c.beginPath(); c.arc(...e, Math.min(9, G.pitch * .8) + 1, 0, 7); c.fillStyle = C.board; c.fill(); c.beginPath(); c.arc(...e, Math.min(7.5, G.pitch * .7), 0, 7); c.fillStyle = col(hot.a); c.fill(); c.lineWidth = 2; c.strokeStyle = C.silk; c.stroke();
    if (s.time && k === 1) { const stop = hot.cut || l, q = spot(p, stop * ((s.time - last.at) % 1100 / 1100)); c.beginPath(); c.arc(...q, 4.2, 0, 7); c.fillStyle = C.gold; c.fill(); } }
}
/* the opened account: the quote and its date on the left, what it means and the points on the right, other lines below */
T.templates.detail = a => { const p = T.templates, q = a.evidence[0]; return `<div class="said">${p.quote(q, a)}${p.when(q)}</div><div class="explain"><section class="matters"><header>Why it matters to ${T.esc(D.seller)}</header><p>${T.esc(a.why_seller)}</p>${a.owner ? `<p class="owner"><b>Start with</b> ${T.esc(a.owner)}${a.owner_basis ? ` <small>${T.esc(a.owner_basis)}</small>` : ''}</p>` : ''}</section>` +
  `${a.held ? `<section class="note">${T.esc(a.note)}</section>` : `<div class="parts">${D.parts.map(x => p.part(x, a)).join('')}</div>`}</div>${p.more(a)}`; };
TAM.picture({label: 'Circuit board. Each trace is one company, wired from a Tracewell chip to its own pad and grouped by industry. Higher traces have higher scores. The pad color shows the reason to call, and a broken trace is a company that published a data incident.', ms: 1500, live: true, layout, draw,
  at(a) { const t = byId.get(a.id); if (t.v === undefined) t.v = want(a); const [x, y] = end(t); return {x, y}; },
  hit(x, y) { if (!G) return null; let best = null, d = 1e9; if (G.flat) { for (const t of traces) { const k = Math.abs(t.row - y); if (k < d) { d = k; best = t; } } return best && d <= G.pitch * .7 && x <= end(best)[0] + 16 ? best.a : null; }
    const k = G.chip; if (y > k.y) { for (const t of traces) if (t.side && Math.abs(t.bus - y) < G.bus / 2 + .3 && (t.side < 0 ? x > t.x && x < k.x : x < t.x && x > k.x + k.w)) return t.a; }
    for (const t of traces) { const q = Math.abs(t.x - x); if (q < d) { d = q; best = t; } } if (!best || d > G.pitch * .75) return null; const e = end(best)[1]; return y > e - 12 && y < (best.side ? best.bus - best.c : k.y) ? best.a : null; }});
})();
