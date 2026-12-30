// 가방 뒤지기. 방 그림에서 자주색 가방을 누르면 열리고, 손으로 끌면 물건이 뒤적여지고, 누르면 들어서 본다.
// 그림과 움직임은 사건/수상한_마을/시안/가방_뒤지기.html 그대로다. 무엇이 무슨 글을 내는지, 언제 끝나는지는 서버가 안다 (ask.look).
import { sfx } from '../audio.js';
import { settings } from '../settings.js';
import { tr } from '../i18n.js';
import { note } from '../ui/log.js';
import { hung } from './show.js';

let hand = null; let raf = 0;
let g; let opened = false; let held = null; let hover = null; let anim = null; let items = []; let G;
const R=(a,b,w,h,c)=>{g.fillStyle=c;g.fillRect(Math.round(a),Math.round(b),Math.round(w),Math.round(h))};
const poly=(p,c)=>{const ys=p.map(q=>q[1]);for(let y=Math.ceil(Math.min(...ys));y<=Math.max(...ys);y++){const s=[];p.forEach(([ax,ay],i)=>{const [bx,by]=p[(i+1)%p.length];if(ay>y!==by>y)s.push(ax+(y-ay)*(bx-ax)/(by-ay))});s.sort((a,b)=>a-b);for(let i=0;i+1<s.length;i+=2)R(s[i],y,s[i+1]-s[i],1,c)}};
const round=(a,b,w,h,r,c)=>{for(let y=0;y<h;y++){const d=y<r?r-y:y>=h-r?y-(h-r)+1:0;const i=d?Math.round(r-Math.sqrt(Math.max(0,r*r-d*d))):0;R(a+i,b+y,w-i*2,1,c)}};
const O='#1c1118';
// ---- 물건 그림: (0,0)이 가운데
const rnd=n=>{const v=Math.sin(n*127.1)*43758.5453;return v-Math.floor(v)};
/** 구겨진 천 한 덩어리. 테두리가 울퉁불퉁하고 접힌 골을 따라 어둡고 밝은 줄이 있다 */
const cloth=(w,h,n,[lo,md,hi],pat)=>{const e=(y,q)=>Math.round(w*(1-Math.abs(y/h)**3.2)**(1/2.6)+Math.sin(y/7+n+q)*3+Math.sin(y/3.1+n*2+q*3)*1.3);
 for(let y=-h;y<=h;y++){const l=e(y,0),r=e(y,2);R(-l-1,y,l+r+2,1,O)}for(let y=-h+2;y<=h-2;y++){const l=e(y,0)-1,r=e(y,2)-1;R(-l,y,l+r,1,md);pat?.(y,l,r);R(r-5,y,5,1,lo)}
 for(let i=0;i<9;i++){let x=-w*.75+rnd(n+i)*w*1.4,y=-h*.8+rnd(n+i*3.3)*h*.9;const dx=rnd(n+i*7)*1.6-.8,L=h*(.5+rnd(n+i*5)*.7);for(let t=0;t<L;t++){const yy=y+t,xx=x+dx*t+Math.sin(t/6+i)*2;if(yy>h-4||xx<-e(yy,0)+3||xx>e(yy,2)-5)continue;const k=Math.sin(Math.PI*t/L);R(xx,yy,1+k*3,1,lo);R(xx-2-k,yy,1+k,1,hi)}}};
const ART={
 sweater(){cloth(62,42,3,['#4a5862','#6a7a84','#8a99a1'],(y,l,r)=>{for(let x=-l+((y&1)*2);x<r;x+=4)R(x,y,1,1,'#61717b')});poly([[-24,-40],[24,-40],[2,-6]],O);poly([[-20,-40],[20,-40],[1,-11]],'#8a99a1');poly([[-14,-40],[14,-40],[1,-19]],'#29323a')},
 shirt(){cloth(58,38,11,['#a2927a','#cbbd9f','#e6dcc0'],(y,l,r)=>{if((y+90)%9<1)R(-l,y,l+r,1,'#b99f8c')});R(-2,-30,2,60,'#a2927a');for(const y of [-22,-6,10,24]){R(1,y,3,3,O);R(1,y,2,2,'#f3ead2')}},
 skirt(){cloth(60,40,21,['#2a2c40','#3e4159','#575b77'],(y,l,r)=>{for(let x=-l+6;x<r-4;x+=11)if((y+60)%11===5){R(x,y,2,2,'#8d8fa6')}})},
 socks(){for(const [a,b] of [[-9,-3],[7,4]]){round(a-11,b-16,20,30,6,O);round(a-9,b-14,16,26,5,'#b9b4aa');R(a-9,b-12,16,4,'#8c8a88');R(a-6,b+2,10,1,'#8c8a88');R(a-7,b-6,2,12,'#d8d4c8')}},
 candles(k){const n=(ox,s)=>{const P=s==='2'?[[-9,-20,18,6],[5,-20,6,18],[-9,-6,20,6],[-9,-6,6,18],[-9,8,20,6]]:[[-9,-20,20,6],[-9,-20,6,18],[-9,-6,18,6],[5,-6,6,18],[-9,8,20,6]];for(const [a,b,w,h] of P)R(ox+a-2,b-2,w+4,h+4,O);for(const [a,b,w,h] of P)R(ox+a,b,w,h,s==='2'?'#e58b8f':'#e9c76a');for(const [a,b,w,h] of P)R(ox+a,b,w,1,'#fff0d2');R(ox,-27,2,6,'#2b2024');R(ox-6,-21,13,3,'#f4e2cc');R(ox+6,-19,3,7,'#f4e2cc');R(ox-1,14,3,16,O);R(ox,14,1,15,'#d9cdb8')};n(-17,'2');n(17,'5')},
 box(k,open){round(-50,-32,100,64,6,O);round(-48,-30,96,60,5,'#8a5a3c');R(-48,-30,96,2,'#c99a68');
  if(!open){round(-43,-25,86,46,4,'#a87048');for(const [a,b] of [[-22,-6],[0,2],[22,-7]]){R(a-5,b-2,11,5,'#d8a24e');R(a-2,b-5,5,11,'#d8a24e');R(a-1,b-1,3,3,'#8c3a3c')}R(-41,-23,30,1,'#e8c08c');R(-7,22,14,7,'#d8b45c');R(-2,24,4,3,O);return}
  R(-44,-26,88,52,'#3a2320');R(-44,2,88,2,'#8a5a3c');[['#c44b45',11],['#e0b04c',10],['#4d7f8c',11],['#e8e0cc',9],['#7a3f78',1]].forEach(([c,t],i)=>{const a=-35+i*17.5;R(a-7,-23,15,3,'#c9a478');R(a-7,-2,15,3,'#c9a478');R(a-2,-20,5,18,'#e5cda0');R(a-2-t/2,-19,5+t,16,c);if(t>2){for(let y=-17;y<-3;y+=3)R(a-2-t/2,y,5+t,1,'#0003')}else R(a+3,-8,7,1,c)});
  R(-36,12,30,2,'#c8ccd0');R(-6,9,5,8,'#c44b45');R(-3,10,2,6,'#3a2320');round(6,7,16,14,6,'#b8485a');R(11,3,1,7,'#dfe3e6');R(16,4,1,6,'#dfe3e6');R(28,14,12,1,'#dfe3e6');R(28,18,10,1,'#dfe3e6')},
 tag(k){poly([[-34,-16],[24,-16],[36,0],[24,17],[-34,17]],O);poly([[-32,-14],[23,-14],[33,0],[23,15],[-32,15]],'#e9e0c8');round(22,-3,6,6,3,O);R(28,-1,22,1,'#b9a98a');g.fillStyle='#2c2530';g.font='16px G';g.textAlign='center';g.textBaseline='middle';g.fillText('윤선희',-6,1)}
};

// m: 손에 끌려오는 정도 (천은 가볍고 반짇고리는 무겁다), soft: 벽에 밀리면 구겨진다
const NEW = () => [
  { id: 'box', x: 188, y: 146, w: 49, h: 31, r: -0.08, m: 0.45 }, { id: 'candles', x: 277, y: 98, w: 28, h: 27, r: 0.5, m: 0.7 }, { id: 'socks', x: 282, y: 164, w: 19, h: 18, r: 0.3, m: 0.9 },
  { id: 'skirt', x: 272, y: 112, w: 58, h: 39, r: 0.12, m: 1, soft: 1 }, { id: 'shirt', x: 178, y: 98, w: 56, h: 37, r: -0.2, m: 1, soft: 1 }, { id: 'sweater', x: 200, y: 148, w: 60, h: 41, r: 0.07, m: 1, soft: 1 },
  { id: 'tag', x: 330, y: 52, w: 36, h: 17, r: 0.12, m: 0 }];
const IN = [122, 58, 326, 196];            // 가방 안쪽
function bag(){                                   // 위에서 내려다본, 벌어진 가방
 R(0,0,448,252,'#17100e');for(let y=0;y<252;y+=36){R(0,y,448,1,'#0d0908');for(let i=0;i<9;i++)R((i*97+y*5)%448,y+7+(i*11)%24,26,1,'#21171299')}
 poly([[0,0],[150,0],[330,252],[90,252]],'#2a1e17');
 round(98,30,252,192,30,O);round(101,33,246,186,28,'#7a4664');round(104,36,240,180,26,'#93587a');round(118,52,212,150,20,'#5a3049');round(121,56,206,143,18,'#241420');round(126,62,196,132,15,'#2f1b2a');
 for(let i=130;i<322;i+=6){R(i,53,3,3,'#c9b27c');R(i,198,3,3,'#c9b27c')}for(let i=74;i<184;i+=6){R(118,i,3,3,'#c9b27c');R(327,i,3,3,'#c9b27c')}
 for(const y of [22,222]){round(164,y-10,120,20,9,O);round(166,y-8,116,16,8,'#6b3b57');round(174,y-2,100,9,4,'#17100e')}
 for(const [a,b,l] of [[112,44,30],[300,208,26],[106,150,8],[334,96,8],[210,42,40],[140,208,34]]){R(a,b,l,1,'#b9a08f');R(a+3,b+2,l-5,1,'#a98a90')}}
const SPR={},spr=(id,o)=>SPR[id+o]??=(()=>{const mk=()=>{const c=document.createElement('canvas');c.width=160;c.height=120;return c};const c=mk();g=c.getContext('2d');g.translate(80,60);ART[id](0,o);const d=mk(),q=d.getContext('2d');q.drawImage(c,0,0);q.globalCompositeOperation='source-in';q.fillStyle='#0a0408';q.fillRect(0,0,160,120);g=G;return [c,d]})();
const draw1=(it,s=1,px=it.x,py=it.y,rot=it.r,q=1)=>{const [c,d]=spr(it.id,it.id==='box'&&opened&&held===it);const put=(im,ox,oy)=>{g.save();g.translate(Math.round(px)+ox,Math.round(py)+oy);g.scale(1+(it.sx-1)*q,1+(it.sy-1)*q);g.rotate(rot);g.scale(s,s);g.drawImage(im,-80,-60);g.restore()};g.globalAlpha=.5;put(d,2,4);g.globalAlpha=1;put(c,0,0)};
const inside=()=>{g.beginPath();g.roundRect(IN[0],IN[1],IN[2]-IN[0],IN[3]-IN[1],17);g.clip()};
function draw(){g.imageSmoothingEnabled=false;bag();g.save();inside();for(const it of items)if(it!==held&&it.m){g.filter=it===hover?'brightness(1.12)':'none';draw1(it);g.filter='none'}
 for(let i=0;i<9;i++){g.fillStyle=`rgba(12,4,10,${.5-i*.055})`;g.fillRect(IN[0],IN[1]+i,204,1);g.fillRect(IN[0]+i,IN[1],1,140)}g.restore();
 const tag=items.find(i=>!i.m);if(held!==tag){g.filter=hover===tag?'brightness(1.12)':'none';draw1(tag);g.filter='none'}
 if(held){const k=anim?anim.k:1;g.fillStyle=`rgba(6,4,8,${.74*k})`;g.fillRect(0,0,448,252);draw1(held,1+k*.8,held.x+(224-held.x)*k,held.y+(104-held.y)*k,held.r*(1-k),1-k)}}
// ---- 뒤적이기: 손에 닿은 맨 위 것이 끌려오고, 밑에 깔린 것도 조금씩 딸려 온다. 가방 벽에 밀린 천은 구겨진다
const over=(it,X,Y)=>{const a=(X-it.x)/it.sx,d=(Y-it.y)/it.sy,c=Math.cos(it.r),s=Math.sin(it.r);const u=a*c+d*s,v=-a*s+d*c;return Math.abs(u)<it.w&&Math.abs(v)<it.h};
const shove=(X,Y,dx,dy)=>{let f=1;for(const it of [...items].reverse()){if(!it.m)continue;const on=it===hand.top;if(!on&&!over(it,X,Y))continue;const k=(on?1:f)*it.m;it.vx+=dx*k*.42;it.vy+=dy*k*.42;const ax=X-it.x,ay=Y-it.y;it.vr+=(ax*dy-ay*dx)*k*.00009;f=Math.min(f,.3)*(on?1:.45)}rustle(Math.hypot(dx,dy))};
function step(){let live=!!hand;for(const it of items){if(!it.m)continue;it.x+=it.vx;it.y+=it.vy;it.r+=it.vr;it.vx*=.74;it.vy*=.74;it.vr*=.8;it.r=Math.max(-.9,Math.min(.9,it.r));
  const c=Math.abs(Math.cos(it.r)),s=Math.abs(Math.sin(it.r)),W=it.w*c+it.h*s,H=it.w*s+it.h*c;const fit=(p,E,a,b)=>{const min=it.soft?.46:.8;const room=Math.min(p-a,b-p);const need=Math.max(min,Math.min(1,room/E+.12));return [Math.max(a+E*(min-.12),Math.min(b-E*(min-.12),p)),need]};
  let q;[it.x,q]=fit(it.x,W,IN[0],IN[2]);const tx=it.soft?q:1;[it.y,q]=fit(it.y,H,IN[1],IN[3]);const ty=it.soft?q:1;const gx=tx*(1+(1-ty)*.12)-it.sx,gy=ty*(1+(1-tx)*.12)-it.sy;it.sx+=gx*.3;it.sy+=gy*.3;
  if(Math.abs(it.vx)+Math.abs(it.vy)+Math.abs(it.vr)*40>.04||Math.abs(gx)+Math.abs(gy)>.01)live=true}
 draw();raf=live?requestAnimationFrame(step):0}
const wake=()=>{raf||=requestAnimationFrame(step)};
let au=null;const rustle=v=>{try{if(!au){const A=new AudioContext(),n=A.createBuffer(1,A.sampleRate,A.sampleRate),d=n.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;const src=A.createBufferSource(),f=A.createBiquadFilter(),q=A.createGain();src.buffer=n;src.loop=true;f.type='bandpass';f.frequency.value=2400;f.Q.value=.6;q.gain.value=0;src.connect(f).connect(q).connect(A.destination);src.start();au={A,q}}const t=au.A.currentTime;au.q.gain.cancelScheduledValues(t);au.q.gain.setTargetAtTime(Math.min(.09,v*.012)*settings.get('volume'),t,.02);au.q.gain.setTargetAtTime(0,t+.07,.06)}catch{}};

const go = (ms, fn) => new Promise((r) => { const t0 = performance.now(); const f = (t) => { const u = Math.min(1, Math.max(0, (t - t0) / ms)); fn(1 - (1 - u) ** 3); draw(); if (u < 1) requestAnimationFrame(f); else r(); }; requestAnimationFrame(f); });
const BAG = [400, 452, 600, 628];          // 방 그림(1344×756) 속 자주색 가방
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });

/** ask = {look: [{id, text}], also: [보이기만 하는 물건], inside: 방 그림 없이 바로 가방 속}. send(id) → {ok: 다 봤다, lines}. 다 보면 끝난다 */
export async function openBag(ask, send) {
  const root = document.createElement('div'); root.id = 'bag'; root.innerHTML = `<img src="assets/village/${hung || 'v_bags'}.png" alt=""><canvas width="448" height="252"></canvas><p></p>`; document.getElementById('stage').append(root);
  const pic = root.querySelector('img'); const cv = root.querySelector('canvas'); const say = root.querySelector('p'); G = g = cv.getContext('2d');
  const can = new Set(ask.look.map((o) => o.id)); held = hover = anim = hand = null; opened = false; items = NEW().filter((i) => can.has(i.id) || ask.also?.includes(i.id)).map((i) => ({ ...i, vx: 0, vy: 0, vr: 0, sx: 1, sy: 1 }));
  const tell = (text) => { say.textContent = text; say.classList.toggle('on', !!text); };
  let mode = 'room'; let busy = false; let over_ = false; let end; const done = new Promise((r) => { end = r; });
  const at = (e, w, h) => { const b = root.getBoundingClientRect(); return [((e.clientX - b.left) / b.width) * w, ((e.clientY - b.top) / b.height) * h]; };
  const open = async () => {
    if (mode !== 'room') return; mode = 'opening'; tell(''); sfx.lift();
    if (!ask.inside) { pic.style.transformOrigin = '36% 71%'; pic.style.transform = 'scale(4.2)'; await wait(480); }
    try { await document.fonts.load('16px G', '윤선희'); } catch { /* 글씨체가 없으면 있는 것으로 */ } draw(); cv.classList.add('on'); mode = 'bag'; tell(tr('village.rummage'));
  };
  const hit = (X, Y) => [...items].reverse().find((it) => over(it, X, Y) && (!it.m || (X > IN[0] && X < IN[2] && Y > IN[1] && Y < IN[3]))) || null;
  const look = async (it) => {
    if (!can.has(it.id)) { it.vx += 3; it.vr += 0.04; rustle(6); wake(); return; }
    busy = true; hover = null; tell(''); const t = ask.look.find((o) => o.id === it.id).text;
    try {
      const [r] = await Promise.all([send(it.id), (async () => { held = it; anim = { k: 0 }; sfx.lift(); await go(240, (v) => { anim.k = v; }); anim = null; })()]);
      const text = r.lines.map((l) => l.text).join('\n'); over_ = r.ok; if (text) { tell(text); note(t, text); } else { await wait(500); if (r.ok) end(); }
    } catch (e) { held = null; anim = null; tell(e.message); draw(); } finally { busy = false; }
  };
  const drop = async () => { busy = true; tell(''); if (over_) { end(); return; } anim = { k: 1 }; await go(220, (v) => { anim.k = 1 - v; }); anim = null; held = null; busy = false; draw(); };
  root.onpointermove = (e) => {
    if (mode === 'room') { const [x, y] = at(e, 1344, 756); root.style.cursor = x > BAG[0] && x < BAG[2] && y > BAG[1] && y < BAG[3] ? 'pointer' : 'default'; return; }
    if (mode !== 'bag' || held || busy) return; const [X, Y] = at(e, 448, 252);
    if (hand) { const dx = X - hand.X; const dy = Y - hand.Y; hand.far += Math.hypot(dx, dy); if (hand.far > 3 && hand.top?.m) shove(X, Y, dx, dy); hand.X = X; hand.Y = Y; wake(); return; }
    const h = hit(X, Y); root.style.cursor = h ? 'grab' : 'default'; if (h !== hover) { hover = h; if (!raf) draw(); }
  };
  root.onpointerdown = (e) => {
    if (busy) return; if (mode === 'room') { const [x, y] = at(e, 1344, 756); if (x > BAG[0] && x < BAG[2] && y > BAG[1] && y < BAG[3]) open(); return; }
    if (mode !== 'bag') return; if (held) { drop(); return; }
    const [X, Y] = at(e, 448, 252); hand = { X, Y, far: 0, top: hit(X, Y) }; root.setPointerCapture(e.pointerId); root.style.cursor = 'grabbing'; wake();
  };
  root.onpointerup = root.onpointercancel = (e) => { const h = hand; hand = null; root.style.cursor = 'default'; if (h && h.far <= 3 && h.top && !busy && !held && e.type === 'pointerup') { cancelAnimationFrame(raf); raf = 0; look(h.top); } };
  // 자판: 화살표로 물건을 고르고 Space 로 들고 놓는다
  const key = (e) => {
    if (!document.querySelector('.modal:not(.hidden)')) {
      const dir = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (dir && mode === 'bag' && !held && !busy) { const list = items.filter((i) => can.has(i.id)); hover = list[(list.indexOf(hover) + dir + list.length) % list.length]; items = [...items.filter((i) => i !== hover), hover]; sfx.tick(); draw(); }
      else if ((e.code === 'Space' || e.key === 'Enter') && !e.repeat) { if (mode === 'room') open(); else if (mode === 'bag' && !busy) { if (held) drop(); else if (hover) look(hover); } } else if (!dir && e.code !== 'Space') return;
      e.preventDefault(); e.stopImmediatePropagation();
    }
  };
  addEventListener('keydown', key, true);
  if (ask.inside) await open(); else tell(tr('village.bag'));
  try { await done; } finally { removeEventListener('keydown', key, true); cancelAnimationFrame(raf); raf = 0; root.remove(); }
}
