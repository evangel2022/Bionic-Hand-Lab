const { chromium } = require('../web/node_modules/playwright-core');
(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-dev-shm-usage','--hide-scrollbars','--ignore-gpu-blocklist','--enable-gpu-rasterization']});
 const p=await b.newPage({viewport:{width:1440,height:900}}); const errs=[]; p.on('pageerror',e=>errs.push(e.message)); p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
 await p.goto('http://127.0.0.1:8765/?mode=meshing&t=8.6&camera=mesh&paused=1',{waitUntil:'domcontentloaded',timeout:60000});
 await p.waitForFunction(()=>document.body.dataset.ready==='1' && document.querySelector('#boot')?.hidden===true,null,{timeout:60000}); await p.waitForTimeout(600);
 const st=await p.evaluate(()=>window.__BHL__.state());
 await p.click('[data-testid="evidence-open"]'); await p.waitForTimeout(500);
 const txt=await p.locator('[data-testid="evidence-modal"]').innerText();
 const modalChecks={fail:/FAIL\s+NOT ACHIEVED/i.test(txt), video:/P0\/P1 Demo Video/i.test(txt), visual:/Visual Quality Report/i.test(txt), notAchieved:/NOT ACHIEVED|Not achieved \/ not claimed/i.test(txt)};
 console.log(JSON.stringify({ready:st.ready,source:st.source,mode:st.mode,t:st.t,camera:st.camera,verdict:st.verdict,modal:await p.evaluate(()=>window.__BHL__.state().modal),modalChecks,errors:errs.slice(0,4),decor:st.stage?.decor,gears:st.stage?.gears},null,1));
 await b.close();
})().catch(e=>{console.error(e);process.exit(1)});

