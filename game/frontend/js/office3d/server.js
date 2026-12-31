// 서버실. 좁고 긴 방: 양옆에 랙, 가운데 사람 하나 지나갈 통로, 안쪽에 문지호의 책상.
// 좌표는 js/places.js 의 server 와 맞췄다 (x→x, y→z). 시야가 정면 고정이라 랙의 앞면(불빛)은 앞을 보고 선다.
import * as ART from './art.js';
import { M, CUT, at, blink, monitor, mug, can, chair } from './office.js';
import { shade } from './paint.js';
import { P, mid } from './art.js';

const H = 46;                       // 벽 높이
const X0 = 108; const X1 = 212;     // 방 안쪽 폭
const Z0 = 40; const Z1 = 180;
const RH = 29;                      // 랙 높이
const ROWS = [86, 118, 150];        // 랙 한 줄의 뒷면 깊이. 사이가 벌어져야 뒤 랙의 불빛이 보인다

const floorArt = P('srv_floor', (g, w, h, r) => {
  g.r(0, 0, w, h, '#2a3352');
  for (let y = 0; y < h; y += 12) g.r(0, y, w, 1, '#1a2038');
  for (let x = 0; x < w; x += 13) g.r(x, 0, 1, h, '#1a2038');
  for (let i = 0; i < w * h * 0.05; i++) g.r(r() * w, r() * h, 1, 1, r() < 0.5 ? '#34406a' : '#222a46');
  // 통로 가운데의 바람 구멍 타일
  for (let y = 62; y < h - 14; y += 24) for (let j = 2; j < 10; j += 2) g.r(w * 0.39, y + j, w * 0.22, 1, '#10142a');
});
const wallArt = P('srv_wall', (g, w, h, r) => {
  for (let y = 0; y < h; y++) g.r(0, y, w, 1, shade('#3a466c', 0.04 - 0.28 * (y / h)));
  for (let x = 12; x < w; x += 26) g.r(x, 0, 1, h, '#27304e');
  for (let i = 0; i < w * h * 0.02; i++) g.r(r() * w, r() * h, 1, 1, '#2c3658');
});
/** 랙 앞면: 검은 문 안에 한 칸씩 쌓인 장비. key 마다 불빛 자리가 다르다 */
const rack = (key) => P(`srv_rack_${key}`, (g, w, h, r) => {
  g.r(0, 0, w, h, '#0e1122'); g.r(0, 0, w, 1, '#515d82'); g.r(0, 0, 1, h, '#39435f'); g.r(w - 1, 0, 1, h, '#080a16');
  for (let y = 3; y < h - 4; y += 6) {
    g.r(2, y, w - 4, 4, '#1c2339'); g.r(2, y, w - 4, 1, '#2d3756');
    for (let x = 4; x < w * 0.55; x += 2) g.r(x, y + 2, 1, 1, '#0b0e1c');                     // 통풍 구멍
    for (let x = Math.round(w * 0.6); x < w - 4; x += 3) if (r() < 0.7) g.r(x, y + 2, 1, 1, ['#5cf2a0', '#5cc8ff', '#5cc8ff', '#ffb060'][(r() * 4) | 0]);
  }
});
const cableArt = ['#4d8fd8', '#d9b964', '#b84a58'];
const notice = P('srv_notice', (g, w, h) => {
  g.r(0, 0, w, h, '#efe9d8'); g.r(0, h - 1, w, 1, '#b9b09a'); g.r(w - 1, 0, 1, h, '#c9c0a8');
  mid(g, w, 17, '공지', '#232a44', 'small');
  for (let y = 15; y < h - 3; y += 3) g.r(2, y, w - 4 - (y % 9 === 0 ? 5 : 0), 1, '#8b90a4');
  g.r((w >> 1) - 1, 1, 3, 2, '#d8434d');
});
const doorFace = P('srv_door', (g, w, h) => {
  g.r(0, 0, w, h, '#59648a'); g.r(0, 0, w, 1, '#8792b4'); g.r(0, 0, 1, h, '#737ea0'); g.r(w - 1, 0, 1, h, '#2f3756'); g.r(0, h - 3, w, 3, '#414a6c');
  g.r(2, Math.round(h * 0.52), 2, 2, '#d5dbea');
});

export const ANCHOR = { jiho: [174, 30, 76], office: [160, 4, 172] };

function shell(k) {
  k.part('shell', () => {
    k.box(X0 - 4, -9, Z0 - 4, X1 - X0 + 8, 9, Z1 - Z0 + 7, { f: ART.slab, t: null, all: '#10142a/flat' });
    k.floor(X0, Z0, X1, Z1, 0.01, k.atlas.face(floorArt, X1 - X0, Z1 - Z0, 't'));
    k.box(X0 - 4, 0, Z0 - 4, X1 - X0 + 8, H, 4, { f: wallArt, t: CUT, all: null });
    for (const x of [X0 - 4, X1]) k.box(x, 0, Z0, 4, H, Z1 - Z0 - 40, { t: CUT, all: '#20284a/flat' });
    for (const x of [X0 - 4, X1]) k.box(x, 0, Z1 - 40, 4, 8, 40, { t: CUT, all: '#20284a/flat' });
    // 카메라 쪽 벽은 밑동만. 가운데가 문 자리
    for (const [a, b] of [[X0 - 4, 146], [174, X1 + 4]]) k.box(a, 0, Z1 - 3, b - a, 3.4, 3, { t: CUT, all: '#39425f/plain' });
    for (const x of [144.4, 174]) k.box(x, 0, Z1 - 4, 1.6, 14, 4.4, M.rail);
    // 뒷벽 위 배선 받침과 늘어진 선
    k.box(X0, 37, Z0, X1 - X0, 1.2, 4, M.dsteel);
    for (const [i, x] of [114, 119, 197, 203].entries()) k.rod([x, 37, Z0 + 3], [x + (i & 1 ? 3 : -2), 8, Z0 + 5], 0.4, `${cableArt[i % 3]}/flat`);
  });
}

/** 랙 한 대. (x,z) 는 왼쪽-뒤 바닥 */
function unit(k, x, z, w, h, key) {
  k.box(x, 0, z, w, h, 10, { f: rack(key), t: '#333d60/metal', all: '#151a30/plain' }, { glow: { f: 0.75 }, snap: true });
  k.box(x - 0.3, h, z - 0.3, w + 0.6, 0.8, 10.6, '#454f74/metal');
  const s = key.charCodeAt(0) + z;
  for (let i = 0; i < 3; i++) blink(k, 'disk', () => k.box(x + 3 + ((s * (i + 3)) % (w - 7)), h - 5 - i * 7.6, z + 10, 1.1, 1.1, 0.1, `${['#8fffc8', '#9fdcff', '#ffd08a'][(i + z) % 3]}/flat`, { glow: 1.7 }));
}

function racks(k) {
  k.part('room', () => {
    for (const [i, z] of ROWS.entries()) {
      unit(k, 109, z, 15.5, RH, `a${i}`); unit(k, 196, z, 15.5, RH, `d${i}`);
      if (i) { unit(k, 125, z, 15.5, RH, `b${i}`); unit(k, 180, z, 15.5, RH, `c${i}`); }        // 안쪽 줄은 비워서 책상 앞에 한 평 남긴다
    }
    unit(k, 109, 44, 15.5, 33, 'e'); unit(k, 196, 44, 15.5, 33, 'f');
    // 통로 가장자리를 따라 흐르는 선
    k.rod([143, 0.5, 92], [141.5, 0.5, 174], 0.5, '#1c2444/flat'); k.rod([177.5, 0.5, 96], [178.5, 0.5, 170], 0.5, '#1c2444/flat');
  });
}

/** 안쪽의 작은 책상. 모니터 두 대와 캔, 컵 */
function desk(k) {
  k.part('room', () => {
    k.box(129, 11.8, 44, 40, 1.4, 13, { t: '#6c7494/plain', all: '#4a5270/plain' });
    for (const x of [130, 166.8]) for (const z of [45, 55]) k.box(x, 0, z, 1.2, 11.8, 1.2, M.dsteel);
    k.at(0, 13.2, 0, () => {
      monitor(k, 140, 48, 0.12, ART.SCREEN.chart, { w: 15, h: 9.6, y: 3 }); monitor(k, 157.4, 48, -0.12, ART.SCREEN.chat, { w: 15, h: 9.6, y: 3 });
      k.box(141, 0, 52.4, 12, 0.6, 3.8, { t: ART.keyboardDev, all: M.ink }); mug(k, 165.4, 52.6, '#d8434d');
      for (const [x, z] of [[131.6, 47], [134, 49.6], [132, 53]]) can(k, x, z, '#4aa07c');
    });
    chair(k, 137, 66, 0.7);      // 옆으로 빼 놓은 의자
  });
  // 모니터 빛이 바닥에 번진 자리를 받쳐 주는 것은 조명(LOOK)이 한다
}

function things(k) {
  k.part('room', () => {
    // 테이프 감은 상자
    at(k, 188, 73, -0.08, () => {
      k.box(-6, 0, -4.5, 12, 9.4, 9, { t: ART.boxTop, all: '#a08059/card' });
      k.box(-1.3, 9.4, -4.6, 2.6, 0.2, 9.2, '#d8cda8/flat'); k.box(-1.3, 0, 4.5, 2.6, 9.4, 0.2, '#d8cda8/flat'); k.box(-6.1, 4, 4.5, 12.2, 1.6, 0.25, '#c9bd96/flat');
    });
    // 바깥으로 활짝 열어 둔 문. 안쪽 면이 보이고 거기 공지 한 장
    k.box(119, 0, 178, 24.6, 31, 1.4, { f: doorFace, t: '#8792b4/metal', all: '#2f3756/plain' }, { glow: { f: 0.04 } });
    k.box(123.4, 7, 179.5, 15.4, 21, 0.2, { f: notice, all: null }, { glow: { f: 0.22 }, snap: true });
  });
}

export function buildServer(k) { shell(k); racks(k); desk(k); things(k); }

export const LOOK = {
  name: '서버실', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 98], walls: [],
  hemi: ['#3c5aa0', '#0d1128', 0.95], front: ['#7f93cc', 0.45], fill: [0.5, 0.52, 0.68],
  lights: [
    ...[[160, 50, 96], [160, 50, 128], [160, 50, 160]].map((pos) => ({ kind: 'point', color: '#4f86ff', power: 150, pos, reach: 80, decay: 1.2 })),
    { kind: 'point', color: '#9fc8ff', power: 170, pos: [150, 24, 64], reach: 80, decay: 1.25 },     // 모니터
    { kind: 'point', color: '#ffe4cc', power: 80, pos: [172, 34, 94], reach: 52, decay: 1.2 },       // 문지호 얼굴
    { kind: 'point', color: '#b9c8ee', power: 120, pos: [152, 40, 196], reach: 70, decay: 1.2 },     // 열린 문으로 드는 사무실 빛
  ],
  palette: null,
  grade: { uExposure: 1, uContrast: 1.12, uSat: 1.04, uVig: 0.42, uBloom: 0.44, uAO: 0.85, uLevels: 32, uChroma: 72, uDither: 0.7 },
};
