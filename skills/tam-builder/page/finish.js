// node finish.js <page.html>
// Finds what makes a page look unfinished though every control works (tests.js covers those), at 1440, 1280 and 390 px:
// a big picture that is small or starts too low, names cut off with "...", half-empty cards, tier numbers off their rail,
// score blocks that hang or float, a points bar far below the picture or with a weight that can't be read. Each line says what to change.
if (process.argv.slice(2).some(a => a === '-h' || a === '--help')) { console.log('usage: node finish.js <page.html>\nChecks visual finish (picture size, clipped labels, card balance, tier rail, points bar) at 1440, 1280, and 390 px.'); process.exit(0); }
const {chromium} = require('playwright'), path = require('path');
const file = process.argv[2]; if (!file) { console.error('usage: node finish.js <page.html>'); process.exit(2); }
if (!require('fs').existsSync(file)) { console.error(`${file} does not exist`); process.exit(2); }
const LIMIT = {pictureSeen: .6, pictureArea: .22, offRail: 6, blockGap: 26, emptyCard: 44, emptyQuote: 90, pointsBelow: 2};

function measure() {
  const box = e => { const r = e.getBoundingClientRect(); return {top: r.top + scrollY, bottom: r.bottom + scrollY, w: r.width, h: r.height}; };
  const one = k => { const e = document.querySelector(`[data-tam=${k}]`); return e && e.offsetWidth ? box(e) : null; };
  const clear = c => c === 'rgba(0, 0, 0, 0)' || c === 'transparent', ownText = e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim());
  const shown = e => { const s = getComputedStyle(e); return e.getClientRects().length && s.visibility !== 'hidden'; };
  // a card: something with its own fill, frame or shadow that holds text, and is not a row, the picture or a full-width band
  const cards = [...document.querySelectorAll('main *, body > section *')].filter(e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
    if (r.width <= 220 || r.height <= 110 || r.width >= innerWidth * .97 || !shown(e) || e.closest('[data-tam=rows],[data-tam=picture],svg,dialog') || e.querySelector('[data-tam=picture],[data-tam=rows]')) return false;
    return s.boxShadow !== 'none' || parseFloat(s.borderTopWidth) > 0 && parseFloat(s.borderBottomWidth) > 0 || !clear(s.backgroundColor) && s.backgroundColor !== getComputedStyle(e.parentElement).backgroundColor; })
    .map(e => { const own = box(e), inside = [...e.querySelectorAll('*')].filter(k => shown(k) && (ownText(k) || /^(canvas|img|svg|button|input)$/i.test(k.tagName) || !clear(getComputedStyle(k).backgroundColor))).map(box);
      return {name: e.innerText.trim().split('\n')[0].slice(0, 40), above: Math.min(...inside.map(b => b.top)) - own.top, below: own.bottom - Math.max(...inside.map(b => b.bottom))}; }).filter(c => c.name);
  const cuts = document.querySelector('[data-tam=cuts]') || document.createElement('div'), seg = cuts.querySelector('.seg'), rail = seg ? box(seg) : {top: 0, bottom: 0}, blocks = [...cuts.querySelectorAll('.block')].map(box).filter(b => b.h > 1);
  const top = Math.min(...blocks.map(b => b.top)), low = Math.max(...blocks.map(b => b.bottom)), near = (a, b) => Math.abs(a - b) < 2;
  // every weight must be readable without dragging: its name shows, and name and number stay inside its own part
  const clip = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); }, parts = [...document.querySelectorAll('[data-tam=points] .pt')].map(e => ({at: e.getBoundingClientRect(), name: e.dataset.part, bits: [...e.querySelectorAll('.t, b')].filter(shown).map(clip)}));
  const weights = parts.filter(p => p.bits.length < 2 || p.bits.some(b => b.left < p.at.left - 1 || b.right > p.at.right - 2)).map(p => p.name);
  return {cards, weights, picture: one('picture'), points: one('points'),
    offRail: Math.max(0, ...[...cuts.querySelectorAll('.cut')].map(box).map(c => Math.max(c.top - rail.bottom, rail.top - c.bottom))),
    blocks: blocks.length ? {gap: rail.top - low, hanging: new Set(blocks.map(b => Math.round(b.bottom))).size > 1 && blocks.filter(b => near(b.top, top)).length > blocks.filter(b => near(b.bottom, low)).length} : null,
    cutOff: [...new Set([...document.querySelectorAll('body *')].filter(e => e.clientWidth && !e.children.length && getComputedStyle(e).textOverflow === 'ellipsis' && e.scrollWidth > e.clientWidth + 1).map(e => e.textContent.trim()))]};
}
function quoteSpace() { // the tallest empty stretch in the card that holds an open row's quote
  let e = document.querySelector('[data-testid=detail] [data-testid=quote]'), card = e?.closest('.quote'); if (!e) return 0;
  for (; e && e.dataset.testid !== 'detail'; e = e.parentElement) { const s = getComputedStyle(e); if (s.backgroundColor !== 'rgba(0, 0, 0, 0)' || s.backgroundImage !== 'none' || parseFloat(s.borderTopWidth) > 0 || s.boxShadow !== 'none') card = e; }
  if (!card) return 0; const c = card.getBoundingClientRect(); let low = c.top, gap = 0;
  for (const r of [...card.querySelectorAll('*')].filter(k => k.offsetHeight && [...k.childNodes].some(n => n.nodeType === 3 && n.data.trim())).map(k => k.getBoundingClientRect()).sort((a, b) => a.top - b.top)) { gap = Math.max(gap, r.top - low); low = Math.max(low, r.bottom); }
  return Math.round(Math.max(gap, c.bottom - low)); }

async function look(b, w, h) {
  const p = await b.newPage({viewport: {width: w, height: h}, reducedMotion: 'reduce'}), out = [], say = m => out.push(`${w}px: ${m}`);
  await p.goto('file://' + path.resolve(file)); if (!await p.waitForFunction(() => document.documentElement.dataset.ready, null, {timeout: 10000}).catch(() => 0)) { say('the page never finished loading; run tests.js first'); await p.close(); return out; }
  const m = await p.evaluate(measure), wide = w > 800, pic = m.picture;
  if (!pic) say('there is no big picture');
  else if (wide) { const seen = Math.max(0, Math.min(h, pic.bottom) - pic.top) / pic.h, area = pic.w * pic.h / (w * h);
    if (seen < LIMIT.pictureSeen) say(`only ${Math.round(seen * 100)}% of the big picture is on the first screen; shorten what sits above it, or put it beside the headline`);
    if (area < LIMIT.pictureArea) say(`the big picture is ${Math.round(area * 100)}% of the first screen; make it the main thing`);
    if (m.points && m.points.top > h * LIMIT.pointsBelow) say('the points bar is two screens down; bring it up near the picture'); }
  if (m.cutOff.length) say(`${m.cutOff.length} names or labels are cut off with "...": ${m.cutOff.slice(0, 5).join(', ')}; widen them, let them wrap or use a shorter name`);
  if (m.offRail > LIMIT.offRail) say(`a tier number sits ${Math.round(m.offRail)} px away from its rail; let .cut touch .seg`);
  if (m.weights.length) say(`the points bar cuts off or hides the name or number of: ${m.weights.join(', ')}; use a shorter label (set "short" on each part in page.json), smaller type or a wider bar`);
  if (m.blocks?.hanging) say('the score blocks hang from the top; stack them up from the rail');
  if (m.blocks?.gap > LIMIT.blockGap) say(`the score blocks sit ${Math.round(m.blocks.gap)} px above their rail; put them on it`);
  for (const c of m.cards) if (c.below - Math.max(c.above, 8) > LIMIT.emptyCard) say(`the card "${c.name}" is empty for its last ${Math.round(c.below)} px; fit it to its content`);
  const worst = []; for (const i of [0, 3, 8]) { const r = p.locator('[data-testid=row]').nth(i); if (!await r.count()) break; await r.click(); worst.push(await p.evaluate(quoteSpace)); await p.locator('[data-testid=row][aria-expanded=true]').click(); }
  if (Math.min(...worst) > LIMIT.emptyQuote) say(`the quote card of an open row has ${Math.min(...worst)} px of nothing in it, on every row tried; fit it to its content`);
  await p.close(); return out;
}
(async () => { const b = await chromium.launch(), bad = [...new Set((await Promise.all([[1440, 900], [1280, 900], [390, 844]].map(([w, h]) => look(b, w, h)))).flat())]; await b.close();
  console.log(bad.length ? 'Looks unfinished:\n- ' + bad.join('\n- ') : 'nothing looks unfinished'); process.exit(bad.length ? 1 : 0); })();
