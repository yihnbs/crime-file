// 24시 한우국밥 모델. 가구 좌표는 js/places.js 의 gukbap 과 맞췄다 (x→x, y→z).
// 눈 오는 밤에 혼자 불 켜진 집: 식탁마다 갓등이 따뜻하게 떨어지고, 주방에서는 솥이 끓고, 문으로는 바깥의 푸른 밤빛이 든다.
import * as ART from './art.js';
import * as A2 from './art2.js';
import { WALL, CUT, M, at, blink, sign } from './office.js';
import { shell, frontWall, entrance, doorway } from './parts.js';
import { dice } from './alive.js';

const TABLE = 11.6;      // 식탁 윗면
const COUNTER = 14.6;    // 계산대 윗면
const LAMP_Y = 21;       // 갓등 아랫변. 식탁 바로 위까지 낮게 내려와 있다 (높으면 뒷벽 앞에 선 사람의 발을 가린다)
const W = { top: '#c9a074/wood', edge: '#8a6448/wood', leg: '#3a3038/metal', dark: '#5b3d30/wood', darkTop: '#7a5744/wood', pot: '#2b2326/plain' };
const SEATS = [[26, 90], [106, 90], [186, 90], [26, 130], [186, 130]];   // 식탁 다섯 벌 (막힌 곳의 왼쪽 위)
const TV_POWER = 90;

/** 조사 지점과 나가는 곳의 안내 글씨가 붙는 자리 [x, 높이, z] */
export const ANCHOR = {
  g_pot: [42, 37, 58], g_toilet: [88, 42, 58], g_menu: [134, 56, 58], g_tv: [191.5, 49, 58], g_calendar: [222.5, 45, 58],
  g_pos: [242, 27.5, 82], g_coupon: [261, 25, 84], g_stairs: [303, 42, 62], lobby: [160, 4, 174],
};

/** 국밥 한 상. hot: 김이 오르는 새 국밥인지, 다 먹은 빈 그릇인지 */
const meal = (k, x, z, hot) => at(k, x, z, 0, () => {
  k.cyl(0, 0, 0, 3.7, 3.7, 0.4, 10, '#4a3a34/plain', { top: '#3a2c28/flat' });
  k.cyl(0, 0.4, 0, 2.3, 3.1, 2.3, 10, W.pot, { top: hot ? '#c9682e/flat' : '#3a2a26/flat', topGlow: hot ? 0.35 : 0 });
  k.cyl(5.2, 0, -1.4, 1.3, 1.7, 1.7, 8, M.steel, { top: hot ? '#f4f1e6/flat' : '#aab3c7/flat' });
  k.cyl(-5.3, 0, -1.7, 1.6, 1.6, 0.5, 8, '#e8e6df/plain', { top: '#c9404a/flat' }); k.cyl(-5.1, 0, 2.1, 1.4, 1.4, 0.5, 8, '#e8e6df/plain', { top: '#6ea85a/flat' });
  k.rod([3.4, 0.3, 2.8], [7.6, 0.3, 1.7], 0.3, '#c9d0de/flat');
});

/** 식탁 한 벌 (막힌 곳 38×29). fn 안의 원점은 식탁 윗면 가운데 */
function table(k, x0, z0, fn) {
  const stool = (x, z) => { k.cyl(x, 0, z, 2.7, 2.2, 6.2, 8, W.leg, { top: null }); k.cyl(x, 6.2, z, 3.5, 3.5, 1.4, 10, '#a82f38/leather', { top: '#cf525a/leather' }); };
  stool(x0 + 9, z0 + 4.4); stool(x0 + 29, z0 + 4.4);
  k.box(x0 + 2, TABLE - 1.4, z0 + 9.6, 34, 1.4, 12, { t: W.top, all: W.edge });
  for (const x of [x0 + 3, x0 + 33.6]) for (const z of [z0 + 10.4, z0 + 19.8]) k.box(x, 0, z, 1.4, TABLE - 1.4, 1.4, W.leg);
  k.box(x0 + 4, 3.2, z0 + 15, 30, 0.8, 0.8, W.leg);
  k.at(x0 + 19, TABLE, z0 + 15.6, () => {
    k.box(-16, 0, -4.6, 3.2, 2.2, 9, { t: '#8a6448/wood', all: W.dark });                                       // 수저통
    k.box(12.4, 0, -4.8, 3.4, 2.8, 3.4, { t: '#f4f1e6/plain', all: M.steel });                                  // 냅킨
    k.cyl(14, 0, 2.8, 1.9, 1.5, 2.6, 8, '#5a3a30/plain', { top: '#b8323c/flat' });                              // 깍두기 단지
    fn?.();
  });
  stool(x0 + 9, z0 + 25); stool(x0 + 29, z0 + 25);
}

/** 식탁 위 갓등: 갓 자체가 은은히 빛난다 */
const pendant = (k, x, z) => at(k, x, z, 0, () => {
  k.box(-0.3, 4.6, -0.3, 0.6, 3.4, 0.6, M.ink);   // 줄은 조금만 남기고 걷어 냈다 (길면 뒤쪽 식탁과 TV 를 가른다)
  k.cyl(0, 0.4, 0, 5.6, 1.5, 4.2, 10, '#e9a55c/plain', { top: '#3a3038/flat', glow: 0.8 }); k.cyl(0, 0, 0, 5.8, 5.6, 0.5, 10, '#ffe2b0/flat', { top: null, glow: 1.3 });
}, LAMP_Y);

function walls(k) {
  const paper = { wall: '#c9bc9c', wood: '#74503a', rail: 21, step: 7, tile: 8 };
  shell(k, { floor: A2.planks('gukbap', '#8a6046', 9), wall: (y, h, x, w) => A2.wainscot('gukbap', y, h, x, w, paper), base: '#b9ab8c', skirt: '#4a3028', holes: [[10, 74]], sill: [15, 45], under: '#3a2a2a', edge: '#6b4a3a/wood' });
  // 문과 양옆 창. 가로등 빛이 이 모양대로 바닥에 푸르게 깔린다
  const GLASS = [[22, 118], [202, 298]]; const mull = GLASS.flatMap(([a, b]) => [0, 1, 2].map((i) => a + ((b - a) * i) / 2));
  frontWall(k, { holes: [[142, 178, 0, 42]], posts: [[160, 0, 42]], bars: [[142, 178, 33]] });   // 빛은 문으로만 든다. 창까지 뚫으면 따뜻한 바닥이 온통 얼룩진다
  entrance(k, 140, 180, { mat: A2.doormat('#5a3a30', '#8a6a50'), frame: '#6b4a3a/wood', stub: '#4a3430/plain', glass: GLASS, posts: mull, cut: 10 });
}

function kitchen(k) {
  k.part('room', () => {
    // 주방 안: 타일 벽, 스테인리스 조리대, 선반
    k.box(6, 0, 26, 72, 34, 4, { f: A2.tiles('kitchen', '#d6cfbc', 6), t: CUT, all: '#8a8478/plain' }); k.box(6, -1, 30, 72, 1, 23, '#4a4650/plain');
    for (const x of [8, 54]) k.box(x, 0, 30, 22, 12, 19.6, { t: '#b9c0cc/metal', f: '#8b94a6/metal', all: '#6f788c/metal' });
    k.box(8, 19, 30, 22, 0.8, 4.4, M.steel); k.box(54, 20, 30, 22, 0.8, 4.4, M.steel);
    // 왼쪽 조리대: 엎어 쌓은 뚝배기, 도마와 파
    for (const [x, z, h] of [[13, 36, 5], [19.4, 35.6, 6.6], [15.6, 42.4, 3.4]]) k.cyl(x, 12, z, 2.6, 3.1, h, 8, W.pot, { top: '#1b1618/flat' });
    k.box(21.6, 12, 40.6, 7.6, 0.6, 6, { t: '#d9b98a/wood', all: '#a8845c/wood' }); k.box(22.4, 12.6, 42, 5.4, 0.5, 1.1, '#6ea85a/flat'); k.box(23, 12.6, 43.8, 4.6, 0.5, 1, '#e8f0d8/flat'); k.rod([23, 12.8, 45.8], [28.4, 12.8, 45], 0.3, '#c9d0de/flat');
    for (const [i, c] of ['#aab3c7', '#aab3c7', '#d9b964'].entries()) k.cyl(12 + i * 4.4, 19.8, 32.2, 1.9, 2.3, 2.4 + (i & 1), 8, `${c}/metal`, { top: '#e8e6df/flat' });
    for (const [i, c] of ['#4a2f24', '#b8323c', '#4a2f24'].entries()) k.cyl(24 + i * 2.2, 19.8, 32, 0.9, 0.9, 3.6, 6, `${c}/plain`, { top: '#d9b964/flat' });
    // 오른쪽 조리대: 밥솥, 반찬 통
    k.cyl(61, 12, 37, 4.4, 4.4, 5.6, 10, '#d8dbe2/plain', { top: '#b9bfcc/metal' }); k.box(59.6, 14, 41.3, 2.8, 1.6, 0.3, M.ink); blink(k, 'ready', () => k.box(60.5, 14.5, 41.6, 1, 0.8, 0.1, '#ff8a4a/flat', { glow: 1.6 }));
    for (const [x, z, c] of [[67.4, 33.6, '#c9404a'], [71.6, 33.6, '#e9c46a'], [67.4, 40.6, '#6ea85a'], [71.6, 40.6, '#f0ead8']]) k.box(x, 12, z, 3.6, 1.6, 5.6, { t: `${c}/flat`, all: M.steel });
    for (const [i, c] of ['#b8323c', '#e9c46a', '#3d6a8a', '#e8e6df'].entries()) k.cyl(57.6 + i * 4.6, 20.8, 32.2, 1.6, 1.6, 3.2, 7, `${c}/plain`, { top: '#2a2226/flat' });
    // 손님 쪽 나무 턱, 그 위에 나와 있는 한 상과 종
    k.box(9, 14, 52.6, 66, 1.6, 8.8, { t: '#b98a5c/wood', all: '#7a5238/wood' });
    k.at(63.4, 15.6, 57.4, () => { k.box(-6, 0, -3.2, 12, 0.5, 6.4, { t: '#8a6448/wood', all: W.dark }); k.cyl(-1.6, 0.5, 0, 2.2, 2.9, 2.2, 10, W.pot, { top: '#c9682e/flat', topGlow: 0.35 }); k.cyl(3.4, 0.5, -0.6, 1.2, 1.6, 1.6, 8, M.steel, { top: '#f4f1e6/flat' }); });
    k.cyl(17, 15.6, 58.2, 1.7, 0.5, 1.3, 8, '#d9b964/metal'); k.box(16.6, 16.9, 57.8, 0.8, 0.5, 0.8, M.ink);
    // 창 위에 드리운 천과 간판
    for (let i = 0; i < 5; i++) k.box(10.4 + i * 12.8, 38.6 + (i & 1) * 0.5, 57.3, 12, 6.4 - (i & 1) * 0.5, 0.3, { f: A2.valance(), all: '#8f2731/flat' });
    k.rod([9.4, 45.3, 57.8], [74.6, 45.3, 57.8], 0.4, W.dark);
    sign(k, 42, null, 57.2, '24시 한우국밥', { bg: '#b8323c', fg: '#fff3d6', font: 'mid', pad: [6, 3], edge: '#6e1d26', glow: 0.55, on: 46.5 });
  });
  // 육수 솥: 사람 하나 들어갈 만하다
  k.part('spot:g_pot', () => {
    k.cyl(42, 0, 42.5, 8.6, 8.6, 4.6, 10, '#3a3a44/metal', { top: null });
    k.cyl(42, 4.6, 42.5, 9.4, 10.2, 19, 14, '#9aa3b4/metal', { top: A2.broth, topGlow: 0.16 }); k.cyl(42, 22.6, 42.5, 10.6, 10.6, 1, 14, '#c3cad8/metal', { top: null });
    for (const s of [-1, 1]) k.box(42 + s * 11 - 1, 19.4, 41.5, 2, 1.3, 2.2, M.dsteel);
    k.rod([46.4, 23.4, 40.6], [55.6, 30, 36.6], 0.45, '#c9d0de/flat');
  });
}

function back(k) {
  k.part('spot:g_toilet', () => { doorway(k, 79, 18, 40, A2.woodDoor('#8a6a52'), { frame: '#5b3d30/wood' }); sign(k, 88, null, 57.2, '화장실', { bg: '#efe4c8', fg: '#2a2024', pad: [4, 2], edge: '#8a6448', glow: 0.22, on: 42.4 }); });
  k.part('spot:g_menu', () => k.box(102, 11, 57, 64, 44, 1.2, { f: A2.menuBoard([['한우국밥', '11,000'], ['내장탕', '13,000'], ['수육', '25,000']], '외상 사절. 경찰도.'), all: '#3a241c/plain' }, { glow: { f: 0.2 }, snap: true }));
  k.part('spot:g_tv', () => { k.box(170, 25, 57, 43, 23, 2.4, { f: A2.tvNews(0), t: '#2b3042/plain', all: M.ink }, { glow: { f: 1.05 }, snap: true }); k.box(188.5, 22.4, 57, 6, 2.6, 1.2, M.dsteel); });
  blink(k, 'tv', () => k.box(170, 25, 59.42, 43, 23, 0.06, { f: A2.tvNews(1), all: null }, { glow: { f: 1.15 }, snap: true }));   // 가끔 터지는 카메라 불빛
  k.part('spot:g_calendar', () => { k.box(215, 20, 57, 15, 24, 0.5, { f: A2.calendarArt, all: '#d8d2c2/flat' }, { glow: { f: 0.1 } }); k.box(221.9, 44, 57, 1.2, 1, 0.7, M.dsteel); });
  k.part('room', () => {
    // 사장 뒤 선반: 소주병, 주전자, 포개 둔 그릇
    k.box(236, 30, 57, 36, 1, 4.6, { t: W.darkTop, all: W.dark }); for (const x of [239, 268]) k.box(x, 26.6, 57, 1, 3.4, 3, W.dark);
    for (let i = 0; i < 5; i++) { k.cyl(239.4 + i * 2.5, 31, 59.6, 1, 1, 3.6, 6, '#4aa07c/plain', { top: null }); k.cyl(239.4 + i * 2.5, 34.6, 59.6, 0.5, 0.5, 1.5, 5, '#4aa07c/plain', { top: '#c9404a/flat' }); }
    k.cyl(256, 31, 59.6, 2.6, 2.1, 3.4, 9, '#d9b964/metal', { top: '#b8902f/flat' }); k.rod([258.2, 32.6, 59.6], [260.6, 34, 59.6], 0.4, '#d9b964/flat');
    for (let i = 0; i < 3; i++) k.cyl(266, 31 + i * 1.1, 59.6, 2.2, 2.6, 1.1, 8, M.steel, { top: '#c9d0de/flat' });
    k.box(278, 43, 57, 11, 8.7, 0.8, { f: A2.liftLamp('2F'), all: M.ink }, { glow: { f: 1.3 }, snap: true });
  });
  // 2층 단체석으로 가는 계단. 밑에 분실물 바구니
  k.part('spot:g_stairs', () => {
    const N = 7; const X0 = 290; const RUN = 30 / N; const RISE = 4.5;
    for (let i = 0; i < N; i++) { const h = (i + 1) * RISE; k.box(X0 + i * RUN, 0, 57, RUN, h - 0.7, 9.2, { f: '#6b4a3a/flat', all: '#5b3d30/flat' }); k.box(X0 + i * RUN - 0.4, h - 0.7, 57, RUN + 0.4, 0.7, 9.8, { t: '#b08660/wood', f: '#8a6448/flat', all: '#8a6448/flat' }); }
    for (let i = 1; i < N; i += 2) k.box(X0 + i * RUN + 1.6, (i + 1) * RISE, 65.4, 0.8, 9.6, 0.8, W.dark);
    k.rod([X0 + 2.4, RISE + 9, 65.8], [321, (N + 0.4) * RISE + 9.6, 65.8], 0.5, W.darkTop); k.box(X0 + 1.6, RISE, 65.4, 0.8, 9.2, 0.8, W.dark);
    at(k, 283.6, 62.6, 0, () => {
      k.box(-4.6, 0, -3, 9.2, 4.6, 6, { t: '#3a2c22/flat', all: '#9a7a52/weave' }); k.box(-5, 4.2, -3.4, 10, 0.8, 6.8, { t: null, all: '#b08f62/weave' });
      k.box(-3.4, 4.4, -1.8, 2.8, 1.5, 2.4, '#c9404a/cloth'); k.rod([-0.6, 3.6, 1.4], [3.8, 8, -1.2], 0.6, '#30406a/cloth'); k.box(3.3, 7.6, -1.9, 1.3, 1.6, 1.3, M.ink);
      k.box(1.2, 1.2, 3, 2.6, 3.8, 0.3, '#d9a23a/weave'); k.box(1.2, 4.6, 0.6, 2.6, 0.5, 2.7, '#d9a23a/weave'); k.box(-4, 1.3, 3, 3.6, 2.6, 0.2, { f: A2.memo(), all: '#f4efe0/flat' });
    });
  });
}

function hall(k) {
  k.part('room', () => {
    // 계산대
    k.box(229, 0, 76, 49, COUNTER - 1.2, 14, { f: A2.deskFront('#6b4634'), all: W.dark }); k.box(228.4, COUNTER - 1.2, 75.4, 50.2, 1.2, 15.2, { t: W.darkTop, all: W.dark });
    k.at(0, COUNTER, 0, () => {
      at(k, 271.6, 80.6, 0, () => { k.cyl(0, 0, 0, 2.3, 1.7, 1.5, 8, '#e8e6df/plain', { top: '#f6f1e6/flat' }); for (const [x, z, c] of [[-0.7, -0.4, '#e9f4ff'], [0.8, 0.2, '#bfe6d2'], [0, 0.9, '#e9f4ff']]) k.box(x - 0.5, 1.3, z - 0.4, 1, 0.7, 0.8, `${c}/flat`); });   // 박하사탕
      at(k, 232.6, 79, 0.3, () => { k.cyl(0, 0, 0, 1.5, 1.2, 3.4, 7, '#f4f1e6/plain', { top: '#d9b964/flat' }); k.ball(0, 4.6, 0, 1.5, 1.4, 1.4, '#f4f1e6', { seg: 7, rows: 5 }); k.box(-1.3, 5.4, -0.3, 0.8, 1.1, 0.6, '#f4f1e6/flat'); k.box(0.5, 5.4, -0.3, 0.8, 1.1, 0.6, '#f4f1e6/flat'); k.box(-0.6, 3.6, 1.2, 1.2, 0.5, 0.3, '#c9404a/flat'); });   // 복고양이
    });
    // 식탁 다섯 벌
    table(k, ...SEATS[0], () => at(k, -6, 0, 0.3, () => k.box(-2.6, 0, -3.4, 5.2, 0.4, 6.8, { t: A2.memo('#f2e7cc', '#8a6448'), all: '#d8c9a8/flat' })));
    table(k, ...SEATS[1]);
    table(k, ...SEATS[2], () => meal(k, -3, 1, true));
    table(k, ...SEATS[3], () => { k.box(-9, 0, -3.6, 13, 0.5, 8, { t: '#7d6656/plain', all: '#5a463c/plain' }); for (const [x, z, n] of [[-5.6, -0.6, 3], [0.2, 0.6, 2]]) for (let i = 0; i < n; i++) k.cyl(x, 0.5 + i * 1.4, z, 2.2, 2.9, 1.5, 9, W.pot, { top: '#1b1618/flat' }); });   // 치우다 만 그릇
    table(k, ...SEATS[4], () => { meal(k, -2, 1.2, false); k.cyl(7.6, 0, -2.4, 1, 1, 3.6, 6, '#4aa07c/plain', { top: null }); k.cyl(7.6, 3.6, -2.4, 0.5, 0.5, 1.5, 5, '#4aa07c/plain', { top: '#c9404a/flat' }); k.cyl(9.8, 0, 1.2, 0.8, 0.6, 1.3, 6, '#dfe9f4/plain', { top: '#f4f8ff/flat' }); });
    // 음료 냉장고와 그 뒤에 쌓인 병 상자
    k.box(296, 0, 94, 20, 39, 16, { f: A2.coolerFront, t: '#aeb6c8/plain', all: '#8f98ae/plain' }, { glow: { f: 0.42 } }); k.box(295.6, 39, 93.6, 20.8, 1, 16.8, '#6f788c/plain'); at(k, 305, 102, 0.12, () => k.box(-6, 0, -4.6, 12, 6.4, 9.2, { f: ART.boxFace, t: ART.boxTop, all: '#a08059/card' }), 40);
    for (const [x, y, c] of [[296.6, 0, '#e9c46a'], [296.6, 7.4, '#4aa07c'], [306.4, 0, '#3f7fc8']]) k.box(x, y, 115, 9.4, 7.2, 13, { f: A2.crate(c), t: A2.crateTop(c), all: `${c}/plain` });
    // 난로와 주전자
    at(k, 112, 150, 0, () => {
      k.cyl(0, 0, 0, 5.6, 5.6, 1, 10, M.ink); k.cyl(0, 1, 0, 4.7, 4.7, 11, 12, '#4f5f58/metal', { top: null });
      k.box(-2.8, 3.2, 4.2, 5.6, 5, 0.6, { f: A2.heater, all: M.ink }, { glow: { f: 1.25 } }); k.cyl(0, 12, 0, 5.2, 5.2, 0.7, 10, M.dsteel, { top: '#3a3f4a/flat' });
      k.cyl(0, 12.7, 0, 3.1, 2.4, 3.2, 9, '#d9b964/metal', { top: '#b8902f/flat' }); k.rod([2.6, 14.3, 0.4], [5.2, 15.8, 0.8], 0.4, '#d9b964/flat'); k.box(-0.5, 15.9, -0.5, 1, 0.8, 1, M.ink);
    });
    // 문 옆 우산꽂이
    at(k, 190, 168, 0, () => { k.cyl(0, 0, 0, 2.6, 2.9, 6.4, 8, '#4a5269/metal', { top: '#161a26/flat' }); k.rod([0.4, 2, 0], [1.6, 12, -1], 0.5, '#30406a/cloth'); k.rod([-0.8, 2, 0.4], [-2.4, 11, 0.6], 0.5, '#8f2731/cloth'); });
  });
  // 포스기: 화면을 손님 쪽으로 돌려 놨다
  k.part('spot:g_pos', () => k.at(0, COUNTER, 0, () => {
    at(k, 242, 82, -0.2, () => { k.box(-3.8, 0, -2.6, 7.6, 1.2, 5.6, M.ink); k.box(-0.7, 1.2, -1.8, 1.4, 3, 1, M.dsteel); k.at(0, 3.6, -1, { rx: -0.2 }, () => k.box(-5.2, 0, 0, 10.4, 7.4, 1, { f: A2.posScreen, b: ART.monitorBack, all: M.ink }, { glow: { f: 0.95 } })); });
    at(k, 250.6, 85.4, 0.2, () => { k.box(-1.5, 0, -2.2, 3, 1.4, 4.4, M.ink); k.box(-1.1, 1.4, -1.8, 2.2, 0.3, 1.5, ART.lcd, { glow: 0.6 }); });
    at(k, 234.6, 86, 0.25, () => k.box(-2.2, 0, -1.8, 4.4, 0.2, 3.6, { t: A2.memo('#efe3a4', '#6b5a2c'), all: '#d8cc8c/flat' }));   // '외상 장부는 작년에 태웠음'
  }));
  // 단골 쿠폰함
  k.part('spot:g_coupon', () => {
    k.at(0, COUNTER, 0, () => at(k, 260.6, 84.6, 0, () => {
      k.box(-4.2, 0, -2.4, 8.4, 2.6, 4.8, { t: '#3a241c/flat', all: W.top });
      for (let i = 0; i < 5; i++) k.box(-3.6 + i * 1.5, 1, -1.8 + (i % 2) * 0.7, 2.8, 3.4 + (i % 3) * 0.5, 0.25, { f: ART.coupon, all: '#f0e6cf/flat' });
      k.cyl(6.4, 0, 0.8, 0.9, 0.9, 2.4, 6, '#8a2f38/plain', { top: '#5e1f26/flat' }); k.box(5, 0, -2.6, 3.2, 0.6, 2.2, { t: '#c9404a/flat', all: M.ink });
    }));
    sign(k, 261, 7.6, 90.1, '쿠폰', { bg: '#efe4c8', fg: '#a8242e', pad: [4, 2], edge: '#8a6448', glow: 0.22 });
  });
}

export function buildGukbap(k) {
  walls(k); kitchen(k); back(k); hall(k);
  k.part('lamp', () => { for (const [x, z] of SEATS) pendant(k, x + 19, z + 15.6); });   // 그림자를 만들지 않는 부품: 옆 식탁 불빛에 갓 그림자가 어지럽게 지지 않게
}

export const LOOK = {
  name: '24시 한우국밥', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: ['wallL', 'wallR'],
  hemi: ['#d2a47c', '#40282a', 1.1], front: ['#e0b894', 0.5], fill: [0.6, 0.5, 0.44],
  lights: [
    // 문과 창으로 드는 바깥의 밤빛
    { kind: 'sun', name: 'street', color: '#7398ff', power: 2.6, from: [0.06, 0.5, 1], shadow: { size: 2048, soft: 1.6, by: ['front', 'ceiling', 'room', 'cast'] } },
    // 식탁마다 갓등 하나
    ...SEATS.map(([x, z]) => ({ kind: 'spot', color: '#ffc98a', power: 42, pos: [x + 19, LAMP_Y - 0.6, z + 15.6], aim: [x + 19, 0, z + 16.2], angle: 1.2, blur: 0.9, decay: 1, reach: 130, shadow: { size: 512, soft: 2.2, near: 3 } })),
    // 주방에서 새는 빛과 주방 안
    { kind: 'spot', color: '#ffb872', power: 700, pos: [42, 36, 49], aim: [42, 0, 86], angle: 0.8, blur: 0.9, decay: 1.4, shadow: { size: 1024, soft: 2 } },
    { kind: 'point', color: '#ffc27a', power: 110, pos: [42, 44, 40], reach: 62, decay: 1.2 },
    { kind: 'point', name: 'tv', color: '#8fb4ff', power: TV_POWER, pos: [193, 34, 66], reach: 60, decay: 1.3 },
    { kind: 'point', color: '#cfe6ff', power: 100, pos: [306, 24, 116], reach: 50, decay: 1.3 },     // 음료 냉장고
    { kind: 'point', color: '#ff9a5a', power: 150, pos: [112, 8, 157], reach: 50, decay: 1.3 },      // 난로
    { kind: 'point', color: '#ffb25c', power: 40, pos: [283, 46, 61], reach: 40, decay: 1.3 },       // 2F 표시등
    { kind: 'point', color: '#ffd9a8', power: 95, pos: [252, 34, 84], reach: 70, decay: 1.2 },       // 계산대 위
  ],
  palette: null,
  grade: { uExposure: 1, uContrast: 1.1, uSat: 1.02, uVig: 0.28, uBloom: 0.34, uAO: 0.82, uLevels: 32, uChroma: 72, uDither: 0.7 },
};

const STEAM = '#fff0d8';
/** 김, 불빛 속 먼지, TV 불빛 (alive.js) */
export const LIFE = {
  dust: [
    [10, STEAM, (r) => [35 + r() * 14, 24 + r() * 3, 40 + r() * 6], { size: 2, life: [1.8, 1.6], drift: 5, rise: [7, 6], power: 0.5 }],           // 솥에서 오르는 김
    [8, STEAM, (r) => [28 + r() * 30, 28 + r() * 8, 58.6 + r() * 2], { size: 2, life: [2.6, 2.4], drift: 9, rise: [10, 10], power: 0.3 }],       // 주방 창으로 새어 나오는 김
    [3, STEAM, (r) => [61 + r() * 2, 19 + r(), 57.6], { life: [1.4, 1.2], drift: 3, rise: [4, 4], power: 0.5 }],                                 // 턱에 나와 있는 국밥
    [4, STEAM, (r) => [201 + r() * 3, TABLE + 3.4 + r() * 2, 106.6 + r()], { life: [1.4, 1.2], drift: 3, rise: [4, 4], power: 0.5 }],            // 식탁의 뚝배기
    [3, STEAM, (r) => [116 + r() * 2, 17 + r() * 2, 150.6], { life: [1.4, 1.2], drift: 3, rise: [5, 4], power: 0.5 }],                           // 난로 위 주전자
    [9, '#ffd9a0', (r) => { const [x, z] = SEATS[(r() * 5) | 0]; return [x + 11 + r() * 16, 14 + r() * 16, z + 12 + r() * 8]; }, { power: 0.36 }],   // 갓등 불빛 속 먼지
  ],
  rhythm: { tv: (t) => dice(5, Math.floor(t * 2)) < 0.4 },
  /** TV 불빛이 장면 따라 일렁인다. 김이 움직이는 박자(1초에 네 번)에 맞춰서만 바뀐다 */
  tick: (t, L) => { const v = TV_POWER * (0.72 + 0.56 * dice(9, Math.floor(t * 4))); if (L.tv.intensity === v) return false; L.tv.intensity = v; return true; },
};
