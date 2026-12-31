// 브릿지페이 1층 로비 모델. 가구 좌표는 js/places.js 의 lobby 와 맞췄다 (x→x, y→z).
// 한밤의 로비: 불은 거의 꺼져 있고, 정문 유리로 가로등 빛이 길게 든다. 로고 벽만 금색으로 밝다.
import * as ART from './art.js';
import * as A2 from './art2.js';
const DDAY = ART.P('dday_box', (...a) => A2.lightbox('상장까지', ART.dday.text)(...a));
import { M, at, mug, sheet, stack, chair, blink, sign } from './office.js';
import { shell, frontWall, entrance, doorway, vending, plant, extinguisher } from './parts.js';

const TOP = 12.4;        // 경비 책상 안쪽 판 높이
const LEDGE = 15.6;      // 손님 쪽 턱 높이
const WOOD = '#3a3550';
const D = { body: `${WOOD}/wood`, top: '#57506c/wood', wine: '#7a3b48/leather', wineL: '#8c4a57/leather', wineD: '#5e2c38/leather', gold: '#d9b964/metal' };

/** 조사 지점과 나가는 곳의 안내 글씨가 붙는 자리 [x, 높이, z] */
export const ANCHOR = {
  l_cctv: [58, 15, 103], l_radio: [100.5, 22, 117], l_trash: [121.5, 9, 116], l_mail: [93, 41, 58], l_logo: [161, 52.5, 58], l_wreath: [234, 50, 70], l_stairs: [280, 42, 58], l_vending: [306.5, 41.5, 66],
  office: [44, 49, 58], gukbap: [160, 4, 174],
};

/** 화환: 삼발이 위의 꽃 원반과 리본 두 줄. 리본은 원반 아래에 넓게 드리워 글씨가 가리지 않는다 */
function wreath(k, x, z, key, cols, [left, right]) {
  at(k, x, z, 0, () => {
    for (const [a, b] of [[-5.4, 2.4], [5.4, 2.4], [0, -4.6]]) k.rod([0, 22, 0], [a, 0, b], 0.45, M.dsteel);
    k.rod([0, 20, -0.4], [0, 45, -1.6], 0.5, M.dsteel);
    k.at(0, 37, 0, { rx: 1.3 }, () => { k.cyl(0, 0, 0, 8.4, 8, 1.6, 14, '#2f5a47/plain', { top: k.atlas.art(`wreath_${key}`, 31, 26, A2.wreathFace(key, cols)) }); });
    for (let i = 0; i < 9; i++) { const a = (i / 9) * 6.283 + 0.3; k.box(Math.cos(a) * 8.6 - 1.1, 37 + Math.sin(a) * 8.2 - 1, 0.4, 2.2, 2.2, 1.2, i % 2 ? '#3f7359/flat' : '#2f5a47/flat'); }     // 둘레로 삐져나온 잎
    for (const [at0, str, c, ink] of [[-9, left, '#fbf6ea', '#1c1830'], [0.6, right, '#ffe9ec', '#8e1c2a']]) k.box(at0, 1.5, 3, 8.4, 27, 0.3, { f: A2.ribbon(str, c, ink), all: '#d8d0c4/flat' }, { glow: { f: 0.42 }, snap: true });
  });
}

function walls(k) {
  shell(k, { floor: A2.stone('lobby', '#6c7593', '#646d8a', 16, 6, { vein: 0.55, inlay: [0.045, 0.1, 0.955, 0.9] }), wall: (y, h) => A2.panels('lobby', '#7d849e', y, h, 38, 0.3), base: '#7d849e', skirt: '#3d445c' });
  // 정문과 양옆 통유리. 가로등 빛이 이 모양대로 바닥에 깔린다
  const SIDE = [[58, 128], [192, 262]]; const mull = SIDE.flatMap(([a, b]) => [0, 1, 2, 3, 4].map((i) => a + ((b - a) * i) / 4));
  frontWall(k, { holes: [[58, 128, 4, 46], [130, 190, 0, 46], [192, 262, 4, 46]], posts: [...mull.map((x) => [x, 4, 46]), ...[130.9, 145, 160, 175, 189.1].map((x) => [x, 0, 46])], bars: [[58, 262, 35]] });
  entrance(k, 128, 192, { glass: SIDE, posts: mull });
  k.part('room', () => {
    // 엘리베이터 두 대와 그 사이 호출 버튼
    for (const [i, x] of [13, 47].entries()) {
      doorway(k, x, 27, 40, A2.liftDoor, { frame: '#565f7c/metal' });
      k.box(x + 8, 42.8, 57, 11, 8.7, 0.8, { f: A2.liftLamp(i ? '1' : '12'), all: M.ink }, { glow: { f: 1.3 }, snap: true });
    }
    k.box(42.2, 15, 57, 3.6, 8, 0.6, { f: A2.callPanel, all: M.trim }, { glow: { f: 0.35 } });
    // 로고 벽을 위에서 비추는 등
    k.box(120, 53.6, 57, 82, 1.2, 2.6, M.dsteel); k.box(121, 53.4, 57.4, 80, 0.25, 2, '#ffe2b0/flat', { glow: 1.4 });
    // 천장 밑 CCTV, 소화기
    k.box(225.4, 52.4, 57, 5, 1.2, 4, M.white); k.ball(227.9, 51.4, 59.4, 2, 1.7, 2, '#1b2030', { seg: 8, rows: 5 }); blink(k, 'ready', () => k.box(227.5, 50.2, 61.2, 0.9, 0.7, 0.2, '#ff5a5a/flat', { glow: 1.6 }));
    extinguisher(k, 262.6, 59.4);
    // 비상구 표지
    k.box(272, 44.4, 57, 16, 8.7, 1, { f: A2.exitSign, all: '#14583c/flat' }, { glow: { f: 0.95 }, snap: true });
    // 정문 옆 우산 비닐 통과 눈 녹은 자국은 없다. 대신 손님용 긴 의자와 화분
    k.box(224, 0, 126.6, 66, 12.4, 5, { f: D.wine, t: D.wineL, all: D.wineD }); k.box(226, 0, 131.6, 62, 6.4, 13.6, { f: D.wine, t: D.wineL, all: D.wineD });
    for (const x of [224, 285.6]) k.box(x, 0, 128, 4.4, 9, 17.4, { t: D.wineL, all: D.wine });
    for (const x of [228.5, 249, 269.5]) k.box(x, 6.4, 132, 19.6, 1.3, 12.6, { t: D.wineL, f: D.wine, all: D.wineD });
    at(k, 240, 138, 0.2, () => k.box(-4, 0, -3, 8, 0.5, 6, { t: ART.doc, all: '#c9ced9/flat' }), 7.7); at(k, 277, 139, 0, () => k.cyl(0, 0, 0, 1.2, 1.5, 3.6, 7, '#e2e4ea/plain', { top: '#3b2c2b/flat' }), 7.7);
    plant(k, 303, 142, { r: 6.6, h: 10, n: 14, len: 9, up: 16, pot: '#575f7c/plain', seed: 3 });
    // 난 화분 (리본 달린 선물)
    at(k, 234.5, 79, 0, () => { k.cyl(0, 0, 0, 2.6, 2.2, 4.4, 8, '#e9e4d8/plain', { top: M.soil }); for (let i = 0; i < 7; i++) k.at(0, 4, 0, { ry: i * 0.9, rz: 0.5 + (i % 3) * 0.14 }, () => k.box(-0.4, 0, -0.2, 0.8, 8 + (i % 2) * 2, 0.4, i % 2 ? '#4b8064/flat' : '#5f9a72/flat')); k.box(-0.4, 9, 0, 0.8, 5, 0.3, '#5f9a72/flat'); k.box(-1, 13.4, 0, 2, 1.6, 0.4, '#f4eef6/flat'); k.box(-3.4, 4.4, 2.3, 2.6, 6, 0.2, '#f6e3e6/flat'); });
  });
  k.part('spot:l_mail', () => { k.box(80, 17, 57, 26, 22, 2.2, { f: A2.mailbox, t: '#8d94aa/plain', all: '#565d76/plain' }); sign(k, 93, null, 57.2, '우편함', { bg: '#2a3046', fg: '#eef2fa', pad: [4, 2], edge: '#565d76', glow: 0.4, on: 39.6 }); });
  k.part('spot:l_logo', () => { k.box(114, 12, 57, 94, 40, 1.2, { f: A2.logoWall, all: '#1b1e2c/plain' }, { glow: { f: 0.5 }, snap: true }); k.box(114, 10.4, 57, 94, 1.6, 2, D.gold); });
  k.part('spot:l_stairs', () => doorway(k, 268, 24, 40, A2.steelDoor(), { frame: '#3f4a5a/metal' }));
  k.part('spot:l_vending', () => vending(k, 297, 57.4, 19, 41, 8.6, '#b8323c', A2.vendFront('lobby', '#b8323c', ['#d8434d', '#3f7fc8', '#4aa07c', '#e9c46a', '#e6e9f0'])));
  k.part('spot:l_wreath', () => { wreath(k, 221, 70, 'a', ['#f3f0e4', '#e9a6bd', '#d9b964'], ['축상장', '한빛']); wreath(k, 247.5, 71, 'b', ['#f1e7c8', '#e9c46a', '#d86a7a'], ['축발전', '임직원']); });
}

function desk(k) {
  k.part('room', () => {
    // 손님 쪽 턱과 안쪽 판, 양 끝 옆판
    k.box(38, 0, 113, 79, LEDGE, 8.4, { f: A2.deskFront(WOOD), t: D.top, all: D.body }); k.box(37.4, LEDGE, 112.4, 80.2, 1, 9.6, { t: '#8d86a4/wood', all: '#6a6384/wood' });
    k.box(38, 0, 97.6, 79, TOP, 15.4, { t: '#4a4560/wood', all: D.body }); for (const x of [38, 115]) k.box(x, 0, 97.6, 2, LEDGE, 15.4, D.body);
    sign(k, 77.5, 10.6, 121.4, '안 내', { bg: '#d9b964', fg: '#2a2338', glow: 0.25, pad: [5, 2], edge: '#8a6f2c' });
    // 안쪽 판 위: 방문 기록부, 손난로 상자, 머그잔
    k.at(0, TOP, 0, () => {
      at(k, 84, 104, 0.12, () => k.box(-5.5, 0, -3.6, 11, 0.6, 7.2, { t: A2.logbook, all: '#30406a/plain' })); k.rod([88, 0.9, 102], [91.5, 0.9, 105.6], 0.3, '#d8434d/flat');
      at(k, 106, 102.6, -0.2, () => { k.box(-3, 0, -2, 6, 2.6, 4, { t: '#f0a5bb/plain', all: '#e68aa4/plain' }); k.box(-1.6, 2.6, -1.2, 2.6, 0.5, 2, '#f6f1e6/flat'); }); mug(k, 96, 101, '#dfe3ec');
    });
    // 턱 위: 귤 바구니 (겨울이면 윤 이사가 두고 가던 것)
    at(k, 111, 117, 0, () => { k.cyl(0, 0, 0, 3.2, 3.8, 1.8, 9, '#8d6e4c/weave', { top: '#5a4632/flat' }); for (const [x, z, y] of [[-1.3, -0.6, 1.4], [1.2, -0.9, 1.4], [0, 1.1, 1.4], [0.1, -0.2, 2.9]]) k.ball(x, y + 0.9, z, 1.35, 1.2, 1.35, '#f0933a', { seg: 7, rows: 5 }); k.box(-0.2, 5, -0.4, 0.5, 0.5, 0.5, '#4b8064/flat'); }, LEDGE + 1);
    // 경비원 의자: 걸쳐 둔 방한 점퍼
    chair(k, 96, 91, Math.PI + 0.35, { color: '#4a5478/weave', coat: ART.COAT.parka, tone: '#55688f' });
    // 정문 옆 입간판: 불이 켜져 있다
    at(k, 30, 152, 0, () => { for (const x of [-12, 10.6]) { k.box(x, 0, -1.6, 1.4, 5, 1.4, M.dsteel); k.box(x - 1.4, 0, -3, 4.2, 0.8, 5.6, M.ink); } k.box(-15, 5, -1.6, 30, 34, 2.4, { f: DDAY, all: '#2a3046/metal' }, { glow: { f: 0.42 }, snap: true }); });
    // 구겨 버린 종이 하나
    k.ball(127.6, 0.9, 121.4, 1, 0.9, 1, '#d7dce7', { seg: 5, rows: 4, flat: true });
  });
  // CCTV: 책상에 눕혀 박은 화면 두 장. 경비원 쪽으로 살짝 기울어 있다
  k.part('spot:l_cctv', () => k.at(0, TOP, 0, () => {
    k.box(42, 0, 99, 33, 1.5, 11, { t: '#20253a/plain', all: '#2e344a/metal' });
    for (const x of [43.4, 59.2]) k.at(x, 1.5, 104.5, { rx: -0.08 }, () => { k.box(0, 0, -4.9, 14.4, 0.5, 9.8, { t: A2.cctv, all: M.ink }, { glow: { t: 1.15 } }); });
    for (const [i, c] of ['#63e0a0', '#ff5a5a', '#ffd76e'].entries()) k.box(43.6 + i * 1.6, 1.5, 109.2, 0.9, 0.3, 0.6, `${c}/flat`, { glow: 1.4 });
    k.box(64, 1.5, 109, 9.6, 0.5, 0.9, { t: ART.keyboardDev, all: M.ink });
  }));
  k.part('spot:l_radio', () => at(k, 100.5, 117, 0.08, () => { k.box(-5.2, 0, -1.9, 10.4, 6, 3.8, { f: A2.radioFace, t: '#7d5a4c/plain', all: '#55392f/plain' }); k.rod([3.8, 6, -0.8], [7.4, 13.6, -1.4], 0.25, '#c9d0de/flat'); k.box(-4.6, 6, -0.6, 4, 0.5, 1.2, M.ink); blink(k, 'ready', () => k.box(3.2, 4.2, 1.9, 0.8, 0.8, 0.15, '#ff8a4a/flat', { glow: 1.6 })); }, LEDGE + 1));
  // 경비실 휴지통: 구겨진 즉석복권이 삐죽 나와 있다
  k.part('spot:l_trash', () => at(k, 121.6, 116.6, 0, () => {
    k.cyl(0, 0, 0, 2.9, 3.5, 7.4, 10, '#4a5269/metal', { top: '#161a26/flat' }); k.cyl(0, 7.4, 0, 3.7, 3.7, 0.5, 10, '#6b748e/metal', { top: null });
    for (const [x, z, r] of [[-1.2, 0.4, 0.5], [1.1, -0.6, -0.6], [0.2, 1.2, 1.1]]) k.at(x, 6.9, z, { ry: r, rz: 0.4 * r, rx: 0.5 }, () => k.box(-1.9, 0, -1.3, 3.8, 0.3, 2.6, { t: A2.lotto, all: '#d8c05a/flat' }, { glow: 0.12 }));
    k.ball(-0.4, 7.6, -0.8, 1.1, 0.9, 1.1, '#e6e9f0', { seg: 5, rows: 4, flat: true });
    k.at(5, 0.1, 3, { ry: 0.6 }, () => k.box(-1.9, 0, -1.3, 3.8, 0.25, 2.6, { t: A2.lotto, all: '#d8c05a/flat' }, { glow: 0.12 }));       // 통을 빗나간 한 장
  }));
}

export function buildLobby(k) { walls(k); desk(k); }

export const LOOK = {
  name: '1층 로비', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: ['wallL', 'wallR'],
  hemi: ['#3f529c', '#151a30', 0.95], front: ['#7f93cc', 0.55], fill: [0.42, 0.46, 0.66],
  lights: [
    // 정문 유리로 드는 가로등 빛: 문 모양으로 길게 깔리고 문살 그림자가 진다
    { kind: 'sun', name: 'street', color: '#8fb0ff', power: 3.4, from: [0.16, 0.4, 1], shadow: { size: 2048, soft: 1.2, by: ['front', 'ceiling', 'room', 'cast'] } },
    // 로고 벽을 훑는 금빛
    { kind: 'spot', color: '#ffd49a', power: 1500, pos: [161, 56, 62.5], aim: [161, 0, 70], angle: 1.12, blur: 0.9, decay: 1.5, shadow: { size: 1024, soft: 2 } },
    // 엘리베이터 앞 천장 등 하나
    { kind: 'spot', color: '#cfe0ff', power: 900, pos: [44, 57, 66], aim: [44, 0, 74], angle: 0.72, blur: 0.9, decay: 1.5, shadow: { size: 1024, soft: 2 } },
    { kind: 'point', color: '#5fd6ff', power: 150, pos: [58, 19, 102], reach: 58, decay: 1.3 },       // CCTV 화면
    { kind: 'point', color: '#ffb0b8', power: 150, pos: [306.5, 24, 72], reach: 60, decay: 1.3 },     // 자판기
    { kind: 'point', color: '#58e8a8', power: 70, pos: [280, 47, 61], reach: 46, decay: 1.3 },        // 비상구 표지
    { kind: 'point', color: '#ffe6c0', power: 110, pos: [30, 22, 160], reach: 56, decay: 1.3 },        // 입간판
    { kind: 'point', color: '#8fa9e6', power: 150, pos: [70, 40, 186], reach: 130, decay: 1.1 },      // 어두운 구석을 받쳐 주는 빛
  ],
  palette: null,
  grade: { uExposure: 1, uContrast: 1.12, uSat: 0.98, uVig: 0.25, uBloom: 0.34, uAO: 0.82, uLevels: 32, uChroma: 72, uDither: 0.7 },
};
