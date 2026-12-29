// 3층 복도 모델. 가구 좌표는 js/witness/places.js 의 hall 과 맞췄다 (x→x, y→z).
// 형광등 둘이 켜진 병원 복도: 왼쪽이 302호 문, 가운데가 간호사실, 오른쪽 끝 창으로 비 오는 아침이 보인다.
import * as ART from './art.js';
import * as A2 from './art2.js';
import { M, at, blink, sheet, sign, binders, monitor, mug, stack } from './office.js';
import { shell, doorway, vending, plant } from './parts.js';
import { flip } from './alive.js';

const C = { steel: '#9fb0b8/metal', dsteel: '#5b6a72/metal', frame: '#d5dde2/metal', wood: '#a8845c/wood', seat: '#4f8a8c', top: '#dfe6e6/plain' };
const COUNTER = 16.4;      // 간호사실 카운터 윗면
const SEAT = 7.4;          // 대기 의자 앉는 면

/** 조사 지점과 나가는 곳의 안내 글씨가 붙는 자리 [x, 높이, z] */
export const ANCHOR = { h_station: [192, 48, 58], h_vending: [257.5, 43, 62], h_board: [97.5, 48.4, 58], h_clock: [132, 47.6, 58], h_floor: [130, 9, 150], ward: [36, 43.6, 58] };

/** 젖은 신발 자국 하나. (x,z) 가 가운데, ry 가 가는 쪽. kind: 'wave' 물결무늬 / 'bars' 굵은 줄 셋 */
function print(k, x, z, ry, kind, left) {
  const c = '#5f7884/flat'; const top = (x0, z0, w, d) => k.box(x0, 0, z0, w, 0.06, d, { t: c, all: null });
  at(k, x, z, ry, () => k.at(left ? -1.5 : 1.5, 0, 0, () => {
    if (kind === 'bars') { for (const zz of [-2.5, -1.1, 0.3]) top(-1, zz, 2, 0.9); top(-0.8, 1.9, 1.6, 1.3); }
    else { for (const [i, zz] of [-2.5, -1.5, -0.5, 0.5].entries()) top(-1 + (i & 1) * 0.5, zz, 1.5, 0.6); top(-0.7, 1.9, 1.4, 1.2); }
  }));
}
/** 자국 한 줄: 점들을 잇는 길을 따라 왼발 오른발을 번갈아 찍는다 */
function trail(k, pts, kind, step = 7.5) {
  let n = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, az] = pts[i]; const [bx, bz] = pts[i + 1]; const len = Math.hypot(bx - ax, bz - az); const ry = Math.atan2(-(bx - ax), -(bz - az));
    for (let d = i ? step : 0; d <= len; d += step) { print(k, ax + ((bx - ax) * d) / len, az + ((bz - az) * d) / len, ry, kind, n & 1); n++; }
  }
}

function walls(k) {
  const paper = { wall: '#aabfba', wood: '#5f8a8c', rail: 13, step: 0, cap: '#d5dfdc' };
  shell(k, { floor: A2.stone('hall', '#8ea2ac', '#879ca6', 16, 6, { vein: 0.1, joint: -0.2 }), wall: (y, h, x, w) => A2.wainscot('hall', y, h, x, w, paper), base: '#aabfba', skirt: '#3f5a60', holes: [[150, 234], [278, 312]], sill: [17, 46], under: '#2f3f46' });
  // 간호사실 위를 덮는 그림자용 뚜껑: 창빛이 간호사실 구멍으로 새어 들지 않게
  k.part('ceiling', () => k.box(140, 46.5, 10, 104, 1, 47.4, '#000000/flat'));
  // 바닥의 길잡이 띠
  k.part('decal:guide', () => { k.box(0, 0, 108.6, 320, 0.05, 2.4, { t: '#5f9a9c/flat', all: null }); k.box(0, 0, 111.6, 320, 0.05, 0.6, { t: '#a9c8c8/flat', all: null }); });
  // 오른쪽 끝 창: 비 오는 바깥
  for (let i = 0; i < 4; i++) blink(k, 'rain', () => k.box(278, 17, 54.6, 34, 29, 0.05, { f: A2.rainView('hall', i), all: null }, { glow: { f: 1 } }));
  k.part('glass', () => k.quad([279, 17, 55.8], [311, 17, 55.8], [311, 44.6, 55.8], [279, 44.6, 55.8], k.atlas.face(ART.windowGlass, 32, 27.6, 'f')));
  k.part('room', () => {
    k.box(275.6, 15.2, 55, 38.8, 1.8, 5.4, { t: '#f0f4f5/plain', all: '#cfd9dc/plain' });
    for (const [x, w] of [[277, 2], [294, 2], [311, 2]]) k.box(x, 17, 56, w, 29, 1.4, C.frame); k.box(277, 44.6, 56, 36, 1.8, 1.4, C.frame);
    // 302호 문과 번호판
    doorway(k, 24, 24, 42, A2.wardDoor(), { frame: '#8f9ea4/metal' }); k.box(28.6, 19, 57.72, 5, 17, 0.2, '#52707c/flat', { glow: 0.12 });
    sign(k, 36, null, 57.2, '302', { bg: '#2f5a5e', fg: '#f4f7f8', pad: [5, 2], edge: '#1f3a3e', glow: 0.4, on: 44.6 });
    k.box(53, 22, 57, 2.6, 5.4, 1.8, '#e8eef0/plain'); k.box(53.6, 21, 57.6, 1.4, 1, 1, '#7fb0c8/flat');                      // 손 소독제
    // 벽 손잡이
    k.box(56, 12.2, 58.8, 90, 1.4, 1.4, C.wood); for (let x = 60; x < 146; x += 20.5) k.box(x, 12.5, 57, 0.8, 0.8, 2.2, C.dsteel);
    // 비상벨과 우산꽂이
    k.box(240.4, 30, 57, 3.6, 3.6, 1, '#b8323c/plain'); blink(k, 'ready', () => k.box(241.4, 34.6, 57.2, 1.6, 1.6, 0.9, '#ff5a5a/flat', { glow: 1.5 }));
    at(k, 273.6, 60.4, 0, () => { k.cyl(0, 0, 0, 2.2, 2.6, 7, 8, '#5b6a72/metal', { top: '#20282e/flat' }); k.rod([0.4, 5, 0], [1.6, 14.6, -0.6], 0.5, '#2f4f8a/flat'); k.rod([-0.6, 5, 0.4], [-1.8, 13, 0.2], 0.5, '#b8323c/flat'); });
  });
  k.part('spot:h_board', () => k.box(72, 20, 57, 51, 27, 0.9, { f: A2.noticeBoard, all: '#5b4c3a/plain' }, { glow: { f: 0.12 }, snap: true }));
  k.part('spot:h_clock', () => k.box(126, 33, 57, 12, 14, 1.2, { f: A2.clockAt(9, 20), all: '#20303a/plain' }));
}

function station(k) {
  k.part('room', () => {
    // 간호사실 안: 뒷벽 선반의 차트철, 안쪽 책상
    k.box(144, 0, 26, 96, 33, 4, { f: '#b9cac6/plain', t: '#000000/flat', all: '#7f9490/plain' }); k.box(144, -1, 30, 96, 1, 24, '#62757c/plain');
    k.box(152, 17.4, 30, 80, 0.8, 5.6, '#dfe6e6/plain');
    k.at(0, 18.2, 0, () => { binders(k, 170, 33, 30, 7, 'hallA', ['#3f6a8a', '#4f8a8c', '#e8eef0', '#c9404a', '#e9c46a']); binders(k, 213, 33, 26, 6.6, 'hallB', ['#e8eef0', '#3f6a8a', '#7d8a98', '#c9404a']); k.box(189, 0, 31, 7, 4.4, 3.6, '#f4f1e6/card'); });
    k.box(156, 0, 36, 70, 12.4, 12, { t: C.top, f: '#9fb0b4/plain', all: '#7d8f94/plain' });
    k.at(0, 12.4, 0, () => { monitor(k, 176, 41.4, 0.1, ART.SCREEN.off); stack(k, 198, 42, 3, 0.2); mug(k, 210, 43, '#e8eef0'); k.box(216, 0, 39, 5.4, 4.4, 3.6, { f: '#d5dbe2/plain', all: '#aab3b8/plain' }); });
  });
  k.part('spot:h_station', () => {
    k.box(146, 0, 57, 92, COUNTER, 8, { f: A2.stationFront, t: C.top, all: '#9fb0b4/plain' }); k.box(145.4, COUNTER, 56.6, 93.2, 0.8, 9, { t: '#cfd9d8/plain', all: '#a9b8b8/plain' });
    k.at(0, COUNTER + 0.8, 0, () => {
      sheet(k, 190, 61.2, -0.08, A2.chartTop, 9.6, 6.4);                                                     // 펼쳐 둔 차트
      k.rod([196.4, 0.3, 62.6], [200.6, 0.3, 61.4], 0.3, '#2f4f8a/flat');
      k.cyl(157, 0, 61, 1.3, 1.3, 3, 7, '#5b6a72/metal', { top: '#20282e/flat' }); for (const [dx, c] of [[-0.4, '#2f4f8a'], [0.5, '#b8323c']]) k.rod([157 + dx, 2.6, 61], [157 + dx * 2.4, 5.6, 60.6], 0.25, `${c}/flat`);
      k.box(222, 0, 59, 3.4, 4.6, 3.4, { f: '#e8eef0/plain', all: '#cfd9dc/plain' }); k.box(223.2, 4.6, 60.2, 1, 1.2, 1, '#7fb0c8/flat');          // 손 소독제
      k.box(206, 0, 58.6, 9, 0.5, 5.6, { t: '#f4f1e6/flat', all: '#4f6a8a/plain' }); k.box(208.6, 0.5, 58.2, 3.8, 0.5, 1.2, '#9aa3a8/metal');       // 방문객 명부
    });
    sign(k, 192, null, 57.2, '간호사실', { bg: '#2f5a5e', fg: '#f4f7f8', pad: [5, 2], edge: '#1f3a3e', glow: 0.45, on: 47 });
  });
  k.part('spot:h_vending', () => vending(k, 247, 57.4, 21, 41, 7.4, '#2f66c8', A2.vendFront('hall', '#2f66c8', ['#6b4a3a', '#f0ead8', '#e9c46a', '#6b4a3a', '#f0ead8'])));
}

function hall(k) {
  k.part('room', () => {
    // 대기 의자 넷: 이쪽을 보고 앉는다
    k.box(171, 3.6, 134, 82, 1.4, 1.6, C.dsteel); for (const x of [174, 211, 248]) { k.box(x, 0, 131, 1.4, 3.6, 12, C.dsteel); k.box(x - 2, 0, 130.6, 5.4, 0.7, 1.4, C.dsteel); k.box(x - 2, 0, 142, 5.4, 0.7, 1.4, C.dsteel); }
    for (let i = 0; i < 4; i++) { const x = 171.4 + i * 20.6; const c = i === 1 ? '#5f9a9c' : C.seat;
      k.box(x, 5, 131.6, 19, SEAT - 5, 11.4, { t: `${c}/plain`, f: `${shadeOf(c)}/plain`, all: `${shadeOf(c)}/plain` }); k.box(x, SEAT, 129.6, 19, 10.6, 1.8, { f: `${c}/plain`, t: `${c}/plain`, all: `${shadeOf(c)}/plain` }); }
    // 왼쪽 아래 이동 침대
    at(k, 43, 160, 0, () => {
      for (const x of [-22, 20]) for (const z of [-7, 5]) { k.box(x, 2, z, 1.2, 9.4, 1.2, C.steel); k.cyl(x + 0.6, 0, z + 0.6, 1.3, 1.3, 2, 7, '#20282e/plain'); }
      k.box(-23, 6, -6.6, 46, 0.8, 12.6, C.dsteel); k.box(-24, 11.4, -8, 48, 1.4, 16, C.steel); k.box(-23.4, 12.8, -7.6, 46.8, 2.6, 15.2, { t: '#e8eef0/cloth', all: '#cfd9dc/cloth' });
      k.box(-21.6, 15.4, -5.6, 10, 1.8, 11.2, { t: '#f6f9fa/cloth', all: '#cfd9dc/cloth' }); k.box(4, 15.4, -7, 18, 1.2, 14, { t: '#6fa0a0/cloth', all: '#4f8082/cloth' });
      k.box(-24, 12.8, 8.2, 48, 5.4, 0.6, C.steel);
    });
    plant(k, 301, 160, { r: 6, h: 9.6, n: 14, len: 8.6, up: 15, pot: '#dfe6e6/plain', seed: 8 });
    k.cyl(160, 0, 70.6, 2.6, 3.1, 7, 8, '#aab6ba/metal', { top: '#3a444a/flat' });                           // 휴지통
  });
  // 셋째 자리의 보온병 가방. 2장부터 있다
  k.part('spot:h_bag', () => {
    k.at(222.6, SEAT, 137.6, { ry: -0.12 }, () => { k.box(-4.6, 0, -2.6, 9.2, 7, 5.2, { f: A2.lunchBag, t: '#30506a/plain', all: '#2a4860/plain' }); k.rod([-3, 7, 0], [0, 9.6, 0], 0.35, '#20384c/flat'); k.rod([3, 7, 0], [0, 9.6, 0], 0.35, '#20384c/flat'); });
  });
  // 젖은 바닥과 미끄럼 주의 판
  k.part('spot:h_floor', () => {
    for (const [x, z, w, d] of [[112, 144, 34, 9], [120, 150, 30, 7.4], [106, 148.6, 16, 5], [142, 146, 12, 6.4], [150, 151.6, 5, 2.6], [101, 152.6, 4, 2], [128, 141.6, 9, 3]]) k.box(x, 0, z, w, 0.05, d, { t: A2.puddle, all: null });
    at(k, 104, 141, 0.2, () => { k.at(0, 0, 0, { rx: 0.2 }, () => k.box(-3.4, 0, 0.6, 6.8, 10.6, 0.5, { f: A2.caution, all: '#c9a030/plain' })); k.at(0, 0, 0, { rx: -0.2 }, () => k.box(-3.4, 0, -1.1, 6.8, 10.6, 0.5, { f: '#e0b634/plain', all: '#c9a030/plain' })); });
  });
  // 4장: 마르면서 떠오른 신발 자국. 물결무늬는 302호 쪽으로, 세 줄짜리는 의자 앞에서 끝난다
  k.part('decal:prints', () => {
    trail(k, [[122, 143], [96, 118], [60, 92], [40, 70]], 'wave');
    trail(k, [[142, 152], [176, 156], [208, 153], [221, 148.6]], 'bars');
  });
}

const shadeOf = (c) => `#${c.slice(1).match(/../g).map((h) => Math.round(parseInt(h, 16) * 0.74).toString(16).padStart(2, '0')).join('')}`;

export function buildHall(k) { walls(k); station(k); hall(k); }

const TUBE = 1100;
export const LOOK = {
  name: '3층 복도', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: ['wallL', 'wallR'],
  hemi: ['#8aa6b2', '#24323a', 1.05], front: ['#a9bcc6', 0.55], fill: [0.46, 0.54, 0.58],
  lights: [
    { kind: 'sun', name: 'day', color: '#bcd2e0', power: 3, from: [0.3, 0.6, -0.74], shadow: { size: 2048, soft: 2, by: ['room', 'cast', 'ceiling'] } },
    // 천장 형광등 둘 (왼쪽 것이 가끔 깜빡인다)
    { kind: 'spot', name: 'tube', color: '#e6f2f4', power: TUBE, pos: [88, 57, 106], aim: [88, 0, 110], angle: 1.12, blur: 0.9, decay: 1.5, shadow: { size: 1024, soft: 2.4, by: ['room', 'cast'] } },
    { kind: 'spot', color: '#e6f2f4', power: 950, pos: [206, 57, 104], aim: [206, 0, 110], angle: 1.12, blur: 0.9, decay: 1.5, shadow: { size: 1024, soft: 2.4, by: ['room', 'cast'] } },
    { kind: 'point', color: '#fff0d2', power: 170, pos: [192, 38, 44], reach: 60, decay: 1.2 },      // 간호사실 안
    { kind: 'point', color: '#fff0d2', power: 55, pos: [192, 30, 70], reach: 44, decay: 1.3 },       // 카운터로 번지는 빛
    { kind: 'point', color: '#8fb8ff', power: 100, pos: [257, 24, 72], reach: 46, decay: 1.3 },      // 자판기
    { kind: 'point', color: '#bcd2e0', power: 90, pos: [295, 32, 66], reach: 50, decay: 1.2 },       // 창가
    { kind: 'point', color: '#8fb4c6', power: 170, pos: [160, 44, 188], reach: 140, decay: 1.1 },    // 어두운 앞쪽을 받쳐 주는 빛
  ],
  palette: null,
  grade: { uExposure: 1, uContrast: 1.1, uSat: 0.96, uVig: 0.28, uBloom: 0.34, uAO: 0.82, uLevels: 32, uChroma: 72, uDither: 0.7 },
};

/** 비, 창빛 속 먼지, 가끔 깜빡이는 형광등 (alive.js) */
export const LIFE = {
  dust: [[8, '#dfeaf2', (r) => { const q = r(); return [250 + r() * 50 - q * 16, 6 + r() * 26, 70 + q * 40]; }, { power: 0.3 }]],
  rhythm: { rain: flip(4, 8) },
  tick: (t, L) => { const c = Math.floor(t * 8) % 96; const v = TUBE * (c === 40 || c === 42 || c === 43 ? 0.35 : 1); if (L.tube.intensity === v) return false; L.tube.intensity = v; return true; },
};
