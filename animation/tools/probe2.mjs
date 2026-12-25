import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
const browser = await chromium.launch({ executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true, args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox'] });
const page = await browser.newPage({ viewport:{width:1440,height:900}, deviceScaleFactor:1 });
await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0', {waitUntil:'load'});
await page.waitForFunction(()=>window.__ANIM__ && window.__ANIM__.ready===true, {timeout:45000});
await page.waitForTimeout(900);
for (const t of [0,13.6,15.4,25,70]){
  await page.evaluate((tt)=>window.__ANIM__.seek(tt), t);
  await page.waitForTimeout(500);
  await page.screenshot({path:`reports/p3_animation/probe2_t${String(t).replace('.','_')}.png`});
  const lab=await page.evaluate(()=>[...document.querySelectorAll('.tag')].map(e=>({id:e.id,op:e.style.opacity,left:e.style.left,top:e.style.top,txt:e.querySelector('.tag-card span')?.textContent})));
  console.log(t, JSON.stringify(lab));
}
await browser.close();
