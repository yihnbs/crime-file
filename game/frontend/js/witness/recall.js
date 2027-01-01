// 떠올리기: 눈을 감고 낱말 하나를 친다. 화면 한가운데에 곧장 써지고 (검색창이 아니라 머릿속이다), 못 떠올리면 그 말이 흩어진다. 떠오르면 빛이 전부 가운데로 모인다.
// 뜻이 가까운 기억일수록 가까이에서 밝게 빛난다 (서버의 벡터 검색 점수 그대로).
import { LANG, tr } from '../i18n.js';
import { store } from '../api.js';
import { witness } from './api.js';
import { book } from './book.js';
import { film, thumb } from './film.js';
import { sfx } from '../audio.js';
import { toast } from '../ui/fx.js';
import { panel } from '../ui/panel.js';
import { lapse } from '../ui/lives.js';
import { menu } from '../ui/kit.js';
import { voice } from '../voice.js';

const W = 640; const H = 360; const CX = 320; const CY = 150;
const root = document.getElementById('recall'); const g = root.querySelector('canvas').getContext('2d'); const form = root.querySelector('form'); const input = root.querySelector('input'); const say = root.querySelector('.say'); const lead = root.querySelector('.lead');
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const ANG = [-0.35, 2.75, 0.62, 3.75]; const FAR = 230; let raf = 0; let word = ''; let lights = []; let born = 0; let asking = false; let done = null; let turn = 0; let since = 0; let gone = 0; let bits = []; let hit = 0;      // gone: 말이 흩어지기 시작한 때, bits: 흩어지는 점들, hit: 빛이 모이기 시작한 때

const motes = Array.from({ length: 60 }, () => ({ a: Math.random() * 6.28, r: 40 + Math.random() * 330, v: 0.02 + Math.random() * 0.05, s: Math.random() }));
function glow(x, y, r, k, col) { g.fillStyle = col; for (let j = -r; j <= r; j += 2) for (let i = -r; i <= r; i += 2) { const d = 1 - Math.hypot(i, j) / r; const px = (Math.round(x + i) >> 1) << 1; const py = (Math.round(y + j) >> 1) << 1; if (d * k > (B4[((py >> 1) & 3) * 4 + ((px >> 1) & 3)] + 0.5) / 16) g.fillRect(px, py, 2, 2); } }

function frame(t) {
  g.fillStyle = '#04070f'; g.fillRect(0, 0, W, H);
  for (const m of motes) { m.a += m.v * 0.02; const pull = asking ? 0.985 : 1; m.r = m.r * pull < 30 ? 360 : m.r * pull; g.fillStyle = m.s > 0.7 ? '#5f93a5' : '#24465a'; g.fillRect(Math.round(CX + Math.cos(m.a) * m.r), Math.round(CY + Math.sin(m.a) * m.r * 0.6), 1, 1); }
  const k = Math.min(1, (t - born) / 700);
  const full = word || input.value; const pull = hit ? Math.min(1, (t - hit) / 900) : 0; glow(CX, CY, 56 + Math.min(40, full.length * 5) + pull * 60, (full ? 0.3 : 0.2) + 0.05 * Math.sin(t / 400) + pull * 0.6, pull > 0.5 ? '#5f93a5' : '#1b4655');
  g.textBaseline = 'middle'; g.textAlign = 'center'; g.font = big(full); const wide = Math.max(g.measureText(full).width, g.measureText(input.placeholder).width * 2 / 3) / 2;      // 가운데 글의 반 폭. 안내 글은 15px 이다
  if (lights.length) lights.forEach((l, i) => {
    const near = (1 - l.score) ** 0.75; g.font = `11.25px ${LANG.font}`; const size = 10 + Math.round(l.score * 22); const side = Math.max(size, g.measureText(l.name).width / 2) + 10;
    const clear = Math.min((wide + side) / Math.abs(Math.cos(ANG[i])), (size + 48) / Math.abs(Math.sin(ANG[i]) * 0.55));      // 빛도 이름도 가운데 글에 안 닿는 거리
    const r = Math.max(64 + near * FAR, clear) * (1.6 - 0.6 * (1 - (1 - k) ** 3)) * (1 - pull ** 2); const x = CX + Math.cos(ANG[i]) * r; const y = CY + Math.sin(ANG[i]) * r * 0.55; const s = l.score;
    for (let d = 14; d < r - 10; d += 6) { g.fillStyle = s > 0.52 ? '#4b8a8b' : '#1b3444'; g.fillRect(Math.round(CX + Math.cos(ANG[i]) * (d + 30)), Math.round(CY + Math.sin(ANG[i]) * (d + 30) * 0.55), 1, 1); }
    glow(x, y, 10 + Math.round(s * 22), 0.25 + s * 0.55, s > 0.52 ? '#ffdf94' : '#3f7285'); g.fillStyle = s > 0.52 ? '#fffdf6' : '#8fb7c4'; g.fillRect(Math.round(x) - 1, Math.round(y) - 1, 3, 3);
    g.font = `11.25px ${LANG.font}`; g.fillStyle = s > 0.52 ? '#ffdf94' : '#7f9fae'; const half = g.measureText(l.name).width / 2 + 4; if (!hit) g.fillText(l.name, Math.round(Math.max(half, Math.min(W - half, x))), Math.round(y) + 20 + Math.round(s * 22));   // 빛에 이름이 묻히지 않게 빛 아래로 내린다
  });
  if (word && !gone) { g.font = big(word); g.fillStyle = '#fffdf6'; g.fillText(word, CX, CY); }
  if (gone) { const q = (t - gone) / 1300; if (q >= 1) { gone = 0; word = ''; root.classList.remove('spoke'); } else for (const b of bits) if (q < b.live) { g.fillStyle = q > b.live * 0.6 ? '#3f7285' : '#cfe3e8'; g.fillRect(Math.round(b.x + b.dx * q * q), Math.round(b.y + b.dy * q * q + q * 6), 1, 1); } }
  g.textAlign = 'left'; raf = requestAnimationFrame(frame);
}

const BIG = `22.5px ${LANG.font}`;
/** 긴 말은 작은 글씨로. 칸(440)에서 안 잘리고 빛들이 화면 밖으로 안 밀린다 */
const big = (t) => { g.font = BIG; return g.measureText(t).width > 430 ? `15px ${LANG.font}` : BIG; };
/** 친 말을 점으로 풀어 흩는다 */
function scatter() {
  const c = document.createElement('canvas'); c.width = W; c.height = 60; const p = c.getContext('2d', { willReadFrequently: true }); p.font = big(word); p.textBaseline = 'middle'; p.textAlign = 'center'; p.fillText(word, CX, 30); const d = p.getImageData(0, 0, W, 60).data; bits = [];
  for (let y = 0; y < 60; y++) for (let x = 0; x < W; x++) if (d[(y * W + x) * 4 + 3] > 110) { const a = Math.random() * 6.28; const v = 30 + Math.random() * 90; bits.push({ x, y: CY - 30 + y, dx: Math.cos(a) * v + (x - CX) * 0.5, dy: Math.sin(a) * v * 0.6, live: 0.35 + Math.random() * 0.65 }); }
  gone = performance.now();
}
/** 새로 쓰기 시작하면 앞의 말은 바로 비킨다 */
input.addEventListener('input', () => { input.classList.toggle('long', big(input.value) !== BIG); if (word && !asking && input.value) { word = ''; gone = 0; root.classList.remove('spoke', 'deep'); } });
const suggest = () => { say.textContent = ''; root.classList.remove('told'); };
async function tell(lines, me) {
  root.classList.add('told'); say.textContent = '';
  for (const [i, l] of lines.entries()) { const v = voice(null); if (i) { say.append('\n'); await wait(320); } for (let k = 0; k < l.length; k++) { if (me !== turn) return; say.append(l[k]); v.speak(l, k); await wait(v.wait(l, k)); } }
}

// 조각: 내가 들은 말과 본 물건. 하나를 고르면 내가 혼잣말로 더듬고, 이어지는 말을 고르거나 직접 친다. 무엇이 이어지는지는 안 알려 준다
const pieces = root.querySelector('.pieces'); let hint = ''; let held = null;
const bit = (text, cls, onclick) => { const b = document.createElement('button'); b.type = 'button'; b.className = `btn ${cls}`; b.textContent = text; b.onclick = () => { if (!asking) onclick(); }; return b; };
function spread() { held = null; lead.textContent = hint; lead.classList.remove('mull'); pieces.className = 'pieces'; pieces.replaceChildren(...store.state.pieces.map((p) => bit(p.name, '', () => { sfx.lean(); hold(p); }))); }
function hold(p) {
  held = p; word = ''; gone = 0; lights = []; root.classList.remove('spoke'); suggest(); lead.textContent = p.mull; lead.classList.add('mull'); pieces.className = 'pieces ways';
  pieces.replaceChildren(...p.ways.map((t) => bit(t, '', () => { sfx.click(); think(t, p.id); })), bit(tr('recall.other'), 'dim', () => { sfx.close(); spread(); })); input.focus({ preventScroll: true });
}
form.addEventListener('submit', (e) => { e.preventDefault(); const t = input.value.trim(); if (t && !asking) think(t, held?.id); });
async function think(t, piece) {
  const me = ++turn; input.value = ''; input.classList.remove('long'); word = t; gone = 0; hit = 0; lights = []; root.classList.add('spoke', 'deep'); asking = true; suggest(); sfx.enter();
  let r; try { [r] = await Promise.all([witness.recall(t, undefined, piece), wait(650)]); } catch (err) { asking = false; word = ''; root.classList.remove('spoke', 'deep'); input.value = t; input.classList.toggle('long', big(t) !== BIG); sfx.deny(); toast(err.message, 'warn'); return; }
  asking = false; born = performance.now(); lights = r.trace; panel.trace(t, r.trace); sfx[r.kind === 'none' ? 'lift' : 'blip']();
  if (r.kind === 'ask') { r = await why(t, r, me); if (!r) return; }
  if (r.kind !== 'memory') { tell(r.lines, me).then(() => wait(1100)).then(() => { if (me !== turn) return; lights = []; root.classList.remove('deep'); if (held) { const p = store.state.pieces.find((x) => x.id === held.id); if (p) pieces.querySelectorAll('.btn').forEach((b) => { if (b.textContent === t) b.classList.add('heard'); }); } }); setTimeout(() => { if (me === turn && word) scatter(); }, r.kind === 'none' ? 250 : 1400); return; }
  asking = true; await wait(700); hit = performance.now(); sfx.rush(); await wait(950); asking = false; hit = 0; close(); await film(r.id, r.lines, { name: r.name }); reel(r.id); finish(r.event);
}
/** 되찾은 기억이 그날 밤의 필름에 끼워진다. 잠깐 보여 주고 저절로 걷힌다 */
const strip = document.getElementById('reel');
function reel(id) {
  const s = store.state; const mine = s.clues.filter((c) => c.kind === 'memory').sort((a, b) => a.order - b.order || a.id.localeCompare(b.id)); const frames = [...mine, ...Array.from({ length: s.memories_total - mine.length }, () => null)];
  strip.querySelector('.strip8').replaceChildren(...frames.map((m) => { const d = document.createElement('span'); d.className = `frame${m ? '' : ' none'}${m?.id === id ? ' in' : ''}`; const i = document.createElement(m ? 'img' : 'i'); if (m) { i.src = thumb(m.art); i.alt = m.name; } else i.textContent = '?'; d.append(i); return d; }));
  strip.querySelector('b').textContent = tr('recall.strip', mine.length, s.memories_total, mine.find((m) => m.id === id)?.name ?? ''); strip.className = ''; setTimeout(() => sfx.pin(), 420); setTimeout(() => { strip.className = 'bye'; }, 2600); setTimeout(() => { strip.className = 'hidden'; }, 3000);
}
/** 기억이 되묻는다. 수첩에서 답이 되는 것을 골라야 열린다. 못 열었으면 떠올리기 화면으로 돌아온다 */
async function why(t, r, me) {
  asking = true; await tell(r.lines, me); await wait(500); root.classList.add('hidden');
  const c = await book.pick({ head: r.lines[0], label: tr('recall.this'), mixed: true }); let a = null;
  if (c) try { a = await witness.recall(t, c.id); } catch (err) { sfx.deny(); toast(err.message, 'warn'); }
  root.classList.remove('hidden'); asking = false;
  if (a?.kind === 'memory') { asking = true; await tell([a.because], me); await wait(300); asking = false; return a; }
  input.focus({ preventScroll: true }); if (a) { await tell(a.lines, me); await wait(400); await lapse(); } else suggest(); root.classList.remove('deep'); lights = []; return null;
}
function close() { root.classList.add('hidden'); cancelAnimationFrame(raf); input.blur(); turn++; }
function finish(v) { const d = done; done = null; d?.(v ?? null); }
const leave = () => { if (asking || !done) return; close(); sfx.close(); finish(null); };
root.querySelector('.bye').addEventListener('click', leave);
/** 되찾은 옥상으로 간다 (js/witness/roof.js) */
root.querySelector('.roof').addEventListener('click', () => { if (asking || !done) return; close(); finish({ type: 'roof' }); });
menu({ on: () => !root.classList.contains('hidden') && !asking, input, items: () => [form.querySelector('.field'), ...root.querySelectorAll('.btn')], first: () => input, esc(full) { if (full) { input.value = ''; input.classList.remove('long'); } else if (held) spread(); else leave(); return true; } });

export const recallOpen = () => !root.classList.contains('hidden');
/** 떠올리기를 연다. 기억이 돌아와 장이 넘어가면 그 이벤트를, 그냥 닫으면 null 을 돌려준다. hint = 지금 마음에 걸리는 것 */
export function recall(line) {
  if (done) return Promise.resolve(null); hint = line; root.classList.remove('deep'); spread();
  root.querySelector('.roof').classList.toggle('hidden', !store.state.clues.some((c) => c.id === 'M1'));
  root.classList.remove('hidden'); word = ''; gone = 0; hit = 0; lights = []; root.classList.remove('spoke'); suggest(); sfx.open(); since = performance.now(); cancelAnimationFrame(raf); raf = requestAnimationFrame(frame);
  input.value = ''; input.classList.remove('long'); setTimeout(() => { if (performance.now() - since < 400) input.value = ''; input.focus({ preventScroll: true }); }, 40);   // 연 글쇠(R)가 칸에 찍히지 않게
  return new Promise((r) => { done = r; });
}
