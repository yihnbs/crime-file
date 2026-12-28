// 떠올리기: 눈을 감고 낱말 하나를 친다. 가운데 친 말이 뜨고, 뜻이 가까운 기억일수록 가까이에서 밝게 빛난다 (서버의 벡터 검색 점수 그대로).
import { witness } from './api.js';
import { film } from './film.js';
import { sfx } from '../audio.js';
import { toast } from '../ui/fx.js';
import { panel } from '../ui/panel.js';
import { menu } from '../ui/kit.js';
import { voice } from '../voice.js';

const W = 640; const H = 360; const CX = 320; const CY = 150;
const root = document.getElementById('recall'); const g = root.querySelector('canvas').getContext('2d'); const form = root.querySelector('form'); const input = root.querySelector('input'); const say = root.querySelector('.say'); const lead = root.querySelector('.lead');
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const ANG = [-0.35, 2.75, 0.62, 3.75]; const FAR = 230; let raf = 0; let word = ''; let lights = []; let born = 0; let asking = false; let done = null; let turn = 0; let since = 0;

const motes = Array.from({ length: 60 }, () => ({ a: Math.random() * 6.28, r: 40 + Math.random() * 330, v: 0.02 + Math.random() * 0.05, s: Math.random() }));
function glow(x, y, r, k, col) { g.fillStyle = col; for (let j = -r; j <= r; j += 2) for (let i = -r; i <= r; i += 2) { const d = 1 - Math.hypot(i, j) / r; const px = (Math.round(x + i) >> 1) << 1; const py = (Math.round(y + j) >> 1) << 1; if (d * k > (B4[((py >> 1) & 3) * 4 + ((px >> 1) & 3)] + 0.5) / 16) g.fillRect(px, py, 2, 2); } }

function frame(t) {
  g.fillStyle = '#04070f'; g.fillRect(0, 0, W, H);
  for (const m of motes) { m.a += m.v * 0.02; const pull = asking ? 0.985 : 1; m.r = m.r * pull < 30 ? 360 : m.r * pull; g.fillStyle = m.s > 0.7 ? '#5f93a5' : '#24465a'; g.fillRect(Math.round(CX + Math.cos(m.a) * m.r), Math.round(CY + Math.sin(m.a) * m.r * 0.6), 1, 1); }
  const k = Math.min(1, (t - born) / 700);
  if (word) glow(CX, CY, 46, 0.3 + 0.05 * Math.sin(t / 400), '#1b4655');
  g.textBaseline = 'middle'; g.textAlign = 'center';
  if (lights.length) lights.forEach((l, i) => {
    const near = (1 - l.score) ** 0.75; const r = (64 + near * FAR) * (1.6 - 0.6 * (1 - (1 - k) ** 3)); const x = CX + Math.cos(ANG[i]) * r; const y = CY + Math.sin(ANG[i]) * r * 0.55; const s = l.score;
    for (let d = 14; d < r - 10; d += 6) { g.fillStyle = s > 0.52 ? '#4b8a8b' : '#1b3444'; g.fillRect(Math.round(CX + Math.cos(ANG[i]) * (d + 30)), Math.round(CY + Math.sin(ANG[i]) * (d + 30) * 0.55), 1, 1); }
    glow(x, y, 10 + Math.round(s * 22), 0.25 + s * 0.55, s > 0.52 ? '#ffdf94' : '#3f7285'); g.fillStyle = s > 0.52 ? '#fffdf6' : '#8fb7c4'; g.fillRect(Math.round(x) - 1, Math.round(y) - 1, 3, 3);
    g.font = '11.25px Galmuri14'; g.fillStyle = s > 0.52 ? '#ffdf94' : '#7f9fae'; g.fillText(l.name, Math.round(x), Math.round(y) + 19);
  });
  if (word) { g.font = '15px Galmuri14'; g.fillStyle = '#fffdf6'; g.fillText(word, CX, CY); }
  g.textAlign = 'left'; raf = requestAnimationFrame(frame);
}

const suggest = () => { say.textContent = ''; root.classList.remove('told'); };
async function tell(lines, me) {
  root.classList.add('told'); say.textContent = '';
  for (const [i, l] of lines.entries()) { const v = voice(null); if (i) { say.append('\n'); await wait(320); } for (let k = 0; k < l.length; k++) { if (me !== turn) return; say.append(l[k]); v.speak(l, k); await wait(v.wait(l, k)); } }
}

form.addEventListener('submit', async (e) => {
  e.preventDefault(); const t = input.value.trim(); if (!t || asking) return;
  const me = ++turn; input.value = ''; word = t; lights = []; asking = true; suggest(); sfx.enter();
  let r; try { [r] = await Promise.all([witness.recall(t), wait(650)]); } catch (err) { asking = false; sfx.deny(); toast(err.message, 'warn'); return; }
  asking = false; born = performance.now(); lights = r.trace; panel.trace(t, r.trace); sfx[r.kind === 'none' ? 'lift' : 'blip']();
  if (r.kind !== 'memory') { tell(r.lines, me); return; }
  await wait(1100); close(); await film(r.id, r.lines, { name: r.name }); toast(`기억이 돌아왔다: ${r.name}`, 'clue'); finish(r.event);
});
function close() { root.classList.add('hidden'); cancelAnimationFrame(raf); input.blur(); turn++; }
function finish(v) { const d = done; done = null; d?.(v ?? null); }
const leave = () => { if (asking || !done) return; close(); sfx.close(); finish(null); };
root.querySelector('.bye').addEventListener('click', leave);
menu({ on: () => !root.classList.contains('hidden') && !asking, input, items: () => [form.querySelector('.field'), ...root.querySelectorAll('.btn')], first: () => input, esc(full) { if (full) input.value = ''; else leave(); return true; } });

export const recallOpen = () => !root.classList.contains('hidden');
/** 떠올리기를 연다. 기억이 돌아와 장이 넘어가면 그 이벤트를, 그냥 닫으면 null 을 돌려준다. hint = 지금 마음에 걸리는 것 */
export function recall(hint) {
  if (done) return Promise.resolve(null);
  root.classList.remove('hidden'); word = ''; lights = []; suggest(); lead.textContent = hint; sfx.open(); since = performance.now(); cancelAnimationFrame(raf); raf = requestAnimationFrame(frame);
  input.value = ''; setTimeout(() => { if (performance.now() - since < 400) input.value = ''; input.focus({ preventScroll: true }); }, 40);   // 연 글쇠(R)가 칸에 찍히지 않게
  return new Promise((r) => { done = r; });
}
