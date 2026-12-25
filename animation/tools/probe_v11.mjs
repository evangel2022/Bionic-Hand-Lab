import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
const browser = await chromium.launch({ executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true, args:['--force-device-scale-factor=1'] });
for (const [promo,tag,times] of [[false,'ui',[0,25,70]],[true,'promo',[0,25,45,60,70]]]) {
  const page=await browser.newPage({ viewport:{width:1920,height:1080}, deviceScaleFactor:1 });
  const errs=[]; page.on('console',m=>{if(m.type()==='error')errs.push(m.text())}); page.on('pageerror',e=>errs.push(e.message));
  await page.goto(`http://127.0.0.1:8765/animation/?paused=1&t=0${promo?'&promo=1':''}`,{waitUntil:'load'});
  await page.waitForFunction(()=>window.__ANIM__&&window.__ANIM__.ready===true,{timeout:60000});
  await page.waitForTimeout(1100);
  console.log(tag,'diag',JSON.stringify(await page.evaluate(()=>window.__ANIM__.getDiagnostics())));
  for(const t of times){ await page.evaluate((tt)=>window.__ANIM__.seek(tt),t); await page.waitForTimeout(450); await page.screenshot({path:`reports/v1_1_0/_probe_${tag}_${t}.png`}); }
  console.log(tag,'errors',errs.slice(0,4));
  await page.close();
}
await browser.close();
