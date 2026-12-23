/* The switchboard. The event stripes run in from the left, level with the legend, and carry on under the board. Every account is
   a cord that leaves its event's stripe and is plugged in as high as its score. On a phone the board is turned on its side:
   stripes run down the left edge and the cords run right. One drawing serves both, in (along, up): `along` counts accounts,
   `up` is the distance from the outer edge of the stripes. */
(() => {
const D = TAM.data, INK = '#12122B', WHITE = '#FFFFFF', OFF = '#0D1B5E', DIM = '#122270', HOLE = 'rgba(18,18,43,.26)';
const B = {}, spot = new Map, seen = new Map, held = a => a.total === null;
const LOW = 20;                                                          // the lowest score any mix of points can give
const upOf = s => B.floor + (s - LOW) / (100 - LOW) * (B.top - B.floor);
const goal = a => held(a) ? B.ribbon + B.shelf / 2 : upOf(a.total);
const xy = (u, v) => B.side ? [v, u] : [u, B.h - v];
const ease = t => 1 - (1 - t) ** 3, clamp = v => Math.max(0, Math.min(1, v));

/* best in the middle of its group, so each industry reads as one skyline */
function hill(list) { const out = []; list.forEach((a, i) => i % 2 ? out.push(a) : out.unshift(a)); return out; }

TAM.picture({
  label: `Switchboard. Each of the ${D.accounts.length} accounts is a patch cord in the color of its event, plugged in as high as its score. The list below holds the same accounts.`,
  ms: 1500, live: true,
  layout({w, h, small, accounts}) {
    const css = n => TAM.css(n), st = parseFloat(css(small ? '--stripe-side' : '--stripe')), n = D.tags.length;
    Object.assign(B, {w, h, side: small, st, ribbon: st * n, shelf: small ? 24 : 30, strip: small ? 24 : 40, margin: small ? 0 : 62,
      tag: Object.fromEntries(D.tags.map(t => [t.key, css('--tag-' + t.key)])), tier: Object.fromEntries([...D.tiers, ...D.held].map(t => [t.key, css('--tier-' + t.key)]))});
    B.floor = B.ribbon + B.shelf; B.groups = []; spot.clear();
    const long = small ? h : w, wide = small ? w : h, gap = small ? 0 : .9, start = small ? 26 : B.margin, room = long - start - (small ? 6 : 10) - (small ? B.strip * D.groups.length : 0);
    B.p = room / (accounts.length + gap * (D.groups.length - 1)); B.r = Math.min(11, B.p * .47); B.top = wide - (small ? 18 : B.strip + B.r + 9);
    let u = start;
    for (const g of D.groups) { const list = hill(accounts.filter(a => a.group === g).sort((x, y) => x.base - y.base)), from = u; if (small) u += B.strip;
      for (const a of list) { spot.set(a.id, u + B.p / 2); u += B.p; } B.groups.push({g, from, to: u}); u += gap * B.p; }
  },
  at(a) { const [x, y] = xy(spot.get(a.id), goal(a)); return {x, y}; },
  hit(x, y) { const u = B.side ? y : x, v = B.side ? x : B.h - y; if (v < B.ribbon) return null;
    let best = null, d = B.p / 2 + .5; for (const a of D.accounts) { const k = Math.abs(spot.get(a.id) - u); if (k < d && v < goal(a) + B.r + 8) { d = k; best = a; } } return best; },
  draw(c, {t, time, hot, match, cut, w, h, accounts}) {
    if (!B.w) return;                                                    // the engine paints once before the first layout
    const box = (u0, v0, u1, v1, f) => { const [a, b] = xy(u0, v0), [x, y] = xy(u1, v1); c.fillStyle = f; c.fillRect(Math.min(a, x), Math.min(b, y), Math.abs(x - a), Math.abs(y - b)); };
    const disc = (u, v, r, f) => { const [x, y] = xy(u, v); c.fillStyle = f; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); };
    const write = (s, x, y, {f = WHITE, a = 'left', font = '600 14px "Familjen Grotesk"'} = {}) => { c.font = font; c.fillStyle = f; c.textAlign = a; c.textBaseline = 'middle'; c.fillText(s, x, y); };
    const long = B.side ? h : w, wide = B.side ? w : h, state = TAM.state;

    /* fields: one blue per tier, changing at the cut-offs */
    const rated = D.tiers; let hi = wide;
    rated.forEach((r, i) => { const lo = i === rated.length - 1 ? B.floor : upOf(cut[r.key]); box(0, lo, long, hi, B.tier[r.key]); hi = lo; });
    box(0, B.ribbon, long, B.floor, B.tier.nosize);
    for (let s = LOW + 10; s < 100; s += 10) for (const u of spot.values()) disc(u, upOf(s), Math.min(4, B.p * .17), HOLE);

    /* stripes: the first event sits closest to the board */
    const wipe = ease(clamp(t * 2.2)), picked = state.tag.size;
    D.tags.forEach((g, i) => { const v = B.ribbon - i * B.st, on = !picked || state.tag.has(g.key); box(0, v, long * wipe, v - B.st, on ? B.tag[g.key] : i % 2 ? B.tier.low : DIM); });

    /* cords */
    const row = Object.fromEntries(D.tags.map((g, i) => [g.key, B.ribbon - (i + .5) * B.st])), thick = Math.min(10, B.p * .5), n = accounts.length;
    const cord = (a, order) => { const u = spot.get(a.id), on = match(a), lift = a === hot ? 9 : 0, want = goal(a), was = seen.get(a.id);
      let v = !time || was === undefined || t < 1 ? want : Math.abs(want - was) < .4 ? want : was + (want - was) * .2; seen.set(a.id, v);
      if (t < 1) v = B.ribbon + (v - B.ribbon) * ease(clamp(t * 1.9 - .35 - order / n * .5)); v = Math.max(v, B.ribbon + 2);
      const f = on ? B.tag[a.tag] : OFF, foot = on ? row[a.tag] : B.ribbon, k = thick / 2, neck = Math.min(26, (v - B.ribbon) * .7), big = a === hot ? 1.25 : 1, r = B.r * big, body = B.p * .32 * big, V = v + lift;
      if (a === hot) { disc(u, v, r + 1, INK); box(u - k - 2.5, B.ribbon, u + k + 2.5, V - r, INK); box(u - body - 2.5, V - r - neck - 2.5, u + body + 2.5, V, INK); disc(u, V, r + 2.5, INK); }
      box(u - k, foot, u + k, V - r * .6, f);
      if (held(a)) { disc(u, v, r * .95, f); disc(u, v, r * .5, B.tier.nosize); return; }
      box(u - body, V - r - neck, u + body, V - r * .5, f);
      if (on && neck > 16) { box(u - body, V - r - 6.5, u + body, V - r - 4.5, INK); box(u - body, V - r - 10.5, u + body, V - r - 8.5, INK); }
      disc(u, V, r, f); disc(u, V, r * .56, on ? INK : B.tier.low); if (on) box(u - r * .24, V - r * .75, u + r * .24, V + r * .12, WHITE); };
    const order = [...spot.keys()], byId = Object.fromEntries(accounts.map(a => [a.id, a])), q = Math.min(B.st * .62, B.p * 1.35);
    /* the bend where a cord peels off its stripe, as on the homepage; drawn first, so a cord that passes covers it cleanly */
    if (t > .3 || !time) for (const id of order) { const a = byId[id]; if (!match(a)) continue; const u = spot.get(id) - thick / 2 + .5, v = row[a.tag] + B.st / 2; c.fillStyle = B.tag[a.tag];
      c.beginPath(); c.moveTo(...xy(u - q, v - .5)); c.quadraticCurveTo(...xy(u, v), ...xy(u, v + q)); c.lineTo(...xy(u, v - .5)); c.fill(); }
    for (const pass of [0, 1]) order.forEach((id, i) => { const a = byId[id]; if (a !== hot && +match(a) === pass) cord(a, i); }); if (hot) cord(hot, 0);

    /* labels: the strip that names each row of jacks, and the two cut-offs */
    if (B.side) for (const {g, from} of B.groups) { c.fillStyle = INK; c.fillRect(B.ribbon, from, w, B.strip - 2); write(g, B.ribbon + 10, from + B.strip / 2 - .5); }
    else { c.fillStyle = INK; c.fillRect(0, 0, w, B.strip);
      for (const {g, from, to} of B.groups) { c.font = '600 14px "Familjen Grotesk"'; const mid = (from + to) / 2, one = c.measureText(g).width <= to - from + B.p, m = g.match(/^(.* and) (.*)$/);
        if (one || !m) write(g, mid, B.strip / 2, {a: 'center'}); else { write(m[1], mid, B.strip / 2 - 8, {a: 'center'}); write(m[2], mid, B.strip / 2 + 8, {a: 'center'}); } } }
    rated.slice(0, -1).forEach(r => { const v = upOf(cut[r.key]), s = String(cut[r.key]), o = {f: INK, a: 'center', font: '400 15px "Dela Gothic One"'};
      if (B.side) { c.fillStyle = WHITE; c.fillRect(v - 18, 0, 36, 24); write(s, v, 12.5, o); } else { c.fillStyle = WHITE; c.fillRect(0, h - v - 12, 40, 24); write(s, 20, h - v + .5, o); } });
  },
});

/* the two badges are told apart by color */
const row = TAM.templates.row; TAM.templates.row = a => a.badge === 'One unit' ? row(a).replace('class="badge"', 'class="badge unit"') : row(a);

/* the event's quote and its date on one side, the four points and their quotes on the other */
TAM.templates.detail = a => { const T = TAM.templates, e = a.evidence[0]; return `<div class="first">${T.quote(e, a)}${T.when(e, a)}</div><div class="explain">${T.matters(a)}<div class="parts">${D.parts.map(p => T.part(p, a)).join('')}</div>` +
  `${a.note ? `<section class="note">${TAM.esc(a.note)} <a href="${TAM.esc(a.note_url)}" target="_blank" rel="noopener">See the page</a></section>` : ''}</div>`; };

/* the tier tiles name their own field on the board */
TAM.templates.tier = (t, n) => { const i = D.tiers.indexOf(t), c = TAM.state.cut, k = D.tiers.map(x => x.key);
  const say = i < 0 ? 'no score' : i === 0 ? `${c[k[0]]} and up` : i === k.length - 1 ? `under ${c[k[i - 1]]}` : `${c[k[i]]} to ${c[k[i - 1]] - 1}`;
  return `<span class="n">${n}</span><span class="t">${TAM.esc(t.label)}</span><span class="r">${say}</span>`; };
})();
