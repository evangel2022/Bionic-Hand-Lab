import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
for (const [name,args] of [['default',[]],['d3d11',['--use-gl=angle','--use-angle=d3d11','--enable-gpu']],['swift',['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']]]) {
  try {
    const browser = await chromium.launch({ executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true, args });
    const page = await browser.newPage({ viewport:{width:1280,height:720}, deviceScaleFactor:1 });
    await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0', {waitUntil:'load'});
    await page.waitForFunction(()=>window.__ANIM__ && window.__ANIM__.ready===true, {timeout:45000});
    await page.waitForTimeout(700);
    const renderer=await page.evaluate(()=>{const c=document.createElement('canvas');const g=c.getContext('webgl2');const e=g.getExtension('WEBGL_debug_renderer_info');return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):'unknown'});
    const client=await page.context().newCDPSession(page);
    const t0=Date.now();
    for(let i=0;i<5;i++){await page.evaluate((tt)=>window.__ANIM__.seek(tt),10+i*8); await page.evaluate(()=>new Promise(r=>requestAnimationFrame(r))); const sh=await client.send('Page.captureScreenshot',{format:'jpeg',quality:90,fromSurface:true}); fs.writeFileSync(`reports/p3_animation/_bench/${name}_${i}.jpg`,Buffer.from(sh.data,'base64'));}
    console.log(name,'renderer:',renderer,'avg ms',Math.round((Date.now()-t0)/5));
    await browser.close();
  } catch(e){ console.log(name,'failed',e.message.slice(0,160)); }
}
