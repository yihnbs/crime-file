// 302호 병실 모델. 가구 좌표는 js/witness/places.js 의 ward 와 맞췄다 (x→x, y→z).
// 비가 그치지 않는 아침: 불은 머리맡 등 하나뿐이고, 창으로 드는 잿빛 빛이 두 침대 사이 바닥에 깔린다.
import * as ART from './art.js';
import * as A2 from './art2.js';
import { M, at, blink, sheet, leaves, sign } from './office.js';
import { shell, doorway } from './parts.js';
import { flip } from './alive.js';

const C = { frame: '#d5dde2/metal', steel: '#9fb0b8/metal', dsteel: '#5b6a72/metal', sheet: '#e8eef0/cloth', side: '#cfd9dc/cloth', cab: '#93a5ab/plain', cabTop: '#d5dfe2/plain' };
const MATT = 10.4;       // 매트리스 윗면
const CAB = 13;          // 머리맡 서랍장 윗면
const TABLE = 9;         // 낮은 탁자 윗면

/** 조사 지점과 나가는 곳의 안내 글씨가 붙는 자리 [x, 높이, z] */
export const ANCHOR = { w_hand: [101, 47, 58], w_locker: [211.5, 45.5, 58], w_window: [158, 50.4, 58], w_monitor: [83, 31, 70], w_charger: [87, 17, 96], w_food: [158, 19, 118], hall: [298, 43.6, 58] };

/** 병상 (폭 42, z 60~105). x0: 막힌 곳의 왼쪽 끝. cols: 담요 색 [어두운, 중간, 밝은], open: 방금 일어난 자리처럼 걷혀 있나, name: 발치 차트의 이름 */
function bed(k, x0, { cols, open = false, name = '' }) {
  const X = x0 + 1;
  k.box(X, 0, 60, 42, 21, 1.6, { f: '#cdd6d8/plain', t: '#e8eef0/plain', all: '#aab6ba/plain' });
  for (const x of [X + 1, X + 39]) for (const z of [62, 101.4]) k.box(x, 0, z, 2, 6, 2, C.dsteel);
  k.box(X + 0.6, 5.6, 61.6, 40.8, 1.6, 42, '#7f8f96/metal'); k.box(X + 1.2, 7.2, 61.6, 39.6, MATT - 7.2, 41.8, { t: C.sheet, all: C.side });
  k.at(X + 21, MATT, 68, { ry: open ? 0.12 : 0 }, () => k.box(-13, 0, -4.8, 26, 2.2, 9.6, { t: '#f6f9fa/cloth', f: '#d5dfe2/cloth', all: C.side }));
  const z0 = open ? 80 : 74; const d = 103.2 - z0;
  k.hold(92, () => k.cloth(13, 9, (u, v) => {
    const roll = open ? Math.max(0, 1 - v / 0.22) : 0; const lump = open ? 1.5 * Math.abs(Math.sin(u * 8 + v * 4)) * (1 - v * 0.5) : 0.32 * Math.abs(Math.sin(u * 7 + v * 3));
    return [X + 1.4 + u * 39.2 + (open ? Math.sin(v * 7) * 0.7 : 0), MATT + 0.35 + lump + roll * 2, z0 + v * d - roll * 1.4 * Math.sin(u * 5)];
  }, (u, v) => (v < (open ? 0.12 : 0.1) ? '#eef3f4' : cols[Math.min(2, (Math.abs(Math.sin(u * (open ? 8 : 7) + v * (open ? 4 : 3))) * 3) | 0)])));
  k.box(X, 0, 103.4, 42, 15.6, 1.6, { f: A2.bedFoot(''), t: '#e8eef0/plain', all: '#aab6ba/plain' });
  if (name) sign(k, X + 21, 8.4, 105.05, name, { bg: '#f4f6f0', fg: '#1f2c3a', pad: [4, 2], edge: '#4f5e66', glow: 0.25 });
}

/** 머리맡 서랍장. fn 안의 y=0 은 서랍장 윗면 */
const cabinet = (k, x, fn) => { k.box(x, 0, 82, 17.4, CAB, 16, { f: ART.drawers(2, '#b4c4c8', 'ward'), t: C.cabTop, all: C.cab }); k.at(0, CAB, 0, fn); };

function walls(k) {
  const paper = { wall: '#a9bdb4', wood: '#5f8a8c', rail: 13, step: 0, cap: '#d5dfdc' };
  shell(k, { floor: A2.stone('ward', '#7f989e', '#78929a', 16, 6, { vein: 0.1, joint: -0.2 }), wall: (y, h, x, w) => A2.wainscot('ward', y, h, x, w, paper), base: '#a9bdb4', skirt: '#3f5a60', holes: [[122, 194]], sill: [16, 48], under: '#2f3f46' });
  // 창: 비 오는 바깥은 네 장을 돌려 가며 보여 준다
  for (let i = 0; i < 4; i++) blink(k, 'rain', () => k.box(122, 16, 54.6, 72, 32, 0.05, { f: A2.rainView('ward', i), all: null }, { glow: { f: 1 } }));
  k.part('glass', () => { for (const x of [123, 159]) k.quad([x, 16, 55.8], [x + 34, 16, 55.8], [x + 34, 46.6, 55.8], [x, 46.6, 55.8], k.atlas.face(ART.windowGlass, 34, 30.6, 'f')); });
  k.part('spot:w_window', () => {
    k.box(119.6, 14.2, 55, 76.8, 1.8, 5.6, { t: '#f0f4f5/plain', all: '#cfd9dc/plain' });
    for (const [x, w] of [[121, 2], [156.8, 2.4], [193, 2]]) k.box(x, 16, 56, w, 31, 1.4, C.frame); k.box(121, 46.6, 56, 74, 1.8, 1.4, C.frame);
    at(k, 183, 58.2, 0, () => { k.cyl(0, 0, 0, 2.1, 2.7, 3.4, 8, '#b98a6a/plain', { top: M.soil }); }, 16); leaves(k, 183, 19, 58.2, 8, 3.8, 6.4, 4);
  });
  k.part('room', () => {
    // 양옆으로 걷어 묶은 커튼
    k.box(113, 50, 57.4, 90, 0.9, 1.4, C.steel); for (const x of [114.4, 193.4]) { k.box(x, 12.6, 58, 8.6, 37.4, 1.2, { f: A2.curtain(), all: '#aab9b8/cloth' }); k.box(x - 0.3, 27, 57.9, 9.2, 1.6, 1.5, '#8fb0b0/cloth'); }
    // 머리맡 패널 둘 (왼쪽만 등이 켜져 있다)
    k.box(26, 30, 57, 48, 9, 1.4, { f: A2.bedHead(true), all: '#b9beb4/plain' }); k.box(28.1, 35, 58.4, 20, 2.7, 0.25, '#fff3cf/flat', { glow: 1.3 });
    k.box(222, 30, 57, 48, 9, 1.4, { f: A2.bedHead(false), all: '#b9beb4/plain' });
    // 복도로 나가는 문과 비상구 등
    doorway(k, 286, 24, 42, A2.wardDoor(), { frame: '#8f9ea4/metal' }); k.box(290.6, 19, 57.72, 5, 17, 0.2, '#b9d2da/flat', { glow: 0.4 });
    k.box(290, 44.4, 57, 16, 8.7, 1, { f: A2.exitSign, all: '#14583c/flat' }, { glow: { f: 0.95 }, snap: true });
    // 손 소독제, 휴지통
    k.box(110.6, 20, 57, 2.6, 5.4, 1.8, '#e8eef0/plain'); k.box(111.2, 19, 57.6, 1.4, 1, 1, '#7fb0c8/flat'); k.cyl(114, 0, 60, 2.4, 2.9, 6.2, 8, '#aab6ba/metal', { top: '#3a444a/flat' });
  });
}

function left(k) {
  k.part('room', () => {
    bed(k, 28, { cols: ['#4f8a8c', '#5f9a9c', '#78b0ae'], open: true, name: '한여름' });
    // 링거대: 수액 줄이 침대로 내려간다
    at(k, 18.5, 77, 0, () => {
      for (let i = 0; i < 5; i++) k.at(0, 0, 0, { ry: i * 1.257 }, () => { k.box(0, 0.6, -0.4, 5.6, 0.8, 0.8, C.dsteel); k.box(4.8, 0, -0.6, 1.2, 1.2, 1.2, M.ink); });
      k.box(-0.4, 0, -0.4, 0.8, 46, 0.8, C.steel); k.box(-3.4, 45.4, -0.3, 6.8, 0.6, 0.6, C.steel); for (const x of [-3.4, 2.8]) k.box(x, 44, -0.3, 0.6, 1.6, 0.6, C.steel);
      k.box(-4.8, 35, -0.7, 4.2, 8.4, 1.4, { f: A2.ivBag, all: '#cfe2ea/flat' }, { glow: 0.14 }); k.box(1, 21, -1.6, 5.4, 7, 3.2, { f: '#dfe6e8/plain', all: '#b4c0c4/plain' }); k.box(1.8, 24.4, 1.6, 3.6, 2.4, 0.1, ART.lcd, { glow: 0.7 });
      blink(k, 'ready', () => k.box(5, 22, 1.62, 0.8, 0.8, 0.1, '#63e0a0/flat', { glow: 1.6 }));
    });
    k.rod([15.8, 35, 77], [16.6, 26, 77.6], 0.22, '#e4eef2/flat'); k.rod([16.6, 26, 77.6], [31, 12.4, 81], 0.22, '#e4eef2/flat');
    // 머리맡 서랍장: 휴지, 물컵
    cabinet(k, 74.6, () => { k.box(76, 0, 84, 5.4, 2.2, 3.6, { t: '#f4f7f8/flat', all: '#7fb0c8/plain' }); k.cyl(80.4, 0, 91, 1.2, 1, 2.8, 7, '#e8eef0/plain', { top: '#9fc4d8/flat' }); });
    // 벗어 둔 실내화
    for (const [x, z, r] of [[76.6, 107.6, 0.2], [80, 108.4, -0.1]]) at(k, x, z, r, () => { k.box(-1, 0, -2.2, 2, 0.6, 4.4, '#dfe6e8/plain'); k.box(-1, 0.6, -2.2, 2, 0.7, 2, '#7fb0c8/plain'); });
  });
  // 심박 모니터: 초록 선이 달린다
  k.part('spot:w_monitor', () => at(k, 83, 69, 0, () => {
    for (let i = 0; i < 4; i++) k.at(0, 0, 0, { ry: i * 1.571 + 0.785 }, () => { k.box(0, 0.6, -0.4, 5.4, 0.8, 0.8, C.dsteel); k.box(4.6, 0, -0.6, 1.2, 1.2, 1.2, M.ink); });
    k.box(-0.5, 0, -0.5, 1, 19, 1, C.steel); k.box(-4, 13, -2.6, 8, 0.6, 5.2, C.steel);
    k.box(-6.6, 19, -2.6, 13.2, 10.4, 5, { f: A2.ecg(-1), t: '#cfd6d8/plain', all: '#aab6ba/plain' }, { glow: { f: 0.9 } });
    k.rod([-6.6, 21, 1], [-11, 13, 5], 0.22, '#e4eef2/flat');
  }));
  for (let i = 0; i < 4; i++) blink(k, 'pulse', () => at(k, 83, 69, 0, () => k.box(-6.6, 19, 2.42, 13.2, 10.4, 0.05, { f: A2.ecg(i), all: null }, { glow: { f: 1 } })));
  // 충전기: 줄만 있고 휴대폰이 없다
  k.part('spot:w_charger', () => {
    k.at(0, CAB, 0, () => { k.box(86.6, 0, 84.2, 3, 1.5, 2.4, '#f4f7f8/plain'); const P = [[88, 0.3, 86.6], [89.4, 0.3, 90.4], [86.6, 0.3, 93.6], [88.4, 0.3, 98]]; for (let i = 0; i < P.length - 1; i++) k.rod(P[i], P[i + 1], 0.3, '#f4f7f8/flat'); });
    k.box(88.1, 5.4, 98.02, 0.6, 7.6, 0.2, '#f4f7f8/flat'); k.box(87.7, 3.4, 98.02, 1.4, 2.2, 0.3, '#8f9aa0/flat');
  });
  // 세면대와 거울
  k.part('spot:w_hand', () => {
    k.box(93, 24, 57, 16, 22, 0.8, { f: A2.mirror, all: '#8f9aa0/metal' }, { glow: { f: 0.12 } });
    k.box(91.6, 12, 57, 18.8, 4.4, 7, { t: A2.basin, f: '#e8eef0/plain', all: '#cfd9dc/plain' }); k.box(99.4, 0, 57.4, 3.2, 12, 3, '#cfd9dc/plain');
    k.box(100.4, 16.4, 57.6, 1.2, 2.6, 1, C.steel); k.box(100.4, 18.4, 57.6, 1.2, 0.7, 3, C.steel);
  });
}

function right(k) {
  k.part('spot:w_locker', () => { k.box(202, 0, 57, 19, 44, 6, { f: A2.lockerFront(), t: '#b4c4cc/plain', all: '#7d9099/plain' }); k.box(201.6, 44, 57, 19.8, 0.8, 6.4, '#7d9099/plain'); });
  k.part('room', () => {
    bed(k, 224, { cols: ['#7d8a98', '#8f9ca8', '#a3aeb8'] });
    // 오른쪽 서랍장 위의 과일 바구니, 그 뒤 보호자 의자
    cabinet(k, 270.6, () => at(k, 279.4, 90, 0, () => {
      k.cyl(0, 0, 0, 4.4, 5.2, 2.6, 10, '#9a7a52/weave', { top: '#5a4632/flat' });
      for (const [x, z, y, c, r] of [[-1.9, -0.6, 2.4, '#f0933a', 1.7], [1.7, -1, 2.4, '#d8434d', 1.7], [0, 1.5, 2.4, '#e9c46a', 1.6], [0.2, -0.2, 4.5, '#f0933a', 1.5]]) k.ball(x, y + 0.6, z, r, r * 0.9, r, c, { seg: 7, rows: 5 });
      k.rod([-4.6, 2.6, 0], [0, 9, 0], 0.3, '#b08f62/flat'); k.rod([4.6, 2.6, 0], [0, 9, 0], 0.3, '#b08f62/flat'); k.box(-1, 8.6, -0.2, 2, 1.4, 0.4, '#e68aa4/flat');
    }));
    at(k, 279, 70, 0, () => { k.cyl(0, 0, 0, 3, 3, 0.6, 8, C.dsteel); k.cyl(0, 0.6, 0, 0.8, 0.8, 6.6, 6, C.steel, { top: null }); k.cyl(0, 7.2, 0, 4.2, 4.2, 1.4, 10, '#4f6a7a/leather', { top: '#5f7f90/leather' }); });
    // 낮은 탁자: 신문과 종이컵
    k.box(136, TABLE - 1.4, 112, 44, 1.4, 14, { t: '#c9b79a/wood', all: '#8f7f66/wood' }); for (const x of [137.4, 177.4]) for (const z of [113, 123.6]) k.box(x, 0, z, 1.2, TABLE - 1.4, 1.2, C.dsteel);
    k.at(0, TABLE, 0, () => { sheet(k, 144.6, 119, 0.15, ART.doc, 7, 8); k.cyl(173, 0, 116.4, 1.1, 1.4, 2.8, 7, '#f4f7f8/plain', { top: '#6b4a3a/flat' }); });
    // 휠체어
    at(k, 31, 151, 0.45, () => {
      for (const s of [-1, 1]) { k.at(s * 6.4, 6, -1, { rz: Math.PI / 2 }, () => k.cyl(0, -0.6, 0, 6, 6, 1.2, 12, '#2a3036/plain', { top: '#8f9ea4/metal' })); k.box(s * 5 - 0.5, 0, 5.4, 1, 2.6, 2.6, M.ink); k.box(s * 5.6 - 0.5, 10.6, -3.6, 1, 0.8, 7.6, M.ink); k.box(s * 5.2 - 0.4, 17.4, -6.4, 0.8, 0.8, 2.6, M.ink); k.box(s * 3 - 1.8, 1.8, 6.4, 3.6, 0.5, 2.6, C.steel); }
      k.box(-5.2, 6.6, -4, 10.4, 1.2, 9, { t: '#3f6078/leather', all: '#30506a/leather' }); k.box(-5.2, 7.8, -5.2, 10.4, 10.2, 1.2, '#30506a/leather');
    });
    // 보호자 간이침대: 베개와 개어 둔 담요
    k.box(238, 0, 146, 62, 5.4, 16, { t: '#6fa0a0/leather', f: '#4f8082/leather', all: '#3f6a6c/leather' }); for (const x of [258.4, 279]) k.box(x, 5.4, 146, 0.5, 0.1, 16, '#3f6a6c/flat');
    k.box(241, 5.4, 149, 12, 2.2, 9.6, { t: '#f6f9fa/cloth', all: C.side }); at(k, 288.6, 154, 0.08, () => { for (let i = 0; i < 3; i++) k.box(-6.4, i * 1.2, -4.6, 12.8, 1.2, 9.2, `${['#c98a9a', '#d9a2ae', '#c98a9a'][i]}/cloth`); }, 5.4);
  });
  // 강 씨 아저씨가 가져온 죽 (2장부터)
  k.part('spot:w_food', () => k.at(0, TABLE, 0, () => {
    k.box(151, 0, 114.6, 15, 0.3, 9.4, '#c98a9a/cloth');
    k.cyl(156, 0.3, 119, 2.3, 2.3, 7.6, 9, '#a8483c/metal', { top: null }); k.cyl(156, 7.9, 119, 2.5, 2.1, 1.8, 9, '#d5dbe2/metal', { top: '#b9c0cc/flat' }); k.box(154.6, 3, 121.32, 2.8, 2.2, 0.15, '#f4f1e6/flat');
    k.cyl(162, 0.3, 118.6, 2.7, 2.2, 2, 9, '#f4f1e6/plain', { top: '#e9dcb8/flat' }); k.rod([163.4, 0.5, 121.6], [167.4, 0.5, 120.6], 0.3, '#c9d0de/flat');
  }));
}

export function buildWard(k) { walls(k); left(k); right(k); }

export const LOOK = {
  name: '302호', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: ['wallL', 'wallR'],
  hemi: ['#8aa6b2', '#24323a', 1.22], front: ['#a9bcc8', 0.62], fill: [0.44, 0.52, 0.56],
  lights: [
    // 창으로 드는 흐린 아침 빛: 창 모양으로 바닥에 깔리고 창살과 커튼 그림자가 진다
    { kind: 'sun', name: 'day', color: '#bcd2e0', power: 3.4, from: [-0.25, 0.6, -0.76], shadow: { size: 2048, soft: 2, by: ['room', 'cast', 'ceiling'] } },
    // 왼쪽 침대 머리맡 등
    { kind: 'spot', color: '#ffe9c4', power: 250, pos: [50, 34, 60.6], aim: [50, 4, 88], angle: 0.95, blur: 0.9, decay: 1.5, shadow: { size: 512, soft: 2 } },
    { kind: 'point', color: '#bcd2e0', power: 150, pos: [158, 34, 68], reach: 76, decay: 1.2 },      // 창가에 번진 빛
    { kind: 'point', color: '#6fe3a0', power: 36, pos: [83, 25, 76], reach: 34, decay: 1.3 },        // 심박 모니터
    { kind: 'point', color: '#dfeeff', power: 46, pos: [296, 26, 66], reach: 46, decay: 1.3 },       // 문 유리로 새는 복도 불빛
    { kind: 'point', color: '#58e8a8', power: 50, pos: [298, 49, 61], reach: 40, decay: 1.3 },       // 비상구 등
    { kind: 'point', color: '#8fb4c6', power: 190, pos: [160, 44, 188], reach: 140, decay: 1.1 },    // 어두운 앞쪽을 받쳐 주는 빛
  ],
  palette: null,
  grade: { uExposure: 1, uContrast: 1.1, uSat: 0.96, uVig: 0.28, uBloom: 0.34, uAO: 0.82, uLevels: 32, uChroma: 72, uDither: 0.7 },
};

/** 비, 심박 파형, 창빛 속 먼지 (alive.js) */
export const LIFE = {
  dust: [[10, '#dfeaf2', (r) => { const q = r(); return [130 + r() * 64 + q * 14, 6 + r() * 26, 74 + q * 40]; }, { power: 0.34 }]],
  rhythm: { rain: flip(4, 8), pulse: flip(4, 4) },
};
