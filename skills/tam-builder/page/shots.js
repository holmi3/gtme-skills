// node shots.js <page.html> <out-folder> [--beside <site screenshot or page>]...
// Screenshots for the design check: first screen at 1440, 1280, 768 and 390 px, the list, an open row, the method section, and a
// moved points bar. With --beside, also a sheet with the first screen next to each reference (the company's homepage, your best earlier page).
const {chromium} = require('playwright'), fs = require('fs'), path = require('path');
const args = process.argv.slice(2), refs = []; for (let i; (i = args.indexOf('--beside')) >= 0;) refs.push(args.splice(i, 2)[1]); const [page, out] = args;
if (!out) { console.error('usage: node shots.js <page.html> <out-folder> [--beside <png or html>]...'); process.exit(2); }
fs.mkdirSync(out, {recursive: true}); const to = f => path.join(out, f), T = s => `[data-testid=${s}]`;
(async () => { const b = await chromium.launch(); const open = async (w, h, f) => { const p = await b.newPage({viewport: {width: w, height: h}, reducedMotion: 'reduce'}); await p.goto('file://' + path.resolve(f)); await p.waitForFunction(() => document.documentElement.dataset.ready || !window.TAM); await p.waitForTimeout(400); return p; };
  for (const [w, h] of [[1440, 900], [1280, 800], [768, 1024], [390, 844]]) { const p = await open(w, h, page); await p.screenshot({path: to(`first-${w}.png`)});
    if (w === 1440 || w === 390) { await p.screenshot({path: to(`full-${w}.png`), fullPage: true, clip: {x: 0, y: 0, width: w, height: Math.min(2600, await p.evaluate(() => document.documentElement.scrollHeight))}});
      await p.locator(T('row')).nth(1).click(); await p.locator(T('row')).nth(1).evaluate(e => scrollBy(0, e.getBoundingClientRect().top - 90)); await p.waitForTimeout(150); await p.screenshot({path: to(`open-${w}.png`)});
      await p.locator('[data-word=method]').evaluate(e => scrollBy(0, e.getBoundingClientRect().top - 120)); await p.waitForTimeout(150); await p.screenshot({path: to(`method-${w}.png`)}); }
    if (w === 1440) { await p.evaluate(() => scrollTo(0, 0)); await p.locator(T('grip')).first().focus(); for (let i = 0; i < 4; i++) await p.keyboard.press('PageUp'); await p.locator(T('tag')).first().click(); await p.waitForTimeout(150); await p.screenshot({path: to('moved-1440.png')});
      await p.evaluate(() => { TAM.state.tag.clear(); document.querySelector('[data-tam=reset-points]').click(); const v = TAM.view.el; v.scrollIntoView({block: 'center', behavior: 'instant'}); }); await p.waitForTimeout(200); const at = await p.evaluate(() => { const a = TAM.ordered()[2], q = TAM.view.pic.at(a), r = TAM.view.el.getBoundingClientRect(); return [r.left + q.x, r.top + q.y]; }); await p.mouse.move(...at); await p.waitForTimeout(150); await p.screenshot({path: to('hover-1440.png')}); }
    await p.close(); }
  if (refs.length) { const list = [to('first-1440.png')]; for (const [i, r] of refs.entries()) { if (/\.html?$/.test(r)) { const p = await open(1440, 900, r); await p.screenshot({path: to(`ref-${i + 1}.png`)}); await p.close(); list.push(to(`ref-${i + 1}.png`)); } else list.push(r); }
    const p = await b.newPage({viewport: {width: 960 * list.length, height: 640}}); await p.setContent(`<body style="margin:0;display:flex;gap:12px;background:#888">${list.map(f => `<img style="width:${948}px;height:600px;object-fit:cover;object-position:top" src="data:image/png;base64,${fs.readFileSync(f).toString('base64')}">`).join('')}</body>`); await p.waitForTimeout(300); await p.screenshot({path: to('beside.png')}); }
  await b.close(); console.log(`screenshots in ${out}`); })();
