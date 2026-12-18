// node tests.js <page.html> <accounts.json> [out.json]
// Checks the ranked sample page against its own data: counts, filters, search, details, CSV vs screen, download, 1280 px and 390 px.
const {chromium}=require('playwright');const fs=require('fs');
const [html,dataPath,outPath]=process.argv.slice(2);
const D=JSON.parse(fs.readFileSync(dataPath)),A=D.accounts,CUT=D.tiers||{high:80,medium:60};
const results=[];let fails=0;
const ok=(name,cond,info='')=>{results.push({name,pass:!!cond,info:String(info).slice(0,300)});if(!cond){fails++;console.log('FAIL',name,info)}};
const byTier=t=>A.filter(a=>a.tier===t).length;
(async()=>{const b=await chromium.launch();
for(const [w,h,tag] of [[1280,900,'desktop'],[390,844,'390px']]){
 const ctx=await b.newContext({viewport:{width:w,height:h},acceptDownloads:true});const p=await ctx.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
 await p.goto('file://'+html);await p.evaluate(()=>window.READY);
 const T=s=>`[${tag}] ${s}`;
 const shownN=async()=>+(await p.textContent('[data-testid=nshown]'));
 const rowRanks=async()=>p.$$eval('[data-testid=row]',rs=>rs.map(r=>+r.dataset.rank));
 const openFilters=async()=>{if(tag==='390px'){const vis=await p.isVisible('[data-testid=filters]');if(!vis)await p.click('[data-testid=mobile-filters]')}};
 ok(T('no script errors'),errs.length===0,errs.join('; '));
 ok(T('all rows listed'),(await shownN())===A.length&&(await rowRanks()).length===A.length,await shownN());
 ok(T('rows in rank order'),JSON.stringify(await rowRanks())===JSON.stringify(A.map(a=>a.rank)));
 const tiles=await p.$$eval('.tile',ts=>ts.map(t=>[t.dataset.tier,+t.querySelector('.tn').textContent]));
 ok(T('tile counts match data'),tiles.every(([t,n])=>n===byTier(t))&&tiles.reduce((s,x)=>s+x[1],0)===A.length,JSON.stringify(tiles));
 const scores=await p.$$eval('[data-testid=row]',rs=>rs.map(r=>r.querySelector('[data-testid=score]').textContent.trim()));
 ok(T('scores on screen match data'),scores.every((s,i)=>A[i].score==null?s==='no score':+s===A[i].score));
 const sc=A.filter(a=>a.score!=null);const TO={'High fit':0,'Medium fit':1,'Low fit':2};const grp=a=>TO[a.tier]*4+(a.lane==='switch'?2:0)+(a.unit?1:0);
 ok(T('scored rows descend within tier, lane and unit group, unknown size last'),sc.every((a,i)=>i===0||grp(sc[i-1])<grp(a)||(grp(sc[i-1])===grp(a)&&sc[i-1].score>=a.score))&&A.slice(sc.length).every(a=>a.score==null));
 if(A.some(a=>a.lane)){const sw=await p.$$eval('[data-testid=row]',rs=>rs.map(r=>!!r.querySelector('.sw')));ok(T('switch-play tag on exactly the switch rows'),sw.every((x,i)=>x===(A[i].lane==='switch')),sw.filter(Boolean).length);}
 ok(T('score = size points + event points'),sc.every(a=>a.score===a.fit+a.tim));
 ok(T('tier bands follow score'),A.every(a=>a.score==null?a.tier==='Size not found':a.tier===(a.score>=CUT.high?'High fit':a.score>=CUT.medium?'Medium fit':'Low fit')));
 // tier filters via tiles and chips
 for(const [t,c] of [['High fit','t-high'],['Medium fit','t-med'],['Low fit','t-low'],['Size not found','t-snf']]){
  await p.click(`[data-testid=tile-${c}]`);const n=await shownN();const tags=await p.$$eval('[data-testid=row] .tag',x=>x.map(e=>e.textContent));
  ok(T(`tile filter ${t}`),n===byTier(t)&&tags.length===n&&tags.every(x=>x===t),n);
  await p.click(`[data-testid=tile-${c}]`);
 }
 ok(T('tile toggles back to all'),(await shownN())===A.length);
 await openFilters();
 await p.click('[data-testid=chip-t-high]');await p.click('[data-testid=chip-t-med]');
 ok(T('two tier chips combine (OR)'),(await shownN())===byTier('High fit')+byTier('Medium fit'));
 // band + signal
 const bc={};A.filter(a=>['High fit','Medium fit'].includes(a.tier)).forEach(a=>bc[a.band]=(bc[a.band]||0)+1);const band=Object.keys(bc).sort((x,y)=>bc[y]-bc[x])[0];await p.check(`[data-band="${band}"]`);
 let exp=A.filter(a=>['High fit','Medium fit'].includes(a.tier)&&a.band===band);
 ok(T('tier + size band combine (AND)'),JSON.stringify(await rowRanks())===JSON.stringify(exp.map(a=>a.rank)),await shownN());
 const sig=A[0].sig;await p.check(`[data-sig="${sig}"]`);exp=exp.filter(a=>a.sig===sig);
 ok(T('tier + size + event combine'),JSON.stringify(await rowRanks())===JSON.stringify(exp.map(a=>a.rank)),exp.length);
 // CSV vs screen (filtered)
 let csv=await p.evaluate(()=>window.csvText());let lines=csv.split('\n');
 ok(T('CSV rows = rows on screen (filtered)'),lines.length-1===exp.length&&lines.slice(1).every((l,i)=>+l.split(',')[0]===exp[i].rank),lines.length-1);
 await p.click('[data-testid=csv-btn]');const pre=await p.textContent('[data-testid=csv-text]');
 ok(T('CSV preview shows the same text'),pre===csv);
 const [dl]=await Promise.all([p.waitForEvent('download'),p.click('[data-testid=csv-download]')]);
 const dtxt=fs.readFileSync(await dl.path(),'utf8');ok(T('downloaded CSV = preview'),dtxt===csv&&dl.suggestedFilename().endsWith('.csv'),dl.suggestedFilename());
 await p.click('#csvX');
 await p.click('[data-testid=clear]');ok(T('clear filters'),(await shownN())===A.length);
 csv=await p.evaluate(()=>window.csvText());lines=csv.split('\n');
 ok(T('CSV rows = all rows (unfiltered)'),lines.length-1===A.length);
 const hdr=lines[0].split(',');ok(T('CSV has source_url and size columns'),hdr.includes('source_url')&&hdr.includes('size_source')&&hdr.includes('fit_tier'),lines[0]);
 const urlCol=hdr.indexOf('source_url');
 ok(T('every CSV row has a source URL (or a stated reason)'),lines.slice(1).every((l,i)=>/https?:\/\//.test(l)||A[i].src_note));
 ok(T('unknown-size rows have an empty score in CSV'),A.filter(a=>a.score==null).every(a=>{const l=lines.find(x=>x.startsWith(a.rank+','));return l.split(',')[3]===''}));
 // search
 const pick=A[Math.floor(A.length/2)];await p.fill('[data-testid=search]',pick.n);
 ok(T('search finds a company'),(await rowRanks()).includes(pick.rank),pick.n);
 await p.fill('[data-testid=search]','zzzz-no-match');ok(T('search with no match shows empty state'),(await shownN())===0&&await p.isVisible('.empty'));
 await p.fill('[data-testid=search]','');
 // details: first 5, every unknown-size row, and 5 spread rows
 const idx=[...new Set([0,1,2,3,4,...A.map((a,i)=>a.score==null?i:-1).filter(i=>i>=0),20,40,60,80].filter(i=>i<A.length))];
 for(const i of idx){const a=A[i];
  await p.click(`[data-testid=row][data-rank="${a.rank}"]`);
  const h2=await p.textContent('#det h2');const wh=await p.textContent('[data-testid=why-head]');const q=await p.textContent('[data-testid=quote]');
  const links=await p.$$eval('#det a',x=>x.map(e=>e.href));
  const good=h2===a.n&&(a.score==null?/Not scored/.test(wh):wh.includes('Why it scores '+a.score))&&q.includes(a.tim_q.slice(0,40))&&(!a.tim_url||links.includes(a.tim_url))&&(!a.size_url||links.includes(a.size_url));
  ok(T(`detail #${a.rank} ${a.n}`),good,`${h2} | ${wh}`);
  await p.click('[data-testid=close]');
 }
 ok(T('detail closes'),!(await p.isVisible('[data-testid=detail]')));
 ok(T('contacts card says next step, not included'),/next step/i.test(await p.textContent('[data-testid=contacts]'))&&/not included/i.test(await p.textContent('[data-testid=contacts]')));
 ok(T('method section has profile, customer-fit check, coverage'),await p.$eval('[data-testid=method]',e=>/inferred/i.test(e.textContent)&&/Customer-fit check/i.test(e.textContent)&&/Coverage/i.test(e.textContent)));
 const ow=await p.evaluate(()=>document.documentElement.scrollWidth);ok(T('no sideways scroll'),ow<=w,ow);
 ok(T('no "ICP" wording on the page'),!(await p.evaluate(()=>/\bICP\b/.test(document.body.innerText))));
 ok(T('no script errors after use'),errs.length===0,errs.join('; '));
 await ctx.close();
}
await b.close();
const out={page:html,when:new Date().toISOString(),passed:results.filter(r=>r.pass).length,failed:fails,results};
if(outPath)fs.writeFileSync(outPath,JSON.stringify(out,null,1));
console.log(`passed ${out.passed} / ${results.length}`);process.exit(fails?1:0);})();
