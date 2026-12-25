import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--force-device-scale-factor=1']});
for(const [promo,tag,times] of [[true,'promo',[45,70]],[false,'ui',[70]]]){
 const page=await browser.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1});
 await page.goto(`http://127.0.0.1:8765/animation/?paused=1&t=0${promo?'&promo=1':''}`,{waitUntil:'load'});
 await page.waitForFunction(()=>window.__ANIM__&&window.__ANIM__.ready===true,{timeout:60000}); await page.waitForTimeout(900);
 for(const t of times){await page.evaluate(tt=>window.__ANIM__.seek(tt),t); await page.waitForTimeout(450); await page.screenshot({path:`reports/v1_1_0/_probe2_${tag}_${t}.png`});}
 await page.close();
}
await browser.close();
