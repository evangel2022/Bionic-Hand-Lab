import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
const browser = await chromium.launch({ executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true, args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox'] });
const page = await browser.newPage({ viewport:{width:1440,height:900}, deviceScaleFactor:1 });
const logs=[]; page.on('console',m=>logs.push(m.type()+': '+m.text())); page.on('pageerror',e=>logs.push('PAGEERROR: '+e.message));
await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0', {waitUntil:'load'});
try { await page.waitForFunction(()=>window.__ANIM__ && window.__ANIM__.ready===true, {timeout:45000}); } catch(e){ console.log('READY WAIT FAILED', e.message); }
await page.waitForTimeout(1200);
console.log('URL',page.url()); console.log('logs', logs.slice(-20));
const snap = await page.evaluate(()=>({a:!!window.__ANIM__, ready:window.__ANIM__?.ready, diag:window.__ANIM__?.getDiagnostics?.(), snap:window.__ANIM__?.getSnapshot?.()}));
console.log(JSON.stringify(snap).slice(0,1500));
await page.screenshot({path:'reports/p3_animation/probe_1440_t0.png'});
await browser.close();

