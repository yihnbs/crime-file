import { chromium } from 'playwright';
const [,,file,out]=process.argv;const b=await chromium.launch({channel:'chrome'});const p=await b.newPage({viewport:{width:1280,height:720}});const er=[];p.on('pageerror',e=>er.push(String(e)));
await p.goto(file);const w=t=>p.waitForTimeout(t);const k=1280/448;const c=async(x,y)=>{await p.mouse.click(x*k,y*k);await w(60);await p.waitForFunction(()=>idle());await w(60)};const s=n=>p.screenshot({path:`${out}/b_${n}.png`});const txt=()=>p.$eval('#say',e=>e.textContent.replace('\n',' / '));
await w(300);await p.mouse.click(480,520);await w(100);await p.waitForFunction(()=>idle());await w(400);await s(1);
const see=async(n,x,y,m=1)=>{await c(x,y);console.log(n,await txt());if(n==='box'||n==='candles'||n==='sweater')await s(n);if(m)for(let i=0;i<m;i++){await c(224,30);if(i===0&&m===2){console.log('open',await txt());await s('open')}}};
await see('tag',330,52);await see('sweater',206,140);await see('towel',285,138);await s(2);await see('candles',276,142);await see('box',196,150,2);await s(3);
await p.keyboard.press('Escape');await w(700);await s(4);console.log('에러',er);await b.close();
