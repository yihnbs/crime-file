// 「상장 전야」 도입부의 아침 뉴스. 전화가 끊긴 다음 까만 화면 대신, 브릿지페이 사옥을 비추며 재무이사의 죽음을 알린다.
// 그림은 design/art_v2/news.py 가 만든다. 화면은 가만히 있고, 여기서는 드문드문 내리는 눈만 그린다.
import { sfx } from '../audio.js';

const W = 640; const H = 360; const root = document.getElementById('news'); const g = root.querySelector('canvas').getContext('2d'); const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const load = async (n) => { const im = new Image(); im.src = `assets/title/${n}.png`; await im.decode(); return im; };
const snow = Array.from({ length: 46 }, (_, i) => ({ x: (i * 97) % W, y: (i * 53) % H, v: 9 + (i % 3) * 5 }));
let A = null; let raf = 0;

function frame(now, last, [city, face]) {
  const dt = Math.min(0.05, (now - last) / 1000); g.drawImage(city, 0, 0);
  g.fillStyle = '#f3f6ff'; for (const f of snow) { f.y += f.v * dt; f.x += f.v * 0.2 * dt; if (f.y > H) f.y = -2; if (f.x > W) f.x -= W; g.fillRect(Math.round(f.x), Math.round(f.y), 1, 1); }
  g.fillStyle = '#f1ede2'; g.fillRect(28, 70, face.width + 6, face.height + 6); g.drawImage(face, 31, 73);       // 숨진 사람의 사진
  raf = requestAnimationFrame((n) => frame(n, now, [city, face]));
}
/** 뉴스를 켠다. 아래 띠가 가로로 열리며 「뉴스 속보」가 뜨고, 그 자리에 제목과 흐르는 자막이 밀려 들어온다 (움직임은 css/ui.css) */
export async function openNews() {
  A ??= Promise.all([load('news'), load('news_face')]); const a = await A; cancelAnimationFrame(raf); raf = requestAnimationFrame((t) => frame(t, t, a));
  root.classList.remove('hidden', 'off', 'told'); sfx.static(); sfx.alert(); await wait(1750);
  root.classList.add('told'); await wait(550);
}
export async function closeNews() { if (!raf) return; root.classList.add('off'); await wait(600); cancelAnimationFrame(raf); raf = 0; root.classList.add('hidden'); }
