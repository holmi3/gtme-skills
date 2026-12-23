/* Written by make.py from street.js and page.js. */
/* The Dispatchly street: ink-outlined buildings, vans, trees, poles. make.py copies this into the site and the account page,
   so both are drawn by the same hand. u is the size of one drawing unit in pixels. */
const STREET = (() => {
  const P = {ink: '#10243E', road: '#1D3350', white: '#FFFFFF', sky: '#DFF1FB', glass: '#D3EBF8', mist: '#BFDDEE', tomato: '#D8391F', butter: '#F9C22E', leaf: '#1F8A4C', blue: '#1F74BD', stone: '#A9BCCB', lawn: '#CFE7D3'};
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const mix = (a, b, k) => { const x = hex(a), y = hex(b); return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * k).toString(16).padStart(2, '0')).join(''); };
  const seed = s => { let h = 2166136261; for (const ch of String(s)) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return () => { h = Math.imul(h ^ h >>> 15, 2246822507); h = Math.imul(h ^ h >>> 13, 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; }; };
  const box = (c, x, y, w, h, fill, line, lw) => { if (fill) { c.fillStyle = fill; c.fillRect(x, y, w, h); } if (line) { c.strokeStyle = line; c.lineWidth = lw; c.strokeRect(x, y, w, h); } };
  const poly = (c, pts, fill, line, lw) => { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); if (fill) { c.fillStyle = fill; c.fill(); } if (line) { c.strokeStyle = line; c.lineWidth = lw; c.lineJoin = 'round'; c.stroke(); } };
  const line = (c, pts, col, lw) => { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.strokeStyle = col; c.lineWidth = lw; c.lineCap = 'round'; c.stroke(); };
  const disc = (c, x, y, r, fill, ln, lw) => { c.beginPath(); c.arc(x, y, r, 0, 7); if (fill) { c.fillStyle = fill; c.fill(); } if (ln) { c.strokeStyle = ln; c.lineWidth = lw; c.stroke(); } };

  /* what stands on the roof tells you the trade; it sits above the roof line, which is where the score is read */
  const roof = {
    hvac(c, x, y, w, u, k) { const n = w > 40 * u ? 2 : 1; for (let i = 0; i < n; i++) { const bw = 13 * u, bx = x + w * (n > 1 ? [.12, .56][i] : .5) - (n > 1 ? 0 : bw / 2); box(c, bx, y - 9 * u, bw, 9 * u, k.body, k.ln, k.lw); disc(c, bx + bw / 2, y - 4.7 * u, 2.9 * u, k.trim, k.ln, k.lw * .8); line(c, [[bx + bw / 2 - 2.6 * u, y - 4.7 * u], [bx + bw / 2 + 2.6 * u, y - 4.7 * u]], k.ln, k.lw * .7); line(c, [[bx + bw / 2, y - 7.3 * u], [bx + bw / 2, y - 2.1 * u]], k.ln, k.lw * .7); } },
    plumbing(c, x, y, w, u, k) { const cx = x + w * .5, tw = 14 * u; line(c, [[cx - 5 * u, y], [cx - 4 * u, y - 7 * u]], k.ln, k.lw); line(c, [[cx + 5 * u, y], [cx + 4 * u, y - 7 * u]], k.ln, k.lw); line(c, [[cx - 4.6 * u, y - 3 * u], [cx + 4.6 * u, y - 3 * u]], k.ln, k.lw * .8);
      box(c, cx - tw / 2, y - 17 * u, tw, 10 * u, k.body, k.ln, k.lw); line(c, [[cx - tw / 2, y - 13.6 * u], [cx + tw / 2, y - 13.6 * u]], k.ln, k.lw * .7); poly(c, [[cx - tw / 2 - u, y - 17 * u], [cx, y - 22 * u], [cx + tw / 2 + u, y - 17 * u]], k.trim, k.ln, k.lw); },
    electrical(c, x, y, w, u, k) { const cx = x + w * .5; poly(c, [[cx - 4 * u, y], [cx, y - 20 * u], [cx + 4 * u, y]], null, k.ln, k.lw); line(c, [[cx - 3 * u, y - 5 * u], [cx + 2 * u, y - 10 * u], [cx - 1.2 * u, y - 14 * u]], k.ln, k.lw * .7); line(c, [[cx + 3 * u, y - 5 * u], [cx - 2 * u, y - 10 * u]], k.ln, k.lw * .7); disc(c, cx, y - 21 * u, 2.2 * u, k.body, k.ln, k.lw); },
    multi_trade(c, x, y, w, u, k) { const bw = Math.min(w * .62, 26 * u), cx = x + w / 2; box(c, cx - bw / 2, y - 6 * u, bw, 6 * u, k.trim, k.ln, k.lw); poly(c, [[cx - bw / 2 - 1.5 * u, y - 6 * u], [cx, y - 13 * u], [cx + bw / 2 + 1.5 * u, y - 6 * u]], k.body, k.ln, k.lw); },
    roofing() {},
  };

  /* paint: full (color wall), trim (white wall, color trim), line (outline only), frame (going up), lot (empty) */
  function building(c, b) {
    const {x, y, w, h, u, trade, hue, paint = 'full', name, lit = 0} = b, r = seed(b.seed), lw = (b.lw || 1.3) * Math.sqrt(u);
    if (paint === 'lot') return lot(c, b, lw);
    if (paint === 'frame') return frame(c, b, lw);
    const plain = paint === 'line', ln = plain ? '#9FC3D8' : P.ink, wall = plain ? '#F4FAFD' : paint === 'trim' ? P.white : hue, shade = plain ? wall : paint === 'trim' ? '#E3EDF3' : mix(hue, P.ink, .2);
    const trim = plain ? wall : paint === 'trim' ? hue : P.white, body = plain ? wall : paint === 'trim' ? mix(hue, P.white, .25) : mix(hue, P.white, .22), glass = plain ? '#DCEDF6' : paint === 'trim' ? '#C4DFEE' : P.glass, k = {ln, lw, trim, body: trade === 'plumbing' || trade === 'hvac' ? (plain ? wall : paint === 'trim' ? P.white : trim) : body};
    if (trade !== 'roofing') k.trim = plain ? wall : trade === 'multi_trade' ? trim : hue;
    const gable = trade === 'roofing' ? Math.min(w * .62, h * .5, 30 * u) : 0, top = y - h, eave = top + gable, style = Math.floor(r() * 4), front = Math.floor(r() * 3), sw = Math.max(3 * u, w * .13);
    if (!gable) roof[trade]?.(c, x, top, w, u, k);
    if (gable && w > 26 * u) box(c, x + w * .72, top + gable * .18, 5 * u, gable * .6, trim, ln, lw);
    box(c, x, eave, w, y - eave, wall); box(c, x + w - sw, eave, sw, y - eave, shade);
    if (gable) { const cx = x + w / 2, over = 2.5 * u; poly(c, [[x - over, eave], [cx, top], [x + w + over, eave]], plain ? wall : paint === 'trim' ? hue : shade, ln, lw);
      c.save(); c.beginPath(); c.moveTo(x - over, eave); c.lineTo(cx, top); c.lineTo(x + w + over, eave); c.closePath(); c.clip(); c.strokeStyle = plain ? ln : mix(paint === 'trim' ? hue : shade, P.white, .35); c.lineWidth = lw * .7;
      for (let yy = eave - 4 * u, i = 0; yy > top; yy -= 4 * u, i++) for (let xx = x - 6 * u + (i % 2) * 2.5 * u; xx < x + w + 6 * u; xx += 5 * u) { c.beginPath(); c.arc(xx, yy, 2.5 * u, 0, Math.PI); c.stroke(); } c.restore(); }
    /* ground floor */
    const gf = Math.min(17 * u, (y - eave) * .5), gy = y - gf, inner = w - sw;
    if (gf > 9 * u) {
      if (front === 0) { const dw = Math.min(inner * .74, 26 * u), dx = x + (inner - dw) / 2; box(c, dx, gy + 3 * u, dw, gf - 3 * u, plain ? wall : paint === 'trim' ? '#EAF2F7' : P.white, ln, lw * .85); for (let yy = gy + 6.4 * u; yy < y - u; yy += 3.4 * u) line(c, [[dx, yy], [dx + dw, yy]], ln, lw * .5); }
      else if (front === 1) { const dw = 6.5 * u, gx = x + 3 * u, gw = inner - dw - 7 * u; if (gw > 4 * u) box(c, gx, gy + 5 * u, gw, gf - 9 * u, glass, ln, lw * .85); box(c, x + inner - dw - 1.5 * u, gy + 5 * u, dw, gf - 5 * u, plain ? wall : P.ink, ln, lw * .85);
        const aw = inner - 2 * u, n = Math.max(3, Math.round(aw / (5 * u))), s = aw / n; for (let i = 0; i < n; i++) { c.beginPath(); c.moveTo(x + u + i * s, gy + u); c.lineTo(x + u + (i + 1) * s, gy + u); c.lineTo(x + u + (i + 1) * s, gy + 5 * u); c.arc(x + u + (i + .5) * s, gy + 5 * u, s / 2, 0, Math.PI); c.closePath(); c.fillStyle = plain ? wall : i % 2 ? P.white : paint === 'trim' ? hue : P.ink; c.fill(); c.strokeStyle = ln; c.lineWidth = lw * .6; c.stroke(); } }
      else { const dw = 7 * u, dx = x + (inner - dw) / 2; box(c, dx, gy + 4 * u, dw, gf - 4 * u, plain ? wall : P.ink, ln, lw * .85); const sx = Math.min(8 * u, (inner - dw) / 2 - 4 * u); if (sx > 3 * u && gf > 13 * u) { box(c, dx - sx - 2 * u, gy + 5 * u, sx, gf - 10 * u, glass, ln, lw * .85); box(c, dx + dw + 2 * u, gy + 5 * u, sx, gf - 10 * u, glass, ln, lw * .85); } }
      line(c, [[x, gy], [x + w, gy]], ln, lw * .85);
    }
    /* a name painted down the wall, the way old shops did it */
    let wx = x + 3 * u, ww = inner - 5 * u;
    if (name && !plain) { const pw = Math.min(14 * u, inner * .5), px = inner > 30 * u ? x + inner - pw - 3 * u : x + (inner - pw) / 2, len = gy - eave - 9 * u; if (inner > 30 * u) ww -= pw + 3 * u; else ww = 0;
      const pt = paint === 'trim' ? P.ink : hue === P.butter || hue === P.stone ? P.ink : P.white; box(c, px, eave + 5 * u, pw, len, paint === 'trim' ? P.white : hue, pt, lw * .8);
      c.save(); c.translate(px + pw / 2, eave + 5 * u + len / 2); c.rotate(-Math.PI / 2); let fs = pw * .82; c.font = `400 ${fs}px Bevan`; const tw = c.measureText(name).width; if (tw > len - 6 * u) { fs *= (len - 6 * u) / tw; c.font = `400 ${fs}px Bevan`; } c.fillStyle = pt; c.textAlign = 'center'; c.textBaseline = 'alphabetic'; c.fillText(name, 0, fs * .36); c.restore(); }
    /* windows */
    const fh = [15, 14, 16, 13][style] * u, tall = [9, 7, 10, 6][style] * u, span = [9.5, 11, 10, 14][style] * u, wide = [5, 7, 5, 10.5][style] * u, y0 = eave + 5.5 * u, floors = Math.floor((gy - y0 - tall - 2 * u) / fh) + 1, cols = ww > wide ? Math.max(1, Math.floor((ww - wide) / span) + 1) : 0, off = (ww - ((cols - 1) * span + wide)) / 2;
    for (let f = 0; f < floors; f++) for (let i = 0; i < cols; i++) { const a = wx + off + i * span, d = y0 + f * fh, on = !plain && r() < lit; if (d + tall > gy - 2 * u) continue;
      c.beginPath(); if (style === 2) { c.moveTo(a, d + tall); c.lineTo(a, d + wide / 2); c.arc(a + wide / 2, d + wide / 2, wide / 2, Math.PI, 0); c.lineTo(a + wide, d + tall); c.closePath(); } else c.rect(a, d, wide, tall);
      c.fillStyle = on ? (hue === P.butter ? P.white : '#FFE08A') : hue === P.butter && paint === 'full' ? '#FFF3CF' : glass; c.fill(); c.strokeStyle = ln; c.lineWidth = lw * .7; c.stroke();
      if (style === 3) line(c, [[a + wide / 2, d], [a + wide / 2, d + tall]], ln, lw * .5); else line(c, [[a, d + tall * .5], [a + wide, d + tall * .5]], ln, lw * .5); }
    /* roof edge and outline */
    if (!gable) { const ch = 3 * u; box(c, x - 1.5 * u, top, w + 3 * u, ch, plain ? wall : paint === 'trim' ? hue : P.white, ln, lw); }
    c.strokeStyle = ln; c.lineWidth = lw; c.lineJoin = 'round'; c.beginPath(); c.moveTo(x, y); c.lineTo(x, eave + (gable ? 0 : 3 * u)); c.moveTo(x + w, eave + (gable ? 0 : 3 * u)); c.lineTo(x + w, y); c.stroke();
  }
  function frame(c, b, lw) { const {x, y, w, h, u} = b, col = b.line ? '#9FC3D8' : '#5C7A92', n = Math.max(2, Math.round(h / (13 * u))), m = Math.max(2, Math.round(w / (15 * u)));
    for (let i = 0; i <= n; i++) line(c, [[x, y - h * i / n], [x + w, y - h * i / n]], col, lw * .9); for (let j = 0; j <= m; j++) line(c, [[x + w * j / m, y], [x + w * j / m, y - h - (j % 2 ? 0 : 4 * u)]], col, lw * .9);
    for (let i = 0; i < n; i++) { const j = i % m; line(c, [[x + w * j / m, y - h * i / n], [x + w * (j + 1) / m, y - h * (i + 1) / n]], col, lw * .6); } }
  function lot(c, b, lw) { const {x, y, w, u} = b, col = b.line ? '#9FC3D8' : '#3C5872'; for (let xx = x; xx < x + w - 2 * u; xx += 4.4 * u) poly(c, [[xx, y], [xx, y - 8 * u], [xx + 1.8 * u, y - 10 * u], [xx + 3.6 * u, y - 8 * u], [xx + 3.6 * u, y]], P.white, col, lw * .85); line(c, [[x, y - 4 * u], [x + w, y - 4 * u]], col, lw); }

  function van(c, x, y, u, o = {}) { /* x is the middle of the van, y the road under its wheels, dir 1 drives right */
    const lw = 1.3 * Math.sqrt(u), body = o.body || P.white, stripe = o.stripe || P.tomato; c.save(); c.translate(x, y); c.scale((o.dir || 1) * u, u); const L = lw / u;
    const shell = new Path2D('M-19 -3V-18.4Q-19 -20 -17.4 -20H6Q9.5 -20 11.4 -17L14.6 -11.4L18.4 -9.8Q20 -9 20 -7.4V-3Z');
    c.fillStyle = body; c.fill(shell); c.save(); c.clip(shell); c.fillStyle = P.ink; c.fillRect(-20, -5.4, 41, 4); c.fillStyle = stripe; c.fill(new Path2D('M-20 -9.8H2Q7 -9.8 11 -7.6H21V-5.4H-20Z')); c.fillStyle = P.butter; c.fillRect(-20, -5.4, 41, .9); c.restore();
    c.strokeStyle = P.ink; c.lineWidth = L; c.lineJoin = 'round'; c.stroke(shell);
    poly(c, [[5.6, -17.4], [9, -17.4], [12.4, -11.2], [5.6, -11.2]], '#BFE2F5', P.ink, L * .8); c.beginPath(); c.moveTo(4, -20); c.lineTo(4, -5.6); c.lineWidth = L * .6; c.stroke();
    if (o.name && u > 1.4) { c.scale(o.dir || 1, 1); c.fillStyle = P.ink; c.font = '400 3.35px Bevan'; c.textAlign = 'center'; c.fillText(o.name, -7.6 * (o.dir || 1), -13); c.scale(o.dir || 1, 1); } else if (!o.name) disc(c, -8, -14.6, 2.6, stripe);
    for (const wx of [-11.5, 12]) { disc(c, wx, -2.6, 4, P.ink); disc(c, wx, -2.6, 1.7, '#C9D6E0'); } c.fillStyle = P.butter; c.beginPath(); c.arc(18.3, -7.6, 1.1, 0, 7); c.fill(); c.lineWidth = L * .6; c.stroke(); c.restore(); }
  function tree(c, x, y, u, kind = 0, ghost) { const lw = 1.2 * Math.sqrt(u), g = ghost ? '#E9F4EC' : kind % 2 ? P.leaf : '#2FA15F', ln = ghost ? '#9FC3D8' : P.ink; line(c, [[x, y], [x, y - 9 * u]], ln, lw * 1.3); if (kind === 2) poly(c, [[x - 6 * u, y - 6 * u], [x, y - 27 * u], [x + 6 * u, y - 6 * u]], g, ln, lw); else { c.beginPath(); c.ellipse(x, y - 15 * u, 7 * u, 9.5 * u, 0, 0, 7); c.fillStyle = g; c.fill(); c.strokeStyle = ln; c.lineWidth = lw; c.stroke(); line(c, [[x, y - 8 * u], [x, y - 17 * u]], ln, lw * .8); line(c, [[x, y - 12 * u], [x + 3 * u, y - 15.5 * u]], ln, lw * .8); } }
  function cloud(c, x, y, u) { c.fillStyle = P.white; for (const [dx, dy, r] of [[-22, -8, 8], [-6, -13, 13], [13, -9, 9], [25, -5, 5]]) { c.beginPath(); c.arc(x + dx * u, y + dy * u, r * u, 0, 7); c.fill(); } c.beginPath(); c.roundRect(x - 34 * u, y - 9 * u, 68 * u, 9 * u, 4.5 * u); c.fill(); }
  function plate(c, x, y, text, size, o = {}) { /* an enamel sign: color, then a thin white line just inside the edge */
    c.font = `${o.weight || 700} ${size}px ${o.font || 'Overpass'}`; const w = o.w || c.measureText(text).width + size * 1.3, h = size * 1.75, left = o.align === 'left' ? x : x - w / 2; c.fillStyle = o.fill || P.ink; c.beginPath(); c.roundRect(left, y - h / 2, w, h, size * .28); c.fill(); c.strokeStyle = o.edge || P.white; c.lineWidth = Math.max(1, size * .09); c.beginPath(); c.roundRect(left + size * .2, y - h / 2 + size * .2, w - size * .4, h - size * .4, size * .16); c.stroke();
    c.fillStyle = o.ink || P.white; c.textAlign = 'center'; c.textBaseline = 'alphabetic'; c.fillText(text, left + w / 2, y + size * .34); return w; }
  function ease(k) { return 1 - (1 - k) ** 3; }
  return {P, mix, seed, box, poly, line, disc, building, van, tree, cloud, plate, ease};
})();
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
