// Performance + WebGL lifecycle on iPhone 13 emulation over http://dd.test (QA, read-only).
const {chromium,devices}=require('playwright');const fs=require('fs');
const ROOT='/home/user/1mpactfuls/draft-duel/';
const MB=x=>(x/1048576).toFixed(1);
(async()=>{
 const b=await chromium.launch({args:['--enable-precise-memory-info','--js-flags=--expose-gc']});
 const ctx=await b.newContext({...devices['iPhone 13'],deviceScaleFactor:1});
 await ctx.route('http://dd.test/**',r=>{const f=ROOT+new URL(r.request().url()).pathname.slice(1);
   if(!fs.existsSync(f))return r.fulfill({status:404,body:''});
   r.fulfill({body:fs.readFileSync(f),contentType:f.endsWith('.js')?'text/javascript':f.endsWith('.jpg')?'image/jpeg':'text/html'})});
 await ctx.addInitScript(()=>{window.__ctx=0;const o=HTMLCanvasElement.prototype.getContext;
   HTMLCanvasElement.prototype.getContext=function(t,...a){const r=o.call(this,t,...a);if(r&&/webgl/.test(t)&&!this.__counted){this.__counted=1;window.__ctx++}return r}});
 const p=await ctx.newPage();p.setDefaultTimeout(15000);
 const errs=[];p.on('pageerror',e=>errs.push(e.message.slice(0,160)));
 const cdp=await ctx.newCDPSession(p);
 const gc=()=>p.evaluate(async()=>{for(let i=0;i<3;i++){try{gc()}catch(e){}await new Promise(r=>setTimeout(r,50))}});
 const heap=()=>p.evaluate(()=>performance.memory.usedJSHeapSize);
 const res={};
 // 1. TTI
 const t0=Date.now();
 await p.goto('http://dd.test/index.html',{waitUntil:'domcontentloaded'});
 await p.waitForSelector('.tabs button[data-m=draft]',{state:'visible'});
 await p.click('.tabs button[data-m=draft]');
 res.tti_ms=Date.now()-t0;
 await p.waitForTimeout(1000);await gc();
 res.heap_load_MB=MB(await heap());
 res.webgl_ctx_after_load=await p.evaluate(()=>window.__ctx);
 // helper: 3D fight and fps
 const fps=async(rate)=>{await cdp.send('Emulation.setCPUThrottlingRate',{rate});
   await p.evaluate(()=>{window.__raf=0;const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>o(t=>{window.__raf++;cb(t)})});
   await p.evaluate(()=>DD.solo(['Thor'],['Loki']));
   const a=await p.evaluate(()=>window.__raf);await p.waitForTimeout(5000);const n=(await p.evaluate(()=>window.__raf))-a;
   await p.click('#f3x').catch(()=>{});await p.waitForTimeout(600);
   await cdp.send('Emulation.setCPUThrottlingRate',{rate:1});
   return {rafCallbacks5s:n,fps:+(n/5).toFixed(1)};};
 res.fps_throttled4=await fps(4);
 await p.waitForTimeout(800);
 res.fps_unthrottled=await fps(1);
 await p.waitForTimeout(800);
 // 3. heap after one fight
 await gc();res.heap_after_fight_closed_MB=MB(await heap());
 res.webgl_ctx_after_1_fight=await p.evaluate(()=>window.__ctx);
 // 4. three open/close cycles
 res.cycles=[];
 for(let i=1;i<=3;i++){
   await p.evaluate(()=>DD.solo(['Thor'],['Loki']));await p.waitForTimeout(6000);
   const mem=await p.evaluate(()=>({geo:F3&&F3.R.info.memory.geometries,tex:F3&&F3.R.info.memory.textures,prog:F3&&F3.R.info.programs&&F3.R.info.programs.length,canvases:document.querySelectorAll('canvas').length}));
   await p.click('#f3x');await p.waitForTimeout(1000);await gc();
   const row={cycle:i,heap_MB:MB(await heap()),ctx:await p.evaluate(()=>window.__ctx),overlayHidden:await p.locator('#f3').isHidden(),...mem};
   res.cycles.push(row);
 }
 res.page_errors=errs;
 console.log(JSON.stringify(res,null,1));
 await b.close();
})().catch(e=>{console.log('FAIL',e.message.split('\n')[0]);process.exit(1)});
