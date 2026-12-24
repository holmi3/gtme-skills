// node study_site.js <https://company.com | file.html> <out-folder>
// Look before you design: opens the company's homepage in a real browser, screenshots it top to bottom on desktop and phone, and
// writes study.json with what the page is built from: colors, fonts, letter spacing, corners, borders, shadows, buttons, drawing methods.
// It reads one page, clicks nothing and signs in nowhere. If a site turns a script away, open it in your own browser tool instead.
if (process.argv.slice(2).some(a => a === '-h' || a === '--help')) { console.log('usage: node study_site.js <https://company.com | file.html> <out-folder>\nScreenshots a homepage on desktop and phone and writes study.json with its colors, fonts, corners, and buttons.'); process.exit(0); }
const {chromium} = require('playwright'), fs = require('fs'), path = require('path');
const [target, out] = process.argv.slice(2); if (!out) { console.error('usage: node study_site.js <url or file.html> <out-folder>'); process.exit(2); }
const url = /^https?:/.test(target) ? target : 'file://' + path.resolve(target);
fs.mkdirSync(out, {recursive: true});
const census = () => { const seen = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 3 && r.height > 3 && s.visibility !== 'hidden' && +s.opacity > .1; };
  const tally = {}, add = (k, v, n) => { if (!v || v === 'none' || v === 'normal' || v === '0px') return; (tally[k] ??= {})[v] = (tally[k][v] || 0) + n; }, type = [];
  for (const el of document.querySelectorAll('body *')) { if (!seen(el)) continue; const s = getComputedStyle(el), r = el.getBoundingClientRect(), own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.data.trim()).join(' ').trim();
    if (own) { add('fontsByText', s.fontFamily.split(',')[0].replace(/["']/g, ''), own.length); if (s.letterSpacing !== 'normal') add('letterSpacing', (parseFloat(s.letterSpacing) / parseFloat(s.fontSize)).toFixed(3) + 'em', own.length); add('textCase', s.textTransform, own.length);
      type.push({text: own.slice(0, 80), size: parseFloat(s.fontSize), weight: s.fontWeight, family: s.fontFamily.split(',')[0].replace(/["']/g, ''), lineHeight: s.lineHeight, letterSpacing: s.letterSpacing, color: s.color, tag: el.tagName}); }
    add('corners', s.borderRadius, 1); add('shadows', s.boxShadow, 1); if (parseFloat(s.borderTopWidth) > 0) add('borders', `${s.borderTopWidth} ${s.borderTopStyle} ${s.borderTopColor}`, 1);
    if (/gradient/.test(s.backgroundImage)) add('gradients', s.backgroundImage.slice(0, 220), Math.round(r.width * r.height / 1000)); else if (/url\(/.test(s.backgroundImage)) add('backgroundPictures', s.backgroundImage.slice(0, 160), Math.round(r.width * r.height / 1000));
    if (s.transform !== 'none' && !/^matrix\(1, 0, 0, 1/.test(s.transform)) add('tilts', s.transform, 1); add('clips', s.clipPath, 1); add('blends', s.mixBlendMode, 1); }
  const top = Object.fromEntries(Object.entries(tally).map(([k, v]) => [k, Object.entries(v).sort((a, b) => b[1] - a[1]).slice(0, 8)]));
  const buttons = [...document.querySelectorAll('a,button')].filter(seen).map(e => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return {text: e.innerText.trim().slice(0, 30), background: s.backgroundColor, color: s.color, corner: s.borderRadius, border: s.border, height: Math.round(r.height), weight: s.fontWeight, case: s.textTransform}; }).filter(b => b.text && (b.background !== 'rgba(0, 0, 0, 0)' || !/^0px/.test(b.border))).slice(0, 8);
  return {...top, buttons, biggestType: type.sort((a, b) => b.size - a.size).slice(0, 10), drawnWith: {svg: document.querySelectorAll('svg').length, canvas: document.querySelectorAll('canvas').length, video: document.querySelectorAll('video').length, images: document.images.length}, maxTextWidth: Math.round(Math.max(...[...document.querySelectorAll('main,section,header')].map(e => e.getBoundingClientRect().width), 0))}; };
(async () => { const b = await chromium.launch(), shots = [];
  for (const [name, w, h, max] of [['desktop', 1440, 900, 7], ['phone', 390, 844, 3]]) { const p = await b.newPage({viewport: {width: w, height: h}}); const r = await p.goto(url, {waitUntil: 'domcontentloaded', timeout: 45000}); if (r && r.status() >= 400) { console.error(`${url} answered ${r.status()}. Open it in your own browser tool, save screenshots here and write study.json by hand.`); process.exit(1); }
    await p.waitForTimeout(2500); const tall = await p.evaluate(() => document.documentElement.scrollHeight);
    for (let i = 0; i < max && i * h < tall; i++) { await p.evaluate(y => scrollTo(0, y), i * h); await p.waitForTimeout(700); const f = `${name}-${i + 1}.png`; await p.screenshot({path: path.join(out, f)}); shots.push(f); }
    if (name === 'desktop') { await p.evaluate(() => scrollTo(0, 0)); const probe = await p.evaluate(fs.readFileSync(path.join(__dirname, '../scripts/theme_probe.js'), 'utf8')); fs.writeFileSync(path.join(out, 'study.json'), JSON.stringify({...probe, ...await p.evaluate(census)}, null, 1)); } await p.close(); }
  await b.close(); console.log(`${shots.length} screenshots and study.json in ${out}. Look at every screenshot before you write design.json.`); })();
