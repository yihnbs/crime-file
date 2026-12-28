// 사건 고르기: 메인 화면에서 '새로 시작'을 누르면 나온다. 도트 그림 카드가 나란히 서고, 고른 사건만 넓어지며 움직인다.
// 그림은 240×160 도트 (design/art_v2/cases.py 가 만든다). 화면 전체는 640×360 칸이고 여기서는 눈, 눈꺼풀, 깜빡임만 그린다.
// 사건을 더하려면 CASES 에 한 칸을 넣고 assets/cases/<id>.png 를 두면 된다. open: true 인 것만 시작할 수 있다.
import { sfx } from '../audio.js';

const CASES = [
  {
    id: 'ipo', name: '상장 전야', kind: '살인 수사', open: true, art: ['ipo', 'ipo_b'],
    plot: '밤 11시 40분, 모르는 번호로 전화가 왔다. "장부가 조작됐습니다." 다음 날 아침, 전화를 건 재무이사가 회사에서 죽은 채 발견됐다.',
    role: '형사. 죽은 사람이 마지막으로 전화한 상대다.',
    play: '현장을 뒤지고, 사람마다 다른 말에서 거짓말을 찾는다.',
  },
  {
    id: 'witness', name: '기억을 잃은 목격자', kind: '기억 추적', open: true, art: ['witness'],
    plot: '어젯밤 친구가 옥상에서 떨어져 죽었다. 병실에서 눈을 뜬 나는 유일한 목격자다. 그런데 떠오르는 기억마다 나를 범인으로 가리킨다.',
    role: '한여름, 스물한 살. 그날 밤의 기억을 잃었다.',
    play: '떠오르는 말을 직접 치면 기억이 돌아온다. 같은 기억도 앞뒤를 알면 뜻이 바뀐다.',
  },
  {
    id: 'village', name: '수상한 마을', kind: '잠입과 탈출', open: false, art: ['village', 'village_b'],
    plot: '폭우로 다리가 끊겨 산골 마을에 갇혔다. 모두가 웃으며 밥을 차려 준다. 그런데 누구에게 물어도 토씨까지 똑같은 대답이 돌아온다.',
    role: '혼자 여행하다 마을에 갇힌 외지인.',
    play: '내가 한 말이 소문이 되어 돈다. 바깥으로 통하는 전화를 찾아 진짜 경찰을 부른다.',
  },
];

const W = 640; const H = 360;
const TOP = 36; const TALL = 160; const WIDE = 240; const GAP = 12;                      // 카드 자리 (칸)
const SLIM = (W - 40 - WIDE - GAP * (CASES.length - 1)) / (CASES.length - 1);            // 고르지 않은 카드의 폭
const root = document.getElementById('cases');
const g = root.querySelector('canvas').getContext('2d');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const pct = (v, all) => `${(v / all) * 100}%`;

const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const bayer = (x, y) => (B4[(y & 3) * 4 + (x & 3)] + 0.5) / 16;
const A = {};
const ready = Promise.all(CASES.flatMap((c) => c.art).map(async (n) => { const im = new Image(); im.src = `assets/cases/${n}.png`; await im.decode(); A[n] = im; })).catch((e) => console.warn('사건 그림을 못 불러왔다', e));

// ---------------------------------------------------------------- 카드 안의 그림. t = 이 사건을 고른 뒤 흐른 시간(초). 고르지 않은 카드는 t = null
const flakes = Array.from({ length: 46 }, (_, i) => ({ x: Math.random() * WIDE, y: Math.random() * 100, v: 9 + (i % 3) * 8 }));
const LIFE = {
  ipo(t) {
    if (!A.ipo_b) return;
    g.drawImage(A.ipo_b, 0, 0);
    flakes.forEach((f, i) => { const s = t ?? 0; g.fillStyle = i % 3 ? '#8ea8e2' : '#eaf0fd'; g.fillRect(Math.round((f.x + s * f.v * 0.25) % WIDE), Math.round((f.y + s * f.v) % 98), 1, 1); });
    g.drawImage(A.ipo, 0, 0);
    if (t === null) return;
    const beat = (t * 26) % 60; if (beat < 28) { g.fillStyle = '#ffd9d4'; g.fillRect(40 + Math.floor(beat), 80, 2, 1); }      // 멎은 선 위로 점만 지나간다
    const turn = (t * 0.9) % 1; const side = turn < 0.5;                                                                       // 창밖 경찰차의 빛이 천장과 벽을 번갈아 훑는다
    const k = Math.sin((turn % 0.5) * 2 * Math.PI) * 0.2; g.fillStyle = side ? '#c22a3c' : '#2f56c8';
    for (let y = 0; y < 111; y++) for (let x = 0; x < 78; x++) { const d = 1 - x / 78; if (k * d > bayer(x, y)) g.fillRect(side ? x : WIDE - 1 - x, y, 1, 1); }
  },
  witness(t) {
    if (!A.witness) return;
    g.drawImage(A.witness, 0, 0);
    if (t === null) return;
    const drop = (t * 0.8) % 1; if (drop < 0.3) { g.fillStyle = '#fffdf6'; g.fillRect(222, 27 + Math.round(drop * 24), 1, 2); }   // 링거가 떨어진다
    const f = t % 5.3; if ((f > 3.1 && f < 3.16) || (f > 3.24 && f < 3.36)) { g.fillStyle = 'rgba(4, 9, 13, .5)'; g.fillRect(0, 0, WIDE, TALL); }   // 형광등이 깜빡
    // 눈꺼풀: 처음에는 힘겹게 뜨고, 그 뒤로는 가끔 깜빡인다
    const open = t < 0.5 ? t * 0.7 : t < 0.8 ? 0.35 - (t - 0.5) : t < 1.7 ? 0.05 + (t - 0.8) * 1.06 : Math.min(1, Math.abs(((t - 1.7) % 4.6) - 4.4) / 0.16);
    if (open >= 1) return;
    g.fillStyle = '#04060f';
    for (let x = 0; x < WIDE; x++) {
      const bow = 1 - ((x - WIDE / 2) / (WIDE / 2)) ** 2; const half = open * (26 + 66 * bow);
      for (const [y0, dir] of [[Math.round(TALL / 2 - half), -1], [Math.round(TALL / 2 + half), 1]]) {
        if (dir < 0) g.fillRect(x, 0, 1, Math.max(0, y0)); else g.fillRect(x, y0, 1, Math.max(0, TALL - y0));
        for (let k = 1; k < 9; k++) if (1 - k / 9 > bayer(x, y0 - dir * k)) g.fillRect(x, y0 - dir * k, 1, 1);
      }
    }
  },
  village(t) {
    if (!A.village) return;
    const f = t === null ? 0 : t % 5.6;                                                      // 가끔 불이 나가고 눈만 빛난다
    g.drawImage((f > 2.3 && f < 2.4) || (f > 2.52 && f < 2.8) ? A.village_b ?? A.village : A.village, 0, 0);
    if (t === null) return;
    for (let i = 0; i < 9; i++) { const k = (t * (0.07 + (i % 3) * 0.02) + i / 9) % 1; g.fillStyle = i % 2 ? '#dd6b45' : '#7a2f4f'; g.fillRect(Math.round((i * 67 + k * 90 + Math.sin(k * 9 + i) * 8) % WIDE), Math.round(k * TALL), 2, 1); }   // 낙엽
  },
};

// ---------------------------------------------------------------- 화면
const GLOW = { ipo: '#1b2850', witness: '#123f45', village: '#4a2236' };
let at = 0; let since = 0; let raf = 0; let width = [];
const cards = CASES.map((c) => {
  const b = document.createElement('button'); b.type = 'button'; b.className = `case${c.open ? '' : ' soon'}`;
  b.append(Object.assign(document.createElement('b'), { textContent: c.name }), Object.assign(document.createElement('small'), { textContent: c.open ? c.kind : '만드는 중' })); return b;
});
root.querySelector('.cards').append(...cards);

function frame(now, last) {
  const ease = 1 - Math.exp(-Math.min(0.05, (now - last) / 1000) * 16);
  width = width.map((w, i) => { const to = i === at ? WIDE : SLIM; return Math.abs(to - w) < 0.6 ? to : w + (to - w) * ease; });
  g.fillStyle = '#060814'; g.fillRect(0, 0, W, H);
  let x = 20; const xs = width.map((w) => { const v = x; x += w + GAP; return v; });
  // 고른 카드 뒤로 번지는 사건의 색
  const mid = xs[at] + width[at] / 2; g.fillStyle = GLOW[CASES[at].id];
  for (let yy = 0; yy < 226; yy += 2) for (let xx = 0; xx < W; xx += 2) { const v = 0.75 - Math.hypot((xx - mid) / 1.5, yy - 112) / 170; if (v > 0 && v > bayer(xx >> 1, yy >> 1)) g.fillRect(xx, yy, 2, 2); }
  CASES.forEach((c, i) => {
    const l = Math.round(xs[i]); const w = Math.round(xs[i] + width[i]) - l; const on = i === at;
    g.save(); g.beginPath(); g.rect(l, TOP, w, TALL); g.clip(); g.translate(l + Math.round((w - WIDE) / 2), TOP); LIFE[c.id](on ? (now - since) / 1000 : null); g.restore();
    if (!on) { g.fillStyle = 'rgba(6, 8, 20, .58)'; g.fillRect(l, TOP, w, TALL); }
    Object.assign(cards[i].style, { left: pct(l, W), width: pct(w, W) });
  });
  raf = requestAnimationFrame((n) => frame(n, now));
}

/** 사건을 고른다. 고른 사건의 id, 뒤로 가면 null. wipe: 하던 판이 있으면 한 번 더 물어본다 */
export async function chooseCase({ wipe = false } = {}) {
  await ready;
  const go = root.querySelector('.go'); let sure = false;
  const mark = (i) => {
    at = i; since = performance.now(); sure = false; const c = CASES[i];
    cards.forEach((b, k) => { b.classList.toggle('on', k === i); b.setAttribute('aria-pressed', k === i); });
    root.querySelector('.plot').textContent = c.plot; root.querySelector('.role').textContent = c.role; root.querySelector('.play').textContent = c.play;
    go.textContent = c.open ? '이 사건 맡기' : '아직 만드는 중'; go.className = c.open ? 'go' : 'go soon';
  };
  width = CASES.map((_, i) => (i === 0 ? WIDE : SLIM)); mark(0);
  root.classList.remove('hidden'); cancelAnimationFrame(raf); raf = requestAnimationFrame((n) => frame(n, n));
  await wait(30); root.classList.add('on');
  return new Promise((done) => {
    const end = (id) => { document.removeEventListener('keydown', key, true); root.onclick = null; sfx[id ? 'click' : 'close'](); done(id); };
    const start = () => {
      if (!CASES[at].open) { sfx.deny(); go.classList.remove('no'); void go.offsetWidth; go.classList.add('no'); return; }
      if (wipe && !sure) { sure = true; go.textContent = '하던 게 지워진다. 한 번 더 누르면 시작'; go.classList.add('sure'); sfx.deny(); return; }
      end(CASES[at].id);
    };
    const move = (i) => { if (i === at) return; mark(i); sfx.type(); };
    const key = (e) => {
      const step = { ArrowLeft: -1, KeyA: -1, ArrowRight: 1, KeyD: 1 }[e.code];
      if (step) { e.preventDefault(); move((at + step + CASES.length) % CASES.length); }
      if ((e.code === 'Space' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); start(); }
      if (e.key === 'Escape') { e.preventDefault(); end(null); }
    };
    root.onclick = (e) => {
      const i = cards.indexOf(e.target.closest('.case'));
      if (i >= 0) { if (i === at) start(); else move(i); } else if (e.target.closest('.go')) start(); else if (e.target.closest('.back')) end(null);
    };
    document.addEventListener('keydown', key, true);
  });
}

export function closeCases() { cancelAnimationFrame(raf); root.classList.add('hidden'); root.classList.remove('on'); }
