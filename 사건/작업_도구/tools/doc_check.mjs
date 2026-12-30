import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome'}); const p = await b.newPage({viewport:{width:1200,height:900}});
const errs=[]; p.on('pageerror',e=>errs.push(e.message));
await p.goto('file:///private/tmp/claude-501/s/604077061137/scratchpad/크라임씬_설계안.html');
console.log('표', await p.locator('table').count(), '제목', await p.locator('h1').count(), '가로 넘침', await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth));
const links = await p.locator('a').evaluateAll(a=>a.map(x=>x.href));
for (const u of links){ const r = await p.request.get(u).catch(()=>null); console.log(decodeURI(u).split('/').slice(-1)[0], r? r.status():'실패'); }
await p.screenshot({path:'/private/tmp/claude-501/s/604077061137/scratchpad/doc_shot.png'});
console.log('오류', errs.length); await b.close();
