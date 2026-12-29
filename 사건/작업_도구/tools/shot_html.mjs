import { chromium } from 'playwright';
import fs from 'fs';
const [,,file,out]=process.argv; const mod = typeof chromium!=='undefined'?chromium:puppeteer;
const b=await mod.launch(typeof chromium!=='undefined'?{channel:'chrome'}:{executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:'new'});
const p=await b.newPage(); await p.goto('file://'+encodeURI(file));
const r=await p.evaluate(async()=>{const im=[...document.images];await Promise.all(im.map(i=>i.decode().catch(()=>{})));let copied=[];Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>copied.push(t)},configurable:true});for(const x of document.querySelectorAll('button')){x.click()}await new Promise(r=>setTimeout(r,200));const pre=[...document.querySelectorAll('pre')].map(x=>x.textContent);return {img:im.length,broken:im.filter(i=>!i.naturalWidth).map(i=>i.src),same:copied.length===pre.length&&copied.every((c,i)=>c===pre[i]),n:pre.length}});
console.log(JSON.stringify(r)); await new Promise(r=>setTimeout(r,1700));
await p.screenshot({path:out,fullPage:true}); await b.close();
