import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
const browser = await chromium.launch({ executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true, args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox'] });
const page = await browser.newPage({ viewport:{width:1440,height:900}, deviceScaleFactor:1 });
await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0', {waitUntil:'load'});
await page.waitForFunction(()=>window.__ANIM__ && window.__ANIM__.ready===true, {timeout:45000});
await page.waitForTimeout(900);
for (const t of [12.9,14.2,15.6,16.4]){
  await page.evaluate((tt)=>window.__ANIM__.seek(tt), t);
  await page.waitForTimeout(500);
  await page.screenshot({path:`reports/p3_animation/probe3_t${String(t).replace('.','_')}.png`});
}
await browser.close();
