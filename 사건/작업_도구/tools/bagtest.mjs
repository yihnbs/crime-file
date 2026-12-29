import { chromium } from 'playwright';
const [,,url,out]=process.argv;const b=await chromium.launch({channel:'chrome'});const p=await b.newPage({viewport:{width:1280,height:720}});const er=[];p.on('pageerror',e=>er.push(String(e)));
await p.goto(url.startsWith('http')?url:'file://'+encodeURI(url));const w=t=>p.waitForTimeout(t);const k=1280/448;const s=n=>p.screenshot({path:`${out}/b_${n}.png`});const txt=()=>p.$eval('#say',e=>e.textContent.replace('\n',' / '));
const idle=async()=>{await w(60);await p.waitForFunction(()=>idle()&&!raf);await w(40)};const c=async(x,y)=>{await p.mouse.click(x*k,y*k);await idle()};
const drag=async(a,b2)=>{await p.mouse.move(a[0]*k,a[1]*k);await p.mouse.down();for(let i=1;i<=14;i++){await p.mouse.move((a[0]+(b2[0]-a[0])*i/14)*k,(a[1]+(b2[1]-a[1])*i/14)*k);await w(16)}await p.mouse.up();await idle()};
await w(300);await p.mouse.click(480,520);await idle();await w(300);await s(1);
const seen=()=>p.evaluate(()=>['box','candles'].map(id=>{const it=items.find(i=>i.id===id);let n=0,m=0;for(let x=-it.w;x<it.w;x+=4)for(let y=-it.h;y<it.h;y+=4){const X=it.x+x*Math.cos(it.r)-y*Math.sin(it.r),Y=it.y+x*Math.sin(it.r)+y*Math.cos(it.r);m++;if(hit(X,Y)===it)n++}return id+' '+Math.round(n/m*100)+'%'}).join(', '));
console.log('처음 보이는 만큼',await seen());
await drag([252,142],[250,250]);await s(2);console.log('목도리 밀고',await seen());await drag([200,130],[330,190]);await s(3);await drag([170,90],[120,20]);await drag([285,105],[340,150]);await s(4);console.log('더 뒤적이고',await seen());
for(const id of ['tag','candles','box']){const q=await p.evaluate(id=>{const it=items.find(i=>i.id===id);for(let y=-it.h+3;y<it.h;y+=3)for(let x=-it.w+3;x<it.w;x+=3){const X=it.x+x*Math.cos(it.r)-y*Math.sin(it.r),Y=it.y+x*Math.sin(it.r)+y*Math.cos(it.r);if(hit(X,Y)===it)return [X,Y]}return null},id);if(!q){console.log(id,'안 보임');continue}await c(...q);console.log(id,await txt());await s(id);if(id==='box'){await c(224,30);console.log('open',await txt());await s('open')}await c(224,30)}
await p.keyboard.press('Escape');await w(700);console.log('에러',er);await b.close();
