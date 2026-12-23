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
  function lot(c, b, lw) { const {x, y, w, u} = b, col = b.line ? '#9FC3D8' : '#7C95A9'; for (let xx = x; xx < x + w - 2 * u; xx += 4.4 * u) poly(c, [[xx, y], [xx, y - 8 * u], [xx + 1.8 * u, y - 10 * u], [xx + 3.6 * u, y - 8 * u], [xx + 3.6 * u, y]], P.white, col, lw * .7); line(c, [[x, y - 4 * u], [x + w, y - 4 * u]], col, lw * .8); }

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
