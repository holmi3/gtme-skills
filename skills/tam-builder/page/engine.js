/* The working parts of a TAM page: scoring, tier cut-offs, the points bar, filters, the list, open rows, CSV, hover card.
   There is no color, font or layout in this file, on purpose. Every company gets its own look.css, screen.html and
   look.js (references/bespoke-page.md). The contract between the two sides is in page/README.md. */
(() => {
const D = JSON.parse(document.getElementById('tam-data').textContent), A = D.accounts;
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const mount = k => $(`[data-tam="${k}"]`), mounts = k => $$(`[data-tam="${k}"]`);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const plural = (n, one, many) => `${n.toLocaleString('en-US')} ${n === 1 ? one : many}`;
const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const CALM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const PAGE = 100, MIN_SHARE = 5, SCALE = D.scale_min ?? 0;

/* ---- state ---- */
const RATED = D.tiers, HELD = D.held || [], GROUPS = [...RATED, ...HELD], CUTS = RATED.slice(0, -1);
const START = {share: Object.fromEntries(D.parts.map(p => [p.key, p.max])), cut: Object.fromEntries(CUTS.map(t => [t.key, t.min]))};
const S = {share: {...START.share}, cut: {...START.cut}, tier: new Set, tag: new Set, facet: Object.fromEntries(D.facets.map(f => [f.key, new Set])),
  q: '', open: null, shut: new Set(HELD.filter(h => h.shut).map(h => h.key)), limit: PAGE};
const TAG = Object.fromEntries(D.tags.map(t => [t.key, t])), TIER = Object.fromEntries(GROUPS.map(t => [t.key, t]));
A.forEach((a, i) => { a.base = i; a.hay = [a.name, a.domain, a.sub, a.why, TAG[a.tag]?.label, ...Object.values(a.facets)].join(' ').toLowerCase(); });
let L = [];

/* ---- scoring: a part's points are stretched to its share of the 100, rounded, then added, so a row always adds up ---- */
const round = v => Math.round(v * 10 ** D.decimals + 1e-7) / 10 ** D.decimals;
function score() {
  for (const a of A) {
    a.now = {}; a.total = null; a.tier = a.held;
    if (a.held) { for (const p of D.parts) if (a.parts[p.key] != null) a.now[p.key] = round(a.parts[p.key] / p.max * S.share[p.key]); continue; }
    let t = 0;
    for (const p of D.parts) t += a.now[p.key] = round((a.parts[p.key] ?? 0) / p.max * S.share[p.key]);
    a.total = round(t);
    a.tier = (CUTS.find(c => a.total >= S.cut[c.key]) || RATED[RATED.length - 1]).key;
  }
  const g = a => GROUPS.findIndex(t => t.key === a.tier) * 10 + (a.order || 0);
  L = [...A].sort((x, y) => g(x) - g(y) || (y.total ?? -1) - (x.total ?? -1) || x.base - y.base);
  L.forEach((a, i) => a.rank = i + 1);
}
/* skip = the filter being counted, so its own numbers don't collapse when it is used */
const match = (a, skip) => (skip === 'tier' || !S.tier.size || S.tier.has(a.tier)) && (skip === 'tag' || !S.tag.size || S.tag.has(a.tag)) &&
  D.facets.every(f => skip === f.key || !S.facet[f.key].size || S.facet[f.key].has(a.facets[f.key])) && (!S.q || a.hay.includes(S.q));
const shown = () => L.filter(a => match(a)), flip = (set, v) => set.has(v) ? set.delete(v) : set.add(v);
const filtering = () => S.tier.size || S.tag.size || S.q || D.facets.some(f => S.facet[f.key].size);
const range = t => { const i = RATED.indexOf(t); if (i < 0) return t.note || 'no score';
  return i === 0 ? `${S.cut[t.key]} and up` : i === RATED.length - 1 ? `under ${S.cut[RATED[i - 1].key]}` : `${S.cut[t.key]} to ${S.cut[RATED[i - 1].key] - (D.decimals ? .1 : 1)}`; };

/* ---- dates: always measured from the day the data was read, so the page never drifts ---- */
const ymd = s => { const [y, m, d] = String(s).split('-').map(Number); return {y, m, d}; };
const day = s => { if (!s) return ''; const {y, m, d} = ymd(s); return `${MON[m - 1]} ${d ? d + ', ' : ''}${y}`; };
function age(s) { const e = ymd(s), n = ymd(D.as_of), mo = (n.y - e.y) * 12 + n.m - e.m;
  const days = e.d ? Math.round((Date.UTC(n.y, n.m - 1, n.d) - Date.UTC(e.y, e.m - 1, e.d)) / 864e5) : null;
  return days !== null && days < 45 ? plural(days, 'day', 'days') + ' old' : mo < 1 ? 'this month' : `about ${plural(days !== null ? Math.round(days / 30.4) : mo, 'month', 'months')} old`; }
function yearLine(s) { /* the 12 months that end on as_of; at = where the event sits, 0 to 100 */
  const e = ymd(s), n = ymd(D.as_of), end = n.y * 12 + n.m, at = (e.y * 12 + e.m - 1 + ((e.d || 15) - 1) / 31 - (end - 12)) / 12 * 100;
  const now = 100 - (31 - n.d) / 31 / 12 * 100;
  return {at: Math.max(0, Math.min(now, at)), now, older: at < 0, months: Array.from({length: 12}, (_, i) => MON[(end - 12 + i) % 12])}; }

/* ---- templates: look.js may replace any of these through TAM.templates; keep the data-testid and data-* names ---- */
const cross = '<span class="plus" aria-hidden="true"></span>';
const T = {
  tier: (t, n) => `<span class="n">${n}</span><span class="t">${esc(t.label)}</span><span class="r">${range(t)}</span>`,
  tag: (t, n) => `<i class="dot"></i><span class="t">${esc(t.label)}</span> <span class="n">${n}</span>`,
  icon: a => `<span class="icon">${a.icon ? `<img src="${esc(a.icon)}" alt="">` : esc(a.name[0])}</span>`,
  /* one equal track per part, filled by the share of its own maximum, so widths never jump when the weights move */
  bar: a => `<span class="bar">${D.parts.map(p => `<span class="track" style="--c:var(--part-${p.key})"><i style="width:${(a.parts[p.key] ?? 0) / p.max * 100}%"></i></span>`).join('')}</span>`,
  row: a => `<span class="rank" data-testid="rank">${a.rank}</span>${T.icon(a)}<span class="who"><span class="name">${esc(a.name)}</span>${a.badge ? `<span class="badge">${esc(a.badge)}</span>` : ''}<span class="sub">${esc(a.sub)}</span></span>` +
    `<span class="reason">${a.tag ? `<span class="tag" style="--c:var(--tag-${a.tag})">${esc(TAG[a.tag].label)}</span>` : ''}<span class="line">${esc(a.why)}</span></span>` +
    `<span class="fact">${a.fact ? `<b>${esc(a.fact)}</b><small>${esc(a.fact_label)}</small>` : `<small>${esc(a.fact_missing || '')}</small>`}</span>` +
    `<span class="score">${a.total === null ? `<span class="none" data-testid="score">no score</span>` : `<b data-testid="score">${a.total}</b>${T.bar(a)}`}</span>${cross}`,
  quote: (e, a) => e ? `<figure class="quote"><blockquote data-testid="quote">${esc(e.quote)}</blockquote><figcaption><span><b>${esc(e.publisher)}</b><small>${esc(e.date_note || day(e.date))}</small></span><a class="source" href="${esc(e.url)}" target="_blank" rel="noopener">Read the source</a></figcaption></figure>`
    : `<figure class="quote bare"><p data-testid="quote">${esc(D.words.no_quote || 'No quotable line was found on its public pages.')}</p></figure>`,
  part: (p, a) => { const unknown = a.parts[p.key] == null; return `<section class="part" data-part="${p.key}" style="--c:var(--part-${p.key})"><header><span>${esc(p.label)}</span>${unknown && a.held ? '<b>?</b>' : `<b data-testid="part-${p.key}">${a.now[p.key]}<small> of ${S.share[p.key]}</small></b>`}</header>` +
    `<span class="track"><i style="width:${(a.parts[p.key] ?? 0) / p.max * 100}%"></i></span>${(a.receipt?.[p.key] || []).map(r => `<p>${r.url ? `<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.text)}</a>` : esc(r.text)}${r.quote ? ` <q>${esc(r.quote)}</q>` : ''}${r.note ? ` <small>${esc(r.note)}</small>` : ''}</p>`).join('')}${unknown && !a.receipt?.[p.key]?.length ? `<p><small>${esc(p.unknown || 'Not known yet')}</small></p>` : ''}${a.held && !unknown ? '<p><small>For reference. It has no total.</small></p>' : ''}</section>`; },
  when: (e, a) => { if (!e?.date || TIER[a.held]?.matters) return ''; /* a row with no score has no "now" */ const y = yearLine(e.date); return `<section class="when"><header><span>Why now</span><small>${esc(e.date_note || day(e.date))}, ${e.date_note ? 'date of the page' : age(e.date)}</small></header>` +
    `<div class="year" aria-hidden="true"><span class="axis"></span><span class="fade" style="left:${y.at}%;width:${y.now - y.at}%"></span><i class="mark${y.older ? ' older' : ''}" style="left:${y.at}%"></i>${y.months.map((m, i) => `<span class="m" style="left:${(i + .5) / 12 * 100}%">${m}</span>`).join('')}</div></section>`; },
  more: a => a.evidence.length < 2 ? '' : `<section class="more"><header>${plural(a.evidence.length - 1, 'more signal', 'more signals')}</header><ul>${a.evidence.slice(1).map(e => `<li><b>${esc(e.label)}</b> “${esc(e.quote)}” <a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.publisher)}</a> <small>${esc(e.date_note || day(e.date))}</small></li>`).join('')}</ul></section>`,
  matters: a => `<section class="matters"><header>${esc(TIER[a.held]?.matters || `Why it matters to ${D.seller}`)}</header><p>${esc(a.why_seller)}</p>${a.owner ? `<p class="owner"><b>Start with</b> ${esc(a.owner)}${a.owner_basis ? ` <small>${esc(a.owner_basis)}</small>` : ''}</p>` : ''}</section>`,
  detail: a => `${T.quote(a.evidence[0], a)}<div class="explain">${T.matters(a)}` +
    `<div class="parts">${D.parts.map(p => T.part(p, a)).join('')}</div>${T.when(a.evidence[0], a)}${a.note ? `<section class="note">${esc(a.note)}${a.note_url ? ` <a href="${esc(a.note_url)}" target="_blank" rel="noopener">See the page</a>` : ''}</section>` : ''}${T.more(a)}</div>`,
  tip: a => `<div class="top"><b class="name">${esc(a.name)}</b><span class="n">${a.total ?? ''}</span></div><p>${esc(a.why)}</p>${a.total === null ? `<small>${esc(TIER[a.held].label)}, so no score</small>` : `<dl>${D.parts.map(p => `<div style="--c:var(--part-${p.key})"><dt>${esc(p.short || p.label)}</dt><dd>${a.now[p.key]}</dd></div>`).join('')}</dl>`}`,
};

/* ---- controls ---- */
function tiers() { const el = mount('tiers'); if (!el) return;
  el.innerHTML = GROUPS.filter(t => RATED.includes(t) || A.some(a => a.held === t.key)).map(t => `<button class="tier" data-testid="tier" data-tier="${t.key}" style="--c:var(--tier-${t.key})" aria-pressed="${S.tier.has(t.key)}">${T.tier(t, A.filter(a => a.tier === t.key && match(a, 'tier')).length)}</button>`).join('');
  $$('.tier', el).forEach(b => b.onclick = () => { flip(S.tier, b.dataset.tier); render(); $(`.tier[data-tier="${b.dataset.tier}"]`, el).focus({preventScroll: true}); }); }
function tags() { const el = mount('tags'); if (!el) return;
  el.innerHTML = D.tags.map(t => `<button class="chip" data-testid="tag" data-tag="${t.key}" style="--c:var(--tag-${t.key})" aria-pressed="${S.tag.has(t.key)}">${T.tag(t, A.filter(a => a.tag === t.key && match(a, 'tag')).length)}</button>`).join('');
  $$('.chip', el).forEach(b => b.onclick = () => { flip(S.tag, b.dataset.tag); render(); $(`.chip[data-tag="${b.dataset.tag}"]`, el).focus({preventScroll: true}); }); }
let queued = 0; /* a drag redraws once per frame, however many moves arrive */
const soon = () => { queued = queued || requestAnimationFrame(render); };
function slider(h, box, get, set) { /* pointer and arrow keys for one draggable handle; set() gets a value from 0 to 100 across the box */
  h.onpointerdown = e => { e.preventDefault(); h.focus({preventScroll: true}); h.setPointerCapture(e.pointerId); const at = h.getBoundingClientRect(), off = e.clientX - at.left - at.width / 2;
    h.onpointermove = m => { const r = box.getBoundingClientRect(); set((m.clientX - off - r.left) / r.width * 100); }; h.onpointerup = h.onpointercancel = () => { h.onpointermove = null; if (queued) render(); }; };
  h.onkeydown = e => { const d = {ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -5, PageUp: 5}[e.key]; if (d) { e.preventDefault(); set(get() + d, d); } }; }
const pct = v => (v - SCALE) / (100 - SCALE) * 100;
function cuts() { const el = mount('cuts'); if (!el) return;
  if (!el.firstChild) { el.innerHTML = `<div class="bins"></div><div class="rail">${[...RATED].reverse().map(t => `<span class="seg" data-tier="${t.key}" style="--c:var(--tier-${t.key})"></span>`).join('')}${CUTS.map(t => `<button class="cut" role="slider" data-testid="cut" data-tier="${t.key}" style="--c:var(--tier-${t.key})" aria-label="${esc(t.label)} starts at" aria-valuemin="${SCALE}" aria-valuemax="100"></button>`).join('')}</div>`;
    const rail = $('.rail', el);
    CUTS.forEach((t, i) => { const h = $(`.cut[data-tier="${t.key}"]`, el);
      slider(h, rail, () => pct(S.cut[t.key]), (v, step) => { const gap = Math.ceil((h.offsetWidth + 4) / rail.clientWidth * (100 - SCALE));
        const want = step ? S.cut[t.key] + step : Math.round(SCALE + v / 100 * (100 - SCALE)), hi = i ? S.cut[CUTS[i - 1].key] - gap : 100, lo = i < CUTS.length - 1 ? S.cut[CUTS[i + 1].key] + gap : SCALE + 1;
        S.cut[t.key] = Math.max(Math.min(lo, S.cut[t.key]), Math.min(Math.max(hi, S.cut[t.key]), want)); step ? render() : soon(); }); }); }
  const size = 2, n = Math.ceil((100 - SCALE) / size), bins = Array.from({length: n}, () => []);
  for (const a of L) if (a.total !== null) bins[Math.max(0, Math.min(n - 1, Math.floor((a.total - SCALE) / size)))].push(a);
  const top = Math.max(1, ...bins.map(b => b.length)), many = A.length > 160;
  $('.bins', el).innerHTML = bins.map(b => { const on = b.filter(a => match(a)).length;
    return `<span class="bin">${many ? RATED.map(t => { const k = b.filter(a => a.tier === t.key && match(a)).length; return k ? `<i class="block" style="--c:var(--tier-${t.key});height:${k / top * 100}%"></i>` : ''; }).reverse().join('') + (b.length - on ? `<i class="block off" style="height:${(b.length - on) / top * 100}%"></i>` : '')
      : [...b].reverse().map(a => `<i class="block${match(a) ? '' : ' off'}" style="--c:var(--tier-${a.tier});height:${100 / top}%"></i>`).join('')}</span>`; }).join('');
  let left = 0; for (const t of [...RATED].reverse()) { const i = RATED.indexOf(t), right = i ? pct(S.cut[RATED[i - 1].key]) : 100, s = $(`.seg[data-tier="${t.key}"]`, el); s.style.left = left + '%'; s.style.width = right - left + '%'; left = right; }
  for (const t of CUTS) { const h = $(`.cut[data-tier="${t.key}"]`, el); h.style.left = pct(S.cut[t.key]) + '%'; h.textContent = S.cut[t.key]; h.setAttribute('aria-valuenow', S.cut[t.key]); } }
function points() { const el = mount('points'); if (!el) return;
  if (!el.firstChild) { el.innerHTML = D.parts.map(p => `<span class="pt" data-part="${p.key}" style="--c:var(--part-${p.key})"><span class="t"></span><b></b></span>`).join('') + D.parts.slice(1).map((p, i) => `<button class="grip" role="slider" data-testid="grip" data-i="${i}" aria-label="Points for ${esc(D.parts[i].label)}, taken from ${esc(p.label)}" aria-valuemin="${MIN_SHARE}"></button>`).join('');
    $$('.grip', el).forEach((h, i) => { const a = D.parts[i].key, b = D.parts[i + 1].key, before = () => D.parts.slice(0, i).reduce((s, p) => s + S.share[p.key], 0);
      slider(h, el, () => before() + S.share[a], (v, step) => { const both = S.share[a] + S.share[b], w = step ? S.share[a] + step : Math.round(v - before());
        S.share[a] = Math.max(MIN_SHARE, Math.min(both - MIN_SHARE, w)); S.share[b] = both - S.share[a]; step ? render() : soon(); }); }); }
  let x = 0; D.parts.forEach((p, i) => { const e = $(`.pt[data-part="${p.key}"]`, el), w = S.share[p.key]; e.style.left = x + '%'; e.style.width = w + '%'; $('b', e).textContent = w; x += w;
    const t = $('.t', e); t.textContent = p.label; e.classList.remove('thin'); if (e.scrollWidth > e.clientWidth + 1) t.textContent = p.short || p.label; if (e.scrollWidth > e.clientWidth + 1) e.classList.add('thin'); e.classList.toggle('slim', w / 100 * el.clientWidth < 44);
    const h = $(`.grip[data-i="${i}"]`, el); if (h) { h.style.left = x + '%'; h.setAttribute('aria-valuenow', w); h.setAttribute('aria-valuemax', w + S.share[D.parts[i + 1].key] - MIN_SHARE); } }); }
function filters() { const el = mount('filters'); if (!el) return;
  if (!el.firstChild) { el.innerHTML = D.facets.map(f => `<div class="pop" data-facet="${f.key}"><button class="open" data-testid="facet" aria-expanded="false"></button><div class="menu"></div></div>`).join('');
    $$('.pop', el).forEach(p => $('.open', p).onclick = () => { const on = !p.classList.contains('on'); closePops(); p.classList.toggle('on', on); $('.open', p).setAttribute('aria-expanded', on); }); }
  for (const f of D.facets) { const p = $(`.pop[data-facet="${f.key}"]`, el), s = S.facet[f.key];
    $('.open', p).innerHTML = `${esc(f.label)} <b>${s.size > 1 ? s.size + ' picked' : s.size ? esc([...s][0]) : 'any'}</b>`;
    $('.menu', p).innerHTML = f.values.map(v => `<label><input type="checkbox" value="${esc(v)}" ${s.has(v) ? 'checked' : ''}><span>${esc(v)}</span><small>${A.filter(a => match(a, f.key) && a.facets[f.key] === v).length}</small></label>`).join('');
    $$('input', p).forEach(i => i.onchange = () => { flip(s, i.value); render(); $$('input', p).find(x => x.value === i.value).focus(); }); } }
const closePops = () => $$('.pop.on').forEach(p => { p.classList.remove('on'); $('.open', p).setAttribute('aria-expanded', false); });

/* ---- the list ---- */
function rows() { const el = mount('rows'), all = shown(), open = all.filter(a => !S.shut.has(a.tier)), s = open.slice(0, S.limit); let h = '';
  for (const t of GROUPS) { const g = all.filter(a => a.tier === t.key); if (!g.length) continue; const shut = S.shut.has(t.key), vis = s.filter(a => a.tier === t.key); if (!shut && !vis.length) continue;
    const late = [...new Set(g.filter(a => a.order).map(a => a.order_note))].filter(Boolean).join(', ');
    h += `<section class="group" data-tier="${t.key}" style="--c:var(--tier-${t.key})"><button class="head" data-testid="group" aria-expanded="${!shut}"><i class="dot"></i><span class="t">${esc(t.label)}</span><small>${plural(g.length, 'account', 'accounts')}${t.means ? `. ${esc(t.means)}` : ''}${late ? `. ${esc(late)}` : ''}</small><span class="chev" aria-hidden="true"></span></button>`;
    if (!shut) h += vis.map(a => { const o = S.open === a.id; return `<article class="item${o ? ' on' : ''}" data-id="${esc(a.id)}" style="--c:var(--tag-${a.tag || 'none'})"><button class="row" data-testid="row" data-id="${esc(a.id)}" data-tier="${a.tier}" aria-expanded="${o}">${T.row(a)}</button>${o ? `<div class="detail" data-testid="detail">${T.detail(a)}</div>` : ''}</article>`; }).join('');
    h += '</section>'; }
  if (open.length > s.length) h += `<button class="next" data-testid="next">Show ${Math.min(PAGE, open.length - s.length)} more of ${open.length.toLocaleString('en-US')}</button>`;
  el.innerHTML = h || `<p class="empty" data-testid="empty">No account matches. Clear a filter to see more.</p>`;
  $$('.row', el).forEach(r => r.onclick = () => { S.open = S.open === r.dataset.id ? null : r.dataset.id; const y = r.getBoundingClientRect().top; rows(); const n = rowOf(r.dataset.id); scrollBy({top: n.getBoundingClientRect().top - y, behavior: 'instant'}); n.focus({preventScroll: true}); });
  $$('.head', el).forEach(b => b.onclick = () => { const k = b.parentElement.dataset.tier; flip(S.shut, k); rows(); $(`.group[data-tier="${k}"] .head`, el).focus({preventScroll: true}); });
  const more = $('.next', el); if (more) more.onclick = () => { const at = s.length; S.limit += PAGE; rows(); $$('.row', el)[at]?.focus({preventScroll: true}); };
  mounts('count').forEach(e => e.textContent = all.length.toLocaleString('en-US')); }
const rowOf = id => $(`.row[data-id="${CSS.escape(id)}"]`);
function openAccount(a) { S.open = a.id; S.shut.delete(a.tier); const i = shown().filter(x => !S.shut.has(x.tier)).indexOf(a); if (i >= S.limit) S.limit = Math.ceil((i + 1) / PAGE) * PAGE; hover(null); rows();
  const bar = $('[data-sticky]')?.offsetHeight || 0; scrollTo({top: rowOf(a.id).getBoundingClientRect().top + scrollY - bar - 12, behavior: CALM ? 'instant' : 'smooth'}); rowOf(a.id).focus({preventScroll: true}); }

/* ---- CSV: the rows the page shows, in the order it shows them ---- */
const pick = (a, path) => path === 'tier' ? TIER[a.tier].label : path === 'tag' ? TAG[a.tag]?.label : path === 'evidence' ? a.evidence.map(e => e.url).join(' ') : path.startsWith('ev.') ? a.evidence[0]?.[path.slice(3)] : path.startsWith('part.') ? a.now[path.slice(5)] : path.startsWith('facet.') ? a.facets[path.slice(6)] : a[path];
const cell = v => { v = String(v ?? ''); if (/^[=+\-@\t\r]/.test(v) && isNaN(v)) v = "'" + v; return /[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
const csv = () => [D.csv.map(c => c[0]).join(',')].concat(shown().map(a => D.csv.map(c => cell(pick(a, c[1]))).join(','))).join('\n');
function wireCsv() { const box = document.createElement('dialog'); box.className = 'csv'; box.setAttribute('aria-label', 'CSV preview'); box.dataset.testid = 'csv-box';
  box.innerHTML = '<h2>The list as a CSV</h2><p></p><pre tabindex="0" data-testid="csv-text"></pre><div class="acts"><button class="btn save" data-testid="csv-save">Download CSV</button><button class="btn quiet close">Close</button></div>'; document.body.append(box);
  mounts('csv').forEach(b => b.onclick = () => { const t = csv(), n = shown().length; $('pre', box).textContent = t; $('p', box).textContent = `${plural(n, 'account', 'accounts')}, with ${n === 1 ? 'its' : 'their'} source links. It matches what the page shows now.`; box.showModal(); });
  $('.close', box).onclick = () => box.close(); box.onclick = e => { if (e.target === box) box.close(); };
  $('.save', box).onclick = () => { const u = URL.createObjectURL(new Blob([csv()], {type: 'text/csv'})), l = document.createElement('a'); l.href = u; l.download = D.csv_name; document.body.append(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 1000); }; }

/* ---- the big picture: look.js draws it, this side sizes it, times it and handles the pointer ---- */
const V = {pic: null, el: null, hot: null, t: CALM ? 1 : 0, w: 0, h: 0, tap: null, seen: true}, tip = document.createElement('div');
tip.className = 'tip'; tip.setAttribute('role', 'status'); tip.dataset.testid = 'tip'; tip.hidden = true;
function paint(time = performance.now()) { if (!V.pic || !V.w) return; /* nothing to draw on until fit() has measured it */ const s = {t: V.t, time: CALM ? 0 : time, hot: V.hot, w: V.w, h: V.h, small: innerWidth <= 860, accounts: L, match: a => match(a), cut: S.cut, share: S.share, filtering: !!filtering()};
  if (V.ctx) { V.ctx.setTransform(V.dpr, 0, 0, V.dpr, 0, 0); V.ctx.globalAlpha = 1; V.ctx.globalCompositeOperation = 'source-over'; V.ctx.clearRect(0, 0, V.w, V.h); V.pic.draw(V.ctx, s); } else V.pic.draw(V.el, s); }
function fit() { if (!V.pic) return; V.w = V.el.clientWidth; V.h = V.el.clientHeight; V.dpr = Math.min(2, devicePixelRatio || 1); if (V.ctx) { V.el.width = V.w * V.dpr; V.el.height = V.h * V.dpr; }
  V.pic.layout?.({w: V.w, h: V.h, small: innerWidth <= 860, accounts: L}); paint(); }
function hover(a) { if (a === V.hot) return; V.hot = a; paint(); if (!a) { tip.hidden = true; return; } tip.innerHTML = T.tip(a); tip.hidden = false; tip.style.setProperty('--c', `var(--tag-${a.tag || 'none'})`);
  const r = V.el.getBoundingClientRect(), p = V.pic.at(a), x = r.left + p.x, y = r.top + p.y, w = tip.offsetWidth, h = tip.offsetHeight, gap = 20;
  let left = x + gap, top = y - h / 2; if (left + w > innerWidth - 8) left = x - gap - w; if (left < 8) { left = Math.max(8, Math.min(innerWidth - w - 8, x - w / 2)); top = y + gap + h > innerHeight - 8 ? y - gap - h : y + gap; }
  tip.style.left = left + 'px'; tip.style.top = Math.max(8, Math.min(innerHeight - h - 8, top)) + 'px'; }
function wirePicture() { const box = mount('picture'); if (!box || !V.pic) return; V.el = document.createElement(V.pic.dom ? 'div' : 'canvas'); V.el.className = 'art'; V.el.setAttribute('role', 'img'); V.el.setAttribute('aria-label', V.pic.label); V.el.dataset.testid = 'art'; box.prepend(V.el); document.body.append(tip); if (!V.pic.dom) V.ctx = V.el.getContext('2d');
  const at = e => { const r = V.el.getBoundingClientRect(), a = V.pic.hit(e.clientX - r.left, e.clientY - r.top); return a && match(a) ? a : null; };
  V.el.onpointermove = e => { if (e.pointerType !== 'touch') hover(at(e)); V.el.style.cursor = V.hot ? 'pointer' : ''; }; V.el.onpointerleave = e => { if (e.pointerType !== 'touch') hover(null); };
  V.el.onclick = e => { const a = at(e); if (e.pointerType === 'touch' && a && V.tap !== a) { V.tap = a; hover(a); return; } V.tap = null; a ? openAccount(a) : hover(null); };
  addEventListener('scroll', () => hover(null), {passive: true});
  new IntersectionObserver(x => V.seen = x[0].isIntersecting).observe(V.el);
  if (CALM) return; const t0 = performance.now(), ms = V.pic.ms || 1200, loop = n => { V.t = Math.min(1, Math.max(0, (n - t0) / ms)); if (V.seen || V.t < 1) paint(n); if (V.t < 1 || V.pic.live) requestAnimationFrame(loop); }; requestAnimationFrame(loop); }

/* ---- start ---- */
function render() { cancelAnimationFrame(queued); queued = 0; S.limit = PAGE; score(); tiers(); tags(); cuts(); points(); filters(); rows(); paint();
  mounts('clear').forEach(b => b.hidden = !filtering()); mounts('reset-cuts').forEach(b => b.hidden = CUTS.every(t => S.cut[t.key] === START.cut[t.key])); mounts('reset-points').forEach(b => b.hidden = D.parts.every(p => S.share[p.key] === START.share[p.key])); }
const clear = () => { S.tier.clear(); S.tag.clear(); S.q = ''; for (const f of D.facets) S.facet[f.key].clear(); mounts('search').forEach(i => i.value = ''); };
window.TAM = {data: D, state: S, templates: T, esc, css, day, age, csv, match, open: openAccount, ordered: () => L, tagOf: k => TAG[k], tierOf: k => TIER[k], picture: p => V.pic = p, view: V,
  start() { for (const e of $$('[data-word]')) e.innerHTML = D.words[e.dataset.word] ?? '';
    mounts('search').forEach(i => i.oninput = () => { S.q = i.value.trim().toLowerCase(); render(); }); mounts('clear').forEach(b => b.onclick = () => { clear(); render(); mount('search')?.focus({preventScroll: true}); });
    mounts('reset-cuts').forEach(b => b.onclick = () => { S.cut = {...START.cut}; render(); $('.cut', mount('cuts')).focus({preventScroll: true}); }); mounts('reset-points').forEach(b => b.onclick = () => { S.share = {...START.share}; render(); $('.grip', mount('points')).focus({preventScroll: true}); });
    addEventListener('click', e => { if (!e.target.closest('.pop') && document.contains(e.target)) closePops(); }); addEventListener('keydown', e => { if (e.key !== 'Escape') return; const p = $('.pop.on .open'); closePops(); p?.focus(); });
    wireCsv(); score(); let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { hover(null); fit(); points(); cuts(); }, 80); });
    return document.fonts.ready.then(() => Promise.all([...document.fonts].map(f => f.load().catch(() => 0)))).then(() => { render(); wirePicture(); fit(); render(); document.documentElement.dataset.ready = '1'; }); }};
})();
