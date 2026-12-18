// node record.js <page.html> <framesDir> [fps=15] [size=400]
// Films the deliverable itself (?rec=1 adds only the cursor, caption pill and end card) at a square phone-size viewport, DSF 2.
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [html,out,fpsA,sizeA]=process.argv.slice(2);const FPS=+(fpsA||15),S=+(sizeA||400);
fs.rmSync(out,{recursive:true,force:true});fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch();const p=await b.newPage({viewport:{width:S,height:S},deviceScaleFactor:2});
await p.goto('file://'+html+'?rec=1');await p.evaluate(()=>window.READY);
const end=await p.evaluate(()=>CFG.rec_end+3200);const n=Math.ceil(end/1000*FPS);
const log=[];
for(let i=0;i<=n;i++){const t=i*1000/FPS;
 const info=await p.evaluate(t=>{recAt(t);return{cap:document.querySelector('#cap').textContent,shown:document.querySelector('[data-testid=nshown]').textContent,sheet:document.body.classList.contains('open'),csv:document.querySelector('#csvM').classList.contains('on'),y:Math.round(scrollY)}},t);
 await p.screenshot({path:`${out}/f${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:92});
 log.push({i,t:Math.round(t),...info});}
fs.writeFileSync(out+'/timeline.json',JSON.stringify(log));
console.log('frames',n+1);await b.close();})();
