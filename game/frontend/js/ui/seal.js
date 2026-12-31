// 봉투 붙이기. 종이가 봉투로 들어가고, 스페이스나 클릭으로 뚜껑을 덮으면 내 손이 풀칠한 자리를 눌러 붙인다. 도트 한 칸이 화면의 두 칸
import { tr } from '../i18n.js';
import { sfx } from '../audio.js';

const stage = document.getElementById('stage');
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const W = 170; const H = 130; const X = 25; const Y = 52; const BW = 120; const BH = 66; const LID = 34;      // 봉투 자리와 뚜껑 길이

/** 한 장면. paper 종이가 내려간 만큼(null 이면 없다) · lid 1 열림 ~ -1 덮임 · hand 손이 온 자리(null 이면 없다) */
function draw(g, { paper, lid, hand }) {
  const box = (x, y, w, h, c) => { g.fillStyle = c; g.fillRect(x, y, w, h); }; g.clearRect(0, 0, W, H);
  const flap = (dir, n, face, edge) => { for (let i = 0; i < n; i++) { const cut = Math.round((i / n) * (BW / 2 - 8)); const y = dir > 0 ? Y - 1 - i : Y + i; box(X + cut, y, BW - cut * 2, 1, face); box(X + cut, y, 2, 1, edge); box(X + BW - cut - 2, y, 2, 1, edge); if (i === n - 1) box(X + cut, y, BW - cut * 2, 1, edge); } };
  box(X, Y, BW, BH, '#6f5a3c');                                                              // 봉투 안쪽
  if (lid > 0) flap(1, Math.round(LID * lid), '#a88a5c', '#5a472d');
  if (paper !== null) { const y = 2 + paper; box(X + 12, y, BW - 24, 62, '#f3ead2'); box(X + 12, y, BW - 24, 1, '#fffdf6'); for (let i = 0; i < 6; i++) box(X + 20, y + 9 + i * 8, i === 0 ? 34 : 70 - (i % 3) * 9, 2, i === 0 ? '#4a4f6a' : '#a9a28e'); }
  box(X, Y + 8, BW, BH - 8, '#c9a870'); for (let i = 0; i < 8; i++) { box(X, Y + i, 5 + i * 3, 1, '#c9a870'); box(X + BW - 5 - i * 3, Y + i, 5 + i * 3, 1, '#c9a870'); }      // 앞면. 입구가 조금 파였다
  box(X, Y, 1, BH, '#5a472d'); box(X + BW - 1, Y, 1, BH, '#5a472d'); box(X, Y + BH - 1, BW, 1, '#5a472d'); box(X + 2, Y + BH - 3, BW - 4, 1, '#b08f5a');
  if (lid < 0) flap(-1, Math.round(-LID * lid), '#d8b981', '#7d6340');
  if (hand === null) return;
  const y = Y + 22; const x = hand;                                                          // 오른쪽 아래에서 온 손. 손끝으로 훑는다
  for (let i = 0; i < 40; i++) { box(x + 20 + i, y + 16 + i, 24, 1, '#5a432d'); box(x + 20 + i, y + 16 + i, 2, 1, '#8a6b49'); } box(x + 17, y + 13, 22, 4, '#cfd6e8');
  box(x + 6, y + 2, 26, 13, '#d9a077'); box(x + 6, y + 15, 26, 1, '#a86f4c'); for (let i = 0; i < 4; i++) { box(x - 4 + i, y + i * 4, 12, 3, '#d9a077'); box(x - 4 + i, y + i * 4, 3, 2, '#f0c9a4'); box(x - 3 + i, y + 3 + i * 4, 11, 1, '#a86f4c'); }
}

/** 누를 때까지 */
function press() {
  return new Promise((r) => {
    const go = (e) => { if (e.type === 'keydown' && (e.repeat || !['Space', 'Enter'].includes(e.code) || document.querySelector('.modal:not(.hidden)'))) return; e.preventDefault(); e.stopImmediatePropagation(); removeEventListener('keydown', go, true); stage.removeEventListener('click', go, true); r(); };
    addEventListener('keydown', go, true); stage.addEventListener('click', go, true);
  });
}

/** 봉투를 붙인다. paper 가 거짓이면 빈 봉투 */
export async function seal(paper = true) {
  const box = document.createElement('div'); box.id = 'seal'; const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
  const go = document.createElement('p'); go.append(Object.assign(document.createElement('kbd'), { textContent: 'Space' }), tr('pick.seal')); go.className = 'off'; box.append(c, go); stage.append(box);
  const at = { paper: paper ? 0 : null, lid: 1, hand: null }; const step = async (key, list, ms) => { for (const v of list) { at[key] = v; draw(g, at); await wait(ms); } };
  draw(g, at); await wait(450);
  if (paper) { sfx.close(); await step('paper', [6, 14, 24, 34, 43, 50, 54], 70); at.paper = null; draw(g, at); await wait(200); }
  go.className = ''; await press(); go.className = 'off';
  sfx.open(); await step('lid', [0.7, 0.35, 0.05, -0.3, -0.7, -1], 65); await wait(150);
  await step('hand', [130, 100, 70, 48, 34], 50); await step('hand', [34, 48, 62, 76, 90, 104], 80); sfx.stamp(); await wait(250); await step('hand', [120, 140, null], 50);
  await wait(700); box.remove();
}
