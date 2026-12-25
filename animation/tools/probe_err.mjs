import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
const browser = await chromium.launch({ executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true, args:['--force-device-scale-factor=1'] });
const page=await browser.newPage({ viewport:{width:1440,height:900}, deviceScaleFactor:1 });
const logs=[]; page.on('console',m=>logs.push(m.type()+': '+m.text())); page.on('pageerror',e=>logs.push('PAGEERROR: '+e.message+'\n'+e.stack));
await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0',{waitUntil:'load'});
await page.waitForTimeout(9000);
console.log(logs.slice(0,15).join('\n---\n'));
console.log('state', await page.evaluate(()=>({ready:window.__ANIM__?.ready, fatal:document.getElementById('fatal')?.hidden, msg:document.getElementById('fatalMsg')?.textContent, boot:document.getElementById('bootLabel')?.textContent})));
await browser.close();
