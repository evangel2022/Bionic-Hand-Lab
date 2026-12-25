import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
const browser = await chromium.launch({ executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true, args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox'] });
const page = await browser.newPage({ viewport:{width:1440,height:900}, deviceScaleFactor:1 });
const logs=[]; page.on('console',m=>{ if(m.type()==='error') logs.push(m.text()); }); page.on('pageerror',e=>logs.push('PAGEERROR: '+e.message));
await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0', {waitUntil:'load'});
await page.waitForFunction(()=>window.__ANIM__ && window.__ANIM__.ready===true, {timeout:45000});
await page.waitForTimeout(900);
const times=[10,15,25,31,38,45,52,60,70];
for (const t of times){
  await page.evaluate((tt)=>window.__ANIM__.seek(tt), t);
  await page.waitForTimeout(220);
  await page.screenshot({path:`reports/p3_animation/probe_t${String(t).padStart(2,'0')}.png`});
}
console.log('errors', logs.slice(-6));
await browser.close();
