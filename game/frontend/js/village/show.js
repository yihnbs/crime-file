// 「수상한 마을」의 화면 두 가지: 까만 화면에 거는 그림 한 장, 종이로 보여 주는 글.
import { isUpright } from '../touch.js';
import { paper } from '../ui/board_art.js';

const black = document.getElementById('black'); const stage = document.getElementById('stage');

/** 까만 화면에 그림을 건다. 빈 글자면 도로 까맣게 */
export let hung = '';            // 지금 걸린 그림
const file = (name) => new URL(`assets/village/${name}.png`, document.baseURI);
export function scenery(name) { hung = name; black.style.backgroundImage = name ? `url(${file(name)})` : ''; }
/** 그 그림이 다 불러와질 때까지. 못 불러와도 이야기는 이어진다 */
export async function hanging(name) { if (!name) return; const im = new Image(); im.src = file(name); await im.decode().catch(() => {}); }

/** 종이 한 장. 글은 글자로만 넣는다. 치우는 함수를 돌려준다. 넘기는 것은 대화창이 맡는다 (dialog.js 의 tale) */
export function leaf(text) {
  const rows = text.split('\n'); const wide = rows.length > 3 || text.length > 60 ? 380 : 260;
  const box = document.createElement('div'); box.className = 'leaf'; const p = document.createElement('p'); p.textContent = text; box.append(p); box.style.setProperty('--w', wide); stage.append(box);
  const tall = Math.ceil(p.offsetHeight / (isUpright() ? box.offsetWidth / wide : stage.clientWidth / 640)) + 44; box.style.setProperty('--h', tall); box.prepend(paper('file', wide, tall, text));
  return () => box.remove();
}
