import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
const browser = await chromium.launch({ executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true, args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox','--force-device-scale-factor=1'] });
const page = await browser.newPage({ viewport:{width:1440,height:900}, deviceScaleFactor:1 });
await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0', {waitUntil:'load'});
await page.waitForFunction(()=>window.__ANIM__ && window.__ANIM__.ready===true, {timeout:60000});
await page.waitForTimeout(800);
const client = await page.context().newCDPSession(page);
fs.mkdirSync('reports/p3_animation/_bench',{recursive:true});
const t0=Date.now();
for(let i=0;i<8;i++){
  const t=10+i*4;
  await page.evaluate((tt)=>window.__ANIM__.seek(tt),t);
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const shot=await client.send('Page.captureScreenshot',{format:'jpeg',quality:92,fromSurface:true});
  fs.writeFileSync(`reports/p3_animation/_bench/b_${i}.jpg`,Buffer.from(shot.data,'base64'));
}
console.log('8 frames ms',Date.now()-t0, 'avg', (Date.now()-t0)/8);
await browser.close();
