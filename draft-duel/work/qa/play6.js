const {chromium,devices}=require('playwright');
const fs=require('fs');const OUT='/tmp/dd/qa/',ROOT='/home/user/1mpactfuls/draft-duel/';
const MODES=(process.env.MODES||'budget,daily,gaunt,guess,hilo,tourney').split(',');
const MAXSTEPS=60;
(async()=>{
 const b=await chromium.launch();const ctx=await b.newContext({...devices['iPhone 13'],deviceScaleFactor:1});const p=await ctx.newPage();
 p.setDefaultTimeout(8000);
 await p.route('http://dd.test/**',r=>{const f=ROOT+new URL(r.request().url()).pathname.slice(1);
   if(!fs.existsSync(f))return r.fulfill({status:404,body:''});
   r.fulfill({body:fs.readFileSync(f),contentType:f.endsWith('.js')?'text/javascript':f.endsWith('.jpg')?'image/jpeg':'text/html'})});
 const errs=[];p.on('pageerror',e=>errs.push('pageerror: '+e.message.slice(0,200)));
 p.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('console: '+m.text().slice(0,200))});
 const t0=Date.now();
 await p.goto('http://dd.test/index.html');await p.waitForSelector('.tabs button[data-m=draft]');
 await p.evaluate(()=>{try{DD.S.sound=false}catch(e){}});
 const report={};
 const overflow=()=>p.evaluate(()=>{
   const W=innerWidth;const sw=document.documentElement.scrollWidth;
   const cut=[];
   for(const el of document.querySelectorAll('body *')){
     const r=el.getBoundingClientRect();if(r.width<2||r.height<2)continue;
     const cs=getComputedStyle(el);if(cs.display==='none'||cs.visibility==='hidden')continue;if(el.closest('.tabs'))continue;
     if(r.right>W+1||r.left<-1){cut.push((el.id?'#'+el.id:el.tagName.toLowerCase()+(el.className&&typeof el.className==='string'?'.'+el.className.split(' ')[0]:''))+' x='+Math.round(r.left)+'..'+Math.round(r.right))}
   }
   return {sw,W,cut:[...new Set(cut)].slice(0,8)};
 });
 const candSel=['#go:not([disabled])','#go2:not([hidden]):not([disabled])','#cL.can','#cR.can','#panel button:not([disabled])','#panel .row','[data-gopt]','[data-bu]','[data-tn]','.row.open','[data-i]:not([disabled])'];
 const cands=()=>p.evaluate((sels)=>{const out=[];const seen=new Set();let n=0;
   for(const s of sels)for(const el of document.querySelectorAll(s)){
     if(seen.has(el))continue;seen.add(el);const r=el.getBoundingClientRect();const cs=getComputedStyle(el);
     if(r.width<2||r.height<2||cs.visibility==='hidden'||el.closest('[hidden]'))continue;
     if(el.closest('.tabs,#sheet,#f3,#whoBtn'))continue;
     el.setAttribute('data-qa',String(n));
     out.push({sel:'[data-qa="'+n+'"]',label:el.id?'#'+el.id:(el.tagName.toLowerCase()+':'+(el.textContent||'').trim().slice(0,24))});n++;
   }return out},candSel);
 const sig=()=>p.evaluate(()=>[document.querySelector('#panel')?.innerText||'',document.querySelector('#prompt')?.innerText||'',document.querySelector('#go')?.innerText||'',document.querySelector('#cL')?.innerText||'',document.querySelector('#cR')?.innerText||''].join('|').slice(0,4000));
 const idle=()=>p.waitForFunction(()=>!(typeof DD!=='undefined'&&DD.busy),null,{timeout:6000}).catch(()=>{});
 for(const m of MODES){
   const R={steps:0,clicks:0,stuck:0,ended:false,endHow:'',errsBefore:errs.length,overflow:[],cut:[],notes:[]};
   try{await p.click(`.tabs button[data-m=${m}]`,{timeout:5000})}catch(e){
     const blk=await p.evaluate(()=>{const b=document.querySelector('.tabs button[data-m=tourney]');return 'tab blocked by: '+(document.elementFromPoint(...(()=>{const r=document.querySelector('.tabs button[data-m=draft]').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})())?.outerHTML.slice(0,160))});
     console.log('TAB_FAIL',m,blk);await p.keyboard.press('Escape');await p.waitForTimeout(300);
     await p.click(`.tabs button[data-m=${m}]`,{timeout:5000,force:true}).catch(()=>{});}
   await p.waitForTimeout(500);await idle();
   await p.screenshot({path:OUT+`play_${m}_start.png`});
   let prev='',same=0;
   for(let k=0;k<MAXSTEPS;k++){
     R.steps=k+1;
     const ov=await overflow();if(ov.sw>ov.W&&R.overflow.length<3)R.overflow.push({step:k,sw:ov.sw,W:ov.W});
     if(ov.cut.length)R.cut=[...new Set([...R.cut,...ov.cut])].slice(0,12);
     const goTxt=await p.$eval('#go',e=>e.innerText.trim()).catch(()=>'');
     const s=await p.evaluate(()=>{const h=(document.querySelector('#panel')?.innerHTML||'')+'|'+(document.querySelector('#prompt')?.innerText||'')+'|'+(document.querySelector('#go')?.outerHTML||'')+(document.querySelector('#cL')?.className||'')+(document.querySelector('#cR')?.className||'');let x=0;for(let i=0;i<h.length;i++)x=(x*31+h.charCodeAt(i))|0;return x+':'+h.length});
     if(/Play again|New (round|daily|game|run)|Start over/i.test(goTxt)&&!/^$/.test(goTxt)){R.ended=true;R.endHow='go button: '+goTxt;break}
     if(s===prev){same++}else same=0;prev=s;
     if(same>=5){await p.screenshot({path:OUT+`play_${m}_stuck.png`});R.stuck++;R.notes.push('no state change for 5 steps at step '+k+': '+(await cands()).slice(0,5).map(c=>c.label).join(' ; '));break}
     const cs=await cands();
     if(!cs.length){ // nothing clickable: check for end text
       R.notes.push('no clickable element at step '+k+'; panel: '+s.slice(0,160));
       await p.waitForTimeout(800);if(!(await cands()).length){R.ended=R.ended||false;break}
       continue}
     await p.waitForTimeout(250);const pick=cs[Math.floor(Math.random()*cs.length)];
     const target=cs.find(c=>c.label==='#go')||pick;
     try{await p.locator(target.sel).first().click({timeout:3000});R.clicks++}
     catch(e){R.notes.push('click failed '+target.label+': '+e.message.split('\n')[0].slice(0,120))}
     await p.waitForTimeout(900);await idle();
   }
   const ovE=await overflow();
   if(ovE.sw>ovE.W)R.overflow.push({step:'end',sw:ovE.sw,W:ovE.W});
   if(ovE.cut.length)R.cut=[...new Set([...R.cut,...ovE.cut])].slice(0,12);
   await p.screenshot({path:OUT+`play_${m}_end.png`});
   R.errs=errs.slice(R.errsBefore);
   if(!R.endHow&&!R.stuck&&R.steps>=MAXSTEPS)R.endHow='hit 60-step cap without end marker';
   report[m]=R;
   console.log(m,JSON.stringify(R));
 }
 console.log('TOTAL_ERRORS',errs.length,'elapsed_s',Math.round((Date.now()-t0)/1000));
 await b.close();
})().catch(e=>{console.log('FAIL',e.message.split('\n')[0]);process.exit(1)});
