// 브릿지페이 12층 모델. 가구 좌표는 js/places.js 의 blocks 안에 맞췄다 (x→x, y→z).
// 조사 지점은 'spot:<id>' 부품으로 따로 만든다 → 본 구현에서 그 물건만 빛나게 하거나 카메라를 붙일 수 있다.
import * as ART from './art.js';
import { slab } from './kit.js';

export const WALL = 58;          // 벽 높이
export const DESK = 13.1;               // 책상 윗면 높이
export const CUT = '#141826/flat';      // 잘라낸 벽의 단면
export const M = {
  oak: '#b8a088/wood', oakEdge: '#8d7863/wood', white: '#c9cfdc/plain', steel: '#8b94aa/metal', dsteel: '#4a5269/metal',
  black: '#262b3b/plain', ink: '#181c29/plain', fabric: '#5d6990/weave', trim: '#aab3c7/metal', seat: '#525e86/weave', seat2: '#475378/weave',
  walnut: '#4f3c37/wood', walnutTop: '#6a5249/wood', sofa: '#7c5a4c/leather', sofaL: '#8b6757/leather', sofaD: '#654739/leather',
  pot: '#c6ccd9/plain', soil: '#332c33/plain', alu: '#9ea7bb/metal', frame: '#3a4259/metal', rail: '#7f8aa6/metal',
};
/** 조사 지점의 안내 글씨가 붙는 곳 [x, 높이, z]. 물건을 가리지 않게 위쪽에 둔다. 판정 좌표는 그대로 places.js 를 쓴다 */
export const ANCHOR = {
  body: [226, 4, 69], phone: [267, 15, 63], trophy: [254, 3, 79], diary: [284, 15, 63], cabinet: [227, 15, 134], sua_desk: [73, 16, 110],
  whiteboard: [162, 51, 58], clock: [199, 50, 58], balloons: [197, 43, 71], server_door: [301, 41, 142],
};
export const LAMP = [76.6, 25.4, 106.2];   // 백수아 자리 스탠드 전구

// ------------------------------------------------------------------ 작은 물건들 (원점 = 놓인 자리)
export const at = (k, x, z, ry, fn, y = 0) => k.at(x, y, z, { ry }, () => k.hold(slab(k.m.elements[14]), fn));   // 통째로 한 깊이를 따른다
export const mug = (k, x, z, c) => at(k, x, z, 0.4, () => { k.cyl(0, 0, 0, 1.5, 1.5, 3, 7, `${c}/plain`, { top: '#2b2022/flat' }); k.box(1.3, 0.8, -0.4, 1.1, 1.5, 0.8, `${c}/flat`); });
export const coffee = (k, x, z, o = {}) => at(k, x, z, o.ry || 0, () => { k.cyl(0, 0, 0, 1.2, 1.6, 4.6, 7, '#e2e4ea/plain', { top: '#2f3444/flat' }); k.cyl(0, 1.3, 0, 1.45, 1.62, 1.8, 7, '#7d6656/flat', { top: null }); if (o.straw) k.rod([0.3, 4.6, 0], [0.9, 7.2, 0.3], 0.25, '#4f8fd0/flat'); });
export const can = (k, x, z, c, y = 0) => k.cyl(x, y, z, 1.1, 1.1, 3.6, 7, `${c}/metal`, { top: '#c5ccda/flat' });
export const stack = (k, x, z, n, ry = 0, top = ART.doc) => { for (let i = 0; i < n; i++) at(k, x + Math.sin(i * 2.3) * 0.35, z + Math.cos(i * 1.7) * 0.3, ry + Math.sin(i * 1.9) * 0.07, () => k.box(-2.7, i * 0.75, -3.6, 5.4, 0.7, 7.2, { t: top, all: ART.paperSide })); };
export const sheet = (k, x, z, ry, art = ART.doc, w = 4.6, d = 6) => at(k, x, z, ry, () => k.quad([-w / 2, 0.12, d / 2], [w / 2, 0.12, d / 2], [w / 2, 0.12, -d / 2], [-w / 2, 0.12, -d / 2], k.atlas.mat(art, w, d, 't')));
export const postit = (k, x, y, z, c, s = 2) => k.box(x, y, z, s, s, 0.18, `${c}/flat`);
export const monitor = (k, x, z, ry, scr, o = {}) => at(k, x, z, ry, () => {
  const w = o.w || 13.2; const h = o.h || 8.4; const y = o.y ?? 3;
  k.box(-2.6, 0, -1.6, 5.2, 0.5, 3, M.black); k.box(-0.6, 0.5, -1.3, 1.2, y + 2, 0.7, M.dsteel);
  k.box(-w / 2, y, -0.6, w, h, 1, { f: scr, b: ART.monitorBack, all: M.ink }, { glow: { f: scr === ART.SCREEN.off ? 0.22 : 0.95 } });
});
export const desktop = (k, kx = 0, dev = false) => at(k, 0, 3, 0, () => { k.box(kx - 5, 0, -1.8, 10, 0.6, 3.6, { t: dev ? ART.keyboardDev : ART.keyboard, all: dev ? M.ink : M.white }); k.box(kx + 6.4, 0, -1.4, 1.7, 0.8, 2.6, dev ? M.ink : M.white); });
export const binders = (k, x, z, w, h, key, cols, ry = 0) => at(k, x, z, ry, () => k.box(-w / 2, 0, -3, w, h, 5.4, { f: ART.books(key, cols), b: ART.books(`${key}b`, cols), t: ART.paperSide, all: `${cols[0]}/plain` }));
export const cactus = (k, x, z) => at(k, x, z, 0, () => { k.cyl(0, 0, 0, 1.3, 1.7, 2.2, 7, '#d6dae4/plain', { top: M.soil }); k.ball(0, 3.5, 0, 1.4, 1.9, 1.4, '#5f9a72', { seg: 7, rows: 5 }); k.box(-0.4, 5.1, -0.4, 0.9, 0.7, 0.9, '#e9a6bd/flat'); });

/** 사무 의자. 원점이 좌판 가운데, 등받이는 +z. o.coat: 걸쳐 둔 외투 */
export function chair(k, x, z, ry, o = {}) {
  const c = o.color || M.seat;
  const back = slab(z + 4 * Math.cos(ry));   // 좌판과 등받이가 따로 밀려야 의자에도 앞뒤가 생긴다
  k.at(x, 0, z, { ry }, () => {
    k.hold(slab(z), () => {
    for (let i = 0; i < 5; i++) k.at(0, 0, 0, { ry: (i * Math.PI * 2) / 5 }, () => { k.box(0, 0.9, -0.5, 4.8, 0.9, 1, M.dsteel); k.box(4, 0, -0.6, 1.2, 1.2, 1.2, M.ink); });
    k.cyl(0, 1.6, 0, 0.7, 0.7, 5, 6, M.steel);
    k.box(-4.8, 6.5, -4.4, 9.6, 1.7, 8.6, c);
    for (const s of [-1, 1]) { k.box(s * 5.4 - 0.5, 10.4, -2.4, 1, 0.8, 5.6, M.ink); k.box(s * 5.4 - 0.4, 7, 0.2, 0.8, 3.6, 1, M.dsteel); }
    });
    k.hold(back, () => {
    k.box(-0.8, 7.4, 3.8, 1.6, 4, 0.9, M.dsteel);
    k.at(0, 9.8, 3.6, { rx: 0.1 }, () => k.box(-4.5, 0, 0, 9, 9.8, 1.3, c));
    if (o.pillow) k.box(-3.4, 11, 2, 6.8, 5, 1.8, `${o.pillow}/cloth`);
    if (o.coat) {
      const t = o.tone;
      k.at(0, 8.4, 3.5, { rx: 0.1 }, () => {
        k.box(-5.4, 0, 1, 10.8, 12.4, 2, { f: o.coat, all: `${t}/cloth` });
        k.box(-3, 12, -0.6, 6, 1.6, 3.2, `${t}/cloth`);
        for (const s of [-1, 1]) k.at(s * 5.3, 11.6, 1.9, { rz: s * 0.13 }, () => k.box(-1.1, -9.8, -1, 2.2, 9.8, 2, `${t}/cloth`));
        if (o.scarf) { k.box(-3.4, 11.2, 2.4, 2.3, 2, 1.2, `${o.scarf}/weave`); k.box(-3, 3.2, 3, 2, 8.4, 0.7, `${o.scarf}/weave`); }
      });
    }
    });
  });
}

/** 책상 한 자리 32×18.5. +z 가 앉는 쪽. fn 안의 y=0 은 책상 윗면 */
export function station(k, cx, cz, flip, fn) {
  k.at(cx, 0, cz, { ry: flip ? Math.PI : 0 }, () => {
    k.box(-15.6, 11.9, -9, 31.2, 1.2, 18, { t: M.oak, all: M.oakEdge });
    for (const x of [-15.2, 14]) for (const z of [-8.4, 7.4]) k.box(x, 0, z, 1.2, 11.9, 1.2, M.steel);
    k.box(8, 0, -6.8, 5.8, 10.2, 13.6, { f: ART.drawers(3, '#a3abbf', 'ped'), all: '#8a92a8/plain' });
    k.at(0, DESK, 0, fn);
  });
}
/** 깜빡이는 것은 'blink:종류번호' 부품으로 따로 만든다 → 깜빡이는 박자는 alive.js */
export const blink = (k, kind, fn) => k.part(`blink:${kind}${[...k.parts.keys()].filter((n) => n.startsWith(`blink:${kind}`)).length}`, fn);
export const tower = (k, x, z) => { k.box(x, 0, z, 3.6, 8.6, 9, M.ink); blink(k, 'disk', () => k.box(x + 1.4, 6.6, z + 9, 0.8, 0.8, 0.1, '#7fb8ff/flat', { glow: 1.6 })); };

// ================================================================== 방 껍데기
function shell(k) {
  k.part('shell', () => {
    k.box(-4, -9, 53, 328, 9, 130, { f: ART.slab, l: ART.slab, r: ART.slab, t: null, b: null });
    k.quad([-4, -0.05, 183], [324, -0.05, 183], [324, -0.05, 53], [-4, -0.05, 53], null, '#343c58');   // 줄마다 밀릴 때 벽과의 틈으로 어둠이 새지 않게 받친다
    k.floor(0, 57, 320, 180, 0.01, k.atlas.face(ART.carpet, 320, 123, 't'));
    k.box(-4, -0.4, 180, 328, 0.8, 3, '#6b748e/metal');
    k.floor(9, 163, 59, 179.4, 0.08, k.atlas.face(ART.rug, 50, 16.4, 't'));
    k.floor(211, 57, 320, 91.4, 0.1, k.atlas.face(ART.plank, 109, 34.4, 't'));
    // 뒷벽: 창 두 개를 뚫은 조각들
    const seg = (x, y, w, h) => k.box(x, y, 53, w, h, 4, { f: ART.wall(y, h), t: y + h >= WALL ? CUT : '#727a96/plain', l: '#6d7590/plain', r: '#6d7590/plain', b: null }, { under: y > 0 });
    seg(-4, 0, 328, 12); seg(-4, 52, 328, WALL - 52); seg(-4, 12, 8, 40); seg(125, 12, 91, 40); seg(316, 12, 8, 40);
    k.box(0, 0, 57, 209.6, 3, 0.7, '#4c546d/plain'); k.box(211, 0, 57, 109, 3, 0.7, '#4c546d/plain');
    k.box(1, 10.6, 56.4, 127, 1.5, 3.2, M.white); k.box(213, 10.6, 56.4, 106, 1.5, 2.6, M.white);
    for (const [x0, x1, n] of [[4, 125, 4], [216, 316, 3]]) {
      for (let i = 0; i <= n; i++) k.box(x0 + ((x1 - x0 - 1.8) * i) / n, 12, 54.4, 1.8, 40, 2, M.frame);
      for (const y of [12, 50.4]) k.box(x0, y, 54.4, x1 - x0, 1.6, 2, M.frame);
    }
    // 이사실 블라인드: 반쯤 내려와 있고 한 줄이 비뚤다
    k.box(216.5, 50, 55.2, 99, 2, 2.4, M.trim);
    for (let i = 0; i < 10; i++) k.at(266, 48.4 - i * 2, 56.4, { rz: i === 7 ? 0.022 : 0, rx: 0.5 }, () => k.box(-49, 0, -0.9, 98, 0.4, 1.8, '#a7b0c6/flat'));
    k.box(217, 28.6, 55.8, 98, 1, 1.4, M.trim);
    // 창턱의 물건, 콘센트, 온도 조절기
    at(k, 16, 58, 0, () => cactus(k, 0, 0), 12.1); at(k, 24, 58, 0, () => { k.cyl(0, 0, 0, 1.5, 1.9, 3, 7, M.pot, { top: M.soil }); for (let i = 0; i < 6; i++) k.at(0, 2.6, 0, { ry: i * 1.05, rx: 0.6 }, () => k.box(-0.5, 0, 0, 1, 5, 0.4, '#5d9371/flat')); }, 12.1);
    at(k, 101, 58, 0, () => binders(k, 0, 0.6, 15, 7.4, 'sill', ['#5a6fa0', '#7c86a6', '#3f4c74', '#aab4cc']), 12.1);
    k.box(208.6, 33, 57, 5, 6.4, 0.8, { f: '#d6dbe6/plain', all: M.white }); k.box(209.6, 36, 57.8, 3, 2, 0.1, ART.lcd, { glow: 0.5 });
    k.box(208.8, 27.6, 57, 4.6, 4, 0.3, '#efe3a4/flat');
    for (const x of [131, 176]) k.box(x, 6, 57, 3.4, 3, 0.4, M.white);
    // 상장 축하 가랜드
    const flags = ['#d9b964', '#dfe4ef', '#4a68a8'];
    for (let i = 0; i < 15; i++) { const t = (i + 0.5) / 15; const x = 129 + t * 78; const y = 56 - 5 * 4 * t * (1 - t) * 0.6; k.poly([[x - 2.3, y, 57.5], [x, y - 4.2, 57.5], [x + 2.3, y, 57.5]], [[0, 0], [0, 0], [0, 0]], null, flags[i % 3]); k.box(x - 2.6, y, 57.3, 5.2, 0.4, 0.3, '#c6cddc/flat'); }
  });
  // 창밖 도시는 이 네모 안에서만 보인다 (스텐실)
  k.part('mask', () => { for (const [x0, x1] of [[4, 125], [216, 316]]) k.quad([x0, 12, 55], [x1, 12, 55], [x1, 52, 55], [x0, 52, 55]); });
  // 옆벽: 앞으로 올수록 비스듬히 잘려 있다
  const Z0 = 53; const Z1 = 183; const ZC = 100; const LOW = 7;
  const shape = [[Z1, 0], [Z0, 0], [Z0, WALL], [ZC, WALL], [Z1, LOW]]; const uv = shape.map(([z, y]) => [(Z1 - z) / (Z1 - Z0), y / WALL]);
  k.part('wallL', () => {
    k.poly(shape.map(([z, y]) => [0, y, z]), uv, k.atlas.face(ART.wall(0, WALL, '#80879f'), 130, WALL, 'r'), null, 0.07);
    k.quad([-4, WALL, ZC], [0, WALL, ZC], [0, WALL, Z0], [-4, WALL, Z0], null, '#141826'); k.quad([-4, LOW, Z1], [0, LOW, Z1], [0, WALL, ZC], [-4, WALL, ZC], null, '#141826'); k.quad([-4, -9, Z1], [0, -9, Z1], [0, LOW, Z1], [-4, LOW, Z1], null, '#20263a');
    k.quad([-4, 0, 53], [-4, 0, 183], [-4, 3.4, 183], [-4, 3.4, 53], null, '#39425f');
    k.box(0, 0, 57, 0.7, 3, 123, { l: null, all: '#4c546d/plain' });
    // 게시판, 포스터, 옷걸이에 남은 우산
    k.box(0, 20, 88, 0.8, 19, 26, { r: ART.cork, l: null, all: M.trim }, { glow: 0.1 }); k.box(0, 17, 120, 0.5, 18, 13, { r: ART.poster, l: null, all: M.white }, { glow: 0.12 });
    k.box(0, 24, 137, 1, 1.4, 12, M.oakEdge); for (const z of [139, 143, 147]) k.box(1, 22.8, z, 1.6, 0.8, 0.8, M.dsteel); k.rod([1.8, 22.6, 143.4], [2.2, 9, 144.2], 0.8, '#33456f/cloth');
  });
  k.part('wallR', () => {
    k.poly([...shape].reverse().map(([z, y]) => [320, y, z]), uv.map(([u, v]) => [1 - u, v]).reverse(), k.atlas.face(ART.wall(0, WALL, '#80879f'), 130, WALL, 'l'), null, 0.07);
    k.quad([320, WALL, ZC], [324, WALL, ZC], [324, WALL, Z0], [320, WALL, Z0], null, '#141826'); k.quad([320, LOW, Z1], [324, LOW, Z1], [324, WALL, ZC], [320, WALL, ZC], null, '#141826'); k.quad([320, -9, Z1], [324, -9, Z1], [324, LOW, Z1], [320, LOW, Z1], null, '#20263a');
    k.quad([324, 0, 183], [324, 0, 53], [324, 3.4, 53], [324, 3.4, 183], null, '#39425f');
    k.box(319.3, 0, 57, 0.7, 3, 123, { r: null, all: '#4c546d/plain' });
    k.box(319, 24, 66, 1, 13, 10, { l: ART.photo, r: null, all: M.dsteel }, { glow: 0.12 });
  });
  // 소화기는 벽이 낮아져도 그대로 서 있게 바닥에 세운다
  k.part('room', () => { k.box(317, 0, 156, 2.4, 6.6, 3.2, '#b23a44/plain'); k.box(317.6, 6.6, 157, 1.2, 1.8, 1.2, M.dsteel); });
  // 카메라 쪽이라 걷어 낸 옆벽의 밑동
  k.part('stubL', () => k.box(-4, 0, 53, 4, 3.4, 130, { t: CUT, all: '#3a4260/plain' }));
  k.part('stubR', () => k.box(320, 0, 53, 4, 3.4, 130, { t: CUT, all: '#3a4260/plain' }));
  // 천장은 안 보이지만 달빛은 막는다 → 창 모양 빛만 들어온다
  // 이사실 천장 등이 새어 나갈 구멍만 뚫린 천장 (이것도 그림자 전용)
  k.part('lid', () => { for (const [x, z, w, d] of [[-60, 0, 274, 300], [316, 0, 100, 300], [214, 0, 102, 60], [214, 90, 102, 210]]) k.box(x, WALL, z, w, 1, d, '#000000/flat', { under: true }); });
  k.part('ceiling', () => k.box(-4, WALL, 53, 328, 1, 130, '#000000/flat', { under: true }));
}

// ================================================================== 재무이사 자리 (사건 현장)
function cfo(k) {
  const front = 91.2; const top = 42.6;
  k.part('room', () => {
    for (const [x, w] of [[210, 44], [270.6, 49.4]]) k.box(x, 0, front, w, 1.6, 1.6, M.rail);
    k.box(209.6, top, front - 0.3, 110.4, 1.8, 2.2, M.rail);
    for (const x of [209.6, 231.4, 252.8, 270.6, 295, 318.6]) k.box(x, 0, front, 1.4, top, 1.6, M.rail);
    k.box(209.6, 0, 57, 1.6, 1.6, 34, M.rail); k.box(209.4, top, 57, 2, 1.8, 34, M.rail); k.box(209.6, 0, 74, 1.4, top, 1.4, M.rail);
    // 오른쪽으로 밀어 둔 유리 미닫이문. 안쪽으로 튀어나온 게 없어야 어느 각도에서도 책상 위가 안 가려진다
    for (const x of [272, 289]) k.box(x, 0.4, 89.4, 0.9, 40, 0.9, M.rail); for (const y of [0.4, 39.6]) k.box(272, y, 89.4, 17.9, 1, 0.9, M.rail); k.box(287.4, 17, 90.4, 0.8, 6, 0.6, M.trim);
    // 임원 책상
    k.box(238, 12.4, 59.6, 57, 1.6, 15, { t: M.walnutTop, all: M.walnut }); k.box(239, 0, 60.6, 11, 12.4, 13, { f: ART.drawers(3, '#503d38', 'exec'), all: M.walnut }); k.box(283, 0, 60.6, 11, 12.4, 13, { f: ART.drawers(3, '#503d38', 'exec'), all: M.walnut }); k.box(250, 3, 61.4, 33, 9.4, 1.2, M.walnut);
    k.at(0, 14, 0, () => {
      k.box(252, 0, 61, 22, 0.25, 11.5, '#2c3348/leather'); k.box(252.8, 0.25, 61.4, 9, 0.9, 6.2, { t: '#7c869f/metal', all: M.dsteel });          // 가죽 깔개, 닫힌 노트북
      stack(k, 243.5, 66.5, 3, 0.12); sheet(k, 248.6, 70, -0.5); sheet(k, 277.5, 70.4, 0.35, ART.approval);
      at(k, 291, 64, -0.3, () => { k.box(-2.4, 0, -0.5, 4.8, 4.6, 0.8, { f: ART.photo, all: M.trim }); }); k.cyl(247.4, 0, 62.6, 1.2, 1.2, 3, 7, M.dsteel, { top: M.ink }); k.rod([247.2, 3, 62.6], [246.4, 5.6, 62.2], 0.25, '#c7cedd/flat');
    });
    // 넘어진 의자
    k.hold(70, () => k.at(305.5, 4.8, 69, { ry: 0.5, rz: 1.5 }, () => { k.box(-4.8, -1, -4.4, 9.6, 1.8, 8.8, '#333d5a/leather'); k.box(-4.6, 1, 3.4, 9.2, 11, 1.6, '#333d5a/leather'); k.rod([0, -1, 0], [0, -6, 0], 0.7, M.steel); for (let i = 0; i < 5; i++) k.rod([0, -6, 0], [Math.cos(i * 1.257) * 4.6, -6.4, Math.sin(i * 1.257) * 4.6], 0.5, M.dsteel); }));
    // 바닥: 흩어진 서류, 엎질러진 커피잔, 감식 가방
    sheet(k, 243, 84.4, 0.6, ART.approval); sheet(k, 286.6, 80, -0.35); sheet(k, 294, 78, 0.9, ART.approval); sheet(k, 300.6, 77.4, 0.2);
    k.hold(84, () => { k.at(279, 1.3, 84.5, { rz: 1.57, ry: 0.4 }, () => mug(k, 0, 0, '#dfe3ec'));
    k.poly([[276.6, 0.16, 86.4], [279.4, 0.16, 87.6], [281.6, 0.16, 85.6], [280, 0.16, 83.6], [277.2, 0.16, 84.2]], [[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]], null, '#3b2c2b'); });
    k.box(287, 0.1, 83, 14, 3.4, 7, { t: ART.caseTop, all: M.alu }); k.at(301, 3.5, 86.5, { rz: -0.5 }, () => k.box(0, 0, -3.5, 1, 6, 7, { l: '#39415a/plain', all: M.alu }));
    // 책장: 트로피가 있던 칸만 비어 있다
    k.box(309, 0, 80, 10, 1.4, 10, M.walnut); for (const y of [9, 17.5]) k.box(309, y, 80, 10, 1.2, 10, M.walnutTop); k.box(309, 0, 80, 1, 18, 10, M.walnut); k.box(309, 0, 80, 10, 18, 0.8, M.walnut);
    at(k, 314.6, 85.4, 0, () => binders(k, 0, 0, 7.6, 7, 'cfo', ['#3f4c74', '#8b93aa', '#5b2f3b']), 1.4);
    // 폴리스 라인
    tape(k, [211, 27.8, 93.2], [253.4, 27, 93.2], 0.9, 3.4, ART.tape);
    const th = 11 / k.atlas.density.f[1]; const words = th < 9;   // 글자 점이 다 들어갈 만큼 넓을 때만 글씨를 넣는다 (뭉개진 글씨는 안 쓴다)
    if (words) tape(k, [271.4, 24.4, 93.2], [319, 25, 93.2], 0.7, th, ART.tapeText); else tape(k, [271.4, 26.8, 93.2], [319, 28, 93.2], 1.4, 3.4, ART.tape);
    tape(k, [253.6, 37, 93], [271, 14, 93], 0.5, 2.2, ART.tape); tape(k, [253.6, 6, 93.2], [271, 32, 93.2], 0.7, 2.2, ART.tape);
    sign(k, 232, null, 92, '재무이사실', { bg: '#dbe3f2', fg: '#1b2338', glow: 0.2, on: top + 1.8 });
  });
  k.part('glass', () => {
    const G = (x, w, Z) => k.quad([x, 1.6, Z], [x + w, 1.6, Z], [x + w, top, Z], [x, top, Z], k.atlas.face(ART.glass, w, top - 1.6, 'f'));
    G(211, 20.4, 92); G(232.8, 20, 92); G(272, 23, 92); G(272.9, 16.1, 89.8); G(296.4, 22.2, 92);
    for (const [z, d] of [[58.6, 15.4], [75.4, 15.8]]) k.quad([210.4, 1.6, z], [210.4, 1.6, z + d], [210.4, top, z + d], [210.4, top, z], k.atlas.face(ART.glass, d, top - 1.6, 'l'));
    for (const [x0, x1] of [[4, 125], [216, 316]]) { const n = x0 < 9 ? 4 : 3; const w = (x1 - x0) / n; for (let i = 0; i < n; i++) k.quad([x0 + i * w, 12, 55.6], [x0 + i * w + w, 12, 55.6], [x0 + i * w + w, 52, 55.6], [x0 + i * w, 52, 55.6], k.atlas.face(ART.windowGlass, w, 40, 'f')); }
  });
  // ---- 시신: 흰 덮개 + 구두
  k.part('spot:body', () => k.hold(70, () => {
    const K = [[0, 0.1, 0.1], [0.05, 0.34, 2.4], [0.12, 0.42, 3.7], [0.2, 0.34, 2.4], [0.28, 0.74, 4.3], [0.46, 0.68, 4], [0.62, 0.6, 3.2], [0.8, 0.5, 2.6], [0.94, 0.46, 2.9], [1, 0.3, 0.4]];
    const pick = (u, i) => { let j = 1; while (j < K.length - 1 && K[j][0] < u) j++; const t = (u - K[j - 1][0]) / (K[j][0] - K[j - 1][0]); return K[j - 1][i] + (K[j][i] - K[j - 1][i]) * t; };
    const f = (u, v) => {
      const c = (v - 0.5) * 2; const edge = Math.min(1, pick(u, 1) + 0.17 + 0.05 * Math.sin(u * 17) + 0.04 * Math.sin(u * 41)); const cc = c * edge;
      const q = Math.max(0, 1 - (cc / pick(u, 1)) ** 2); const fold = 0.22 + 0.32 * Math.abs(Math.sin(u * 21 + c * 3)) * (1 - q * 0.6);
      return [213.2 + u * 23.4 + 0.5 * Math.sin(v * 13), Math.abs(c) > 0.99 ? 0.16 : Math.max(fold, pick(u, 2) * Math.sqrt(q) + fold * 0.6), 69.4 + cc * 6.6];
    };
    k.cloth(26, 14, f, (u, v) => (u < 0.17 && u > 0.03 && v > 0.42 && v < 0.74 ? '#8a4f59' : ['#8f9bb8', '#b4bfd6', '#d2daea', '#dfe5f1'][Math.min(3, Math.abs(Math.sin(u * 21 + (v - 0.5) * 6)) * 4 | 0)]));
    for (const z of [67.4, 71.2]) { k.box(235.4, 0.1, z - 1.1, 3.2, 1.4, 2.2, { r: '#a9a3a6/flat', all: '#4c4250/leather' }); k.box(235.4, 1.5, z - 0.9, 1.6, 1.4, 1.8, '#4c4250/leather'); }
    k.poly([[212.4, 0.18, 73.4], [214.8, 0.18, 77], [219, 0.18, 77.4], [220.6, 0.18, 75], [217, 0.18, 72]], [[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]], null, '#4a1824');
  }));
  k.part('spot:phone', () => at(k, 268, 65, 0.25, () => { k.box(-1.5, 0, -2.9, 3, 0.7, 5.8, { t: '#1c2233/plain', all: '#4a546e/flat' }); k.box(-1.1, 0.7, -2.5, 1.2, 0.3, 1.6, '#7f8cab/flat'); tent(k, -3.9, 0.6, 3); }, 14.3));
  k.part('spot:diary', () => at(k, 284, 66.5, -0.14, () => { k.box(-4, 0, -3.4, 8, 0.9, 6.8, { t: ART.diary, all: '#5e4038/leather' }); k.rod([1.4, 1.3, 2.4], [3.6, 1.3, -1.6], 0.35, '#c9d0de/flat'); tent(k, -6.6, 1.4, 4); }, 14));
  k.part('spot:trophy', () => {
    k.hold(80, () => { k.at(254, 1.5, 79.4, { ry: 0.55, rz: 1.5 }, () => { k.box(-1.9, -4.4, -1.9, 3.8, 1.6, 3.8, M.ink); k.box(-1.4, -2.8, -0.9, 2.8, 5.8, 1.8, '#c4def6/plain', { glow: 0.22 }); k.box(-1.4, 3, -0.9, 1.5, 1.6, 1.8, '#e6f3ff/flat', { glow: 0.35 }); });
    for (const [x, z] of [[249.4, 81.8], [251, 84.4], [247.8, 79.6]]) k.at(x, 0.1, z, { ry: x }, () => k.box(-0.6, 0, -0.4, 1.2, 0.6, 0.9, '#d8ecff/flat', { glow: 0.4 }));
    k.poly([[250, 0.17, 78], [251.6, 0.17, 79.8], [253.4, 0.17, 78.4], [252, 0.17, 77]], [[0, 0], [0, 0], [0, 0], [0, 0]], null, '#4a1824'); });
    tent(k, 246.4, 85.4, 2);
  });
  k.part('room', () => tent(k, 232.6, 79.2, 1));
}
/** 증거 번호판 */
export function tent(k, x, z, n) { at(k, x, z, 0, () => { const w = 4; const h = 4.6; const R = k.atlas.face(ART.marker(n), w, h, 'f'); k.quad([-w / 2, 0, 1.3], [w / 2, 0, 1.3], [w / 2, h, 0], [-w / 2, h, 0], R, null, 0.12); k.quad([w / 2, 0, -1.3], [-w / 2, 0, -1.3], [-w / 2, h, 0], [w / 2, h, 0], R, null, 0.12); }); }
/** 두 점 사이에 늘어진 테이프 */
export function tape(k, a, b, sag, h, art) {
  const n = 8; const L = Math.hypot(b[0] - a[0], b[2] - a[2]); const R = k.atlas.face(art, L, h, 'f');
  const p = (t, d) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t) - d, a[2] + (b[2] - a[2]) * t];
  for (let i = 0; i < n; i++) k.quad(p(i / n, h), p((i + 1) / n, h), p((i + 1) / n, 0), p(i / n, 0), { ...R, u0: R.u0 + ((R.u1 - R.u0) * i) / n, u1: R.u0 + ((R.u1 - R.u0) * (i + 1)) / n }, null, 0.22, true);
}
/** 글씨 간판: 글자의 점 하나가 화면 픽셀 하나가 되는 크기로 만든다 */
export function sign(k, cx, cy, z, str, o = {}) {
  const p = ART.plate(str, o); const [fx, fy] = k.atlas.density.f; const W = p.w / fx; const H = p.h / fy; if (o.on !== undefined) cy = o.on + H / 2;   // on: 이 높이 위에 세운다
  k.box(cx - W / 2, cy - H / 2, z, W, H, 0.8, { f: p.paint, all: '#8b94aa/flat' }, { glow: { f: o.glow || 0 }, snap: true }); k.signs.push({ at: [cx, cy - H / 2, z], half: p.w / 2, h: p.h });
}

// ================================================================== 책상 섬 (여덟 자리)
function island(k) {
  const X = [68, 100, 132, 164]; const BACK = 88.4; const FRONT = 107.8;
  k.part('desks', () => {
    // 가운데 칸막이와 자리 사이 칸막이
    k.box(52, 0, 97.6, 128, 18.4, 1, M.fabric); k.box(51.6, 18.4, 97.4, 128.8, 0.8, 1.4, M.trim);
    for (const x of [51.6, 83.6, 115.6, 147.6, 179.6]) for (const z of [80, 98.6]) { k.box(x, 0, z, 0.8, 17, 15, M.fabric); k.box(x - 0.1, 17, z, 1, 0.8, 15, M.trim); }
    // ---- 앞줄 2: 각 잡힌 과장님. 모든 게 줄이 맞는다
    station(k, X[1], FRONT, false, () => {
      monitor(k, -7, -4.6, 0.1, ART.SCREEN.chart); monitor(k, 7, -4.6, -0.1, ART.SCREEN.lock); desktop(k);
      k.box(-14.6, 0, -1, 4, 0.5, 5.6, M.white); k.box(-14.6, 1.6, -1, 4, 0.5, 5.6, { t: ART.doc, all: M.white }); for (const [x, z] of [[-14.6, -1], [-11, -1], [-14.6, 4.2], [-11, 4.2]]) k.box(x, 0, z, 0.4, 2, 0.4, M.steel);
      k.cyl(-12.6, 0, -4, 1.2, 1.2, 3, 7, M.black, { top: M.ink }); for (const [i, c] of ['#d8434d', '#3d6cc0', '#dfe4ee'].entries()) k.box(-13.2 + i * 0.6, 2.4, -4.2, 0.4, 2.8, 0.4, `${c}/flat`);
      k.box(10.4, 0, 1.4, 4, 0.4, 4, '#5b6684/flat'); at(k, 12.4, 3.4, 0, () => mug(k, 0, 0, '#dfe3ec'), 0.4);
      at(k, 12.6, -2.4, -0.25, () => k.box(-2, 0, -0.4, 4, 4, 0.7, { f: ART.photo, all: M.trim }));
    });
    chair(k, X[1], 119, 0, { color: M.seat2, pillow: '#8fa4c8' });
    // ---- 앞줄 3: 개발자. 세로 모니터, 캔 탑, 헤드폰, 엉킨 선
    station(k, X[2], FRONT, false, () => {
      monitor(k, -10, -4.4, 0.16, ART.SCREEN.mail, { w: 8, h: 12.6, y: 2 }); monitor(k, 4, -5, -0.05, ART.SCREEN.code, { w: 18.6, h: 9 }); desktop(k, 0, true);
      const c = ['#3f7fc8', '#4aa07c', '#3f7fc8']; for (const [x, z, y, i] of [[-14, 3, 0, 0], [-11.5, 3, 0, 1], [-14, 5.6, 0, 2], [-11.5, 5.6, 0, 0], [-12.7, 4.2, 3.6, 1]]) can(k, x, z, c[i], y);
      k.at(13.2, 11.4, -4.2, { rx: 0.1 }, () => { k.box(-0.5, 0, -2.4, 1, 0.8, 4.8, '#cf5a62/flat'); k.box(-0.6, -3.4, 1.8, 1.4, 3.6, 1.4, M.ink); k.box(-0.6, -3.4, -3, 1.4, 3.6, 1.4, M.ink); });
      coffee(k, 12.8, 4.4, { straw: true }); at(k, 11, 0.4, 0.5, () => { k.box(-1, 0, -0.6, 2, 2, 1.2, '#aab6cf/plain'); k.box(-0.8, 2, -0.6, 1.6, 1.4, 1.2, '#cfd8e8/plain'); k.box(-0.5, 2.5, 0.6, 0.4, 0.4, 0.1, '#7fd4ff/flat', { glow: 1.5 }); k.box(0.2, 2.5, 0.6, 0.4, 0.4, 0.1, '#7fd4ff/flat', { glow: 1.5 }); });
      k.rod([-5, 0.3, -2], [2, 0.3, -7.6], 0.28, M.ink); k.rod([-3, 0.3, -7], [9, 0.3, -2.4], 0.28, '#4d7fc0/flat'); sheet(k, -6, 6.4, 0.7);
    });
    tower(k, 119, 100); chair(k, X[2] + 2, 120, -0.42, { coat: ART.COAT.hoodie, tone: '#5a6586' });
    // ---- 앞줄 4: 주인 없는 자리. 상장 파티 준비물만 쌓여 있다
    station(k, X[3], FRONT, false, () => {
      monitor(k, -6.4, -5, 0.08, ART.SCREEN.off); monitor(k, 7.4, -5.4, -0.2, ART.SCREEN.off);
      at(k, 7.6, 2.2, -0.2, () => { k.box(-5, 0, -3.6, 10, 5.6, 7.2, { f: ART.boxFace, t: '#6e5b4c/plain', all: '#a08059/card' }); k.at(-5, 5.6, 0, { rz: 0.7 }, () => k.box(-3, 0, -3.6, 3, 0.3, 7.2, '#b79570/card')); k.at(5, 5.6, 0, { rz: -0.6 }, () => k.box(0, 0, -3.6, 3, 0.3, 7.2, '#b79570/card')); for (const [x, z, c] of [[-2.6, -1, '#dfe4ee'], [0.4, 1, '#4a68a8'], [2.8, -1.4, '#d9b964']]) k.rod([x, 2, z], [x * 1.3, 10, z - 0.6], 0.8, `${c}/plain`); });
      stack(k, -11.4, 1.6, 5, 0.05, ART.boxTop); k.cyl(-4.6, 0, 3, 2.1, 0.1, 5.2, 8, '#d9b964/plain'); k.cyl(-1, 0, 5, 1.9, 0.1, 4.6, 8, '#4a68a8/plain');
    });
    chair(k, X[3] + 3, 119.6, 0.55, {});
    // ---- 뒷줄: 창을 보고 일하는 자리라 모니터 뒷면이 보인다
    station(k, X[0], BACK, true, () => { monitor(k, 0, -4.6, 0, ART.SCREEN.mail); desktop(k); binders(k, -11, -2, 8, 9.4, 'boss', ['#45557f', '#7c86a6', '#2f3a5c']); binders(k, 11.4, -1, 7, 8.6, 'boss2', ['#8b93aa', '#54628c', '#5b2f3b']); stack(k, 10.6, 5, 4, 0.2); });
    chair(k, X[0], 77.2, Math.PI, { color: M.seat2, coat: ART.COAT.suit, tone: '#4d556e' });
    station(k, X[1], BACK, true, () => { monitor(k, -7, -4.6, 0.1, ART.SCREEN.off); monitor(k, 7, -4.6, -0.1, ART.SCREEN.off); desktop(k); at(k, -12.6, 0, 0, () => { k.cyl(0, 0, 0, 1.3, 1, 4.6, 7, '#d3dcef/plain'); for (const [i, c] of ['#e9a6bd', '#efe3a4', '#e9a6bd', '#dfe4ee'].entries()) { const a = i * 1.6; k.rod([0, 4.4, 0], [Math.cos(a) * 1.8, 8.6 + (i % 2), Math.sin(a) * 1.5], 0.25, '#5d9371/flat'); k.ball(Math.cos(a) * 1.8, 9.4 + (i % 2), Math.sin(a) * 1.5, 1.2, 1.4, 1.2, c, { seg: 6, rows: 4 }); } }); });
    chair(k, X[1], 76.6, Math.PI + 0.25, {});
    station(k, X[2], BACK, true, () => { at(k, 0, -1, 0, () => { k.box(-5.6, 0, -1, 11.2, 0.6, 7, M.white); k.at(0, 0.6, -1, { rx: -0.3 }, () => k.box(-5.6, 0, -0.4, 11.2, 7.4, 0.5, { f: ART.SCREEN.sheet, b: '#8d96ac/metal', all: M.dsteel }, { glow: { f: 1.1 } })); }); binders(k, 10.6, -2.6, 8.4, 7.6, 'intern', ['#5e8f6e', '#d7dce7', '#6f93c4', '#b9606c']); coffee(k, -9.6, 1); });
    chair(k, X[2], 77.4, Math.PI - 0.1, { coat: ART.COAT.parka, tone: '#4e6f86' });
    station(k, X[3], BACK, true, () => { monitor(k, -3, -4.6, 0.05, ART.SCREEN.off, { w: 16, h: 9.4 }); desktop(k, -2); for (const [x, z] of [[8.6, -5], [11.4, -4], [9.8, -1.4], [13, -0.6]]) coffee(k, x, z); k.ball(6, 0.9, 5, 1, 0.9, 1, '#d7dce7', { seg: 5, rows: 4, flat: true }); k.ball(9, 0.8, 6, 0.9, 0.8, 0.9, '#c9cfdc', { seg: 5, rows: 4, flat: true }); });
    chair(k, X[3], 76.4, Math.PI - 0.3, { pillow: '#7f8fb5' });
    // 칸막이에 붙은 것들
    for (const [x, y, c] of [[88, 13.6, '#efe3a4'], [90.6, 14.2, '#a9d8b6'], [109, 13.8, '#e9b9c8'], [139, 14, '#efe3a4'], [142, 13.2, '#a8c8ee'], [153, 14, '#dfe4ee']]) postit(k, x, y, 98.6, c, 2.2);
  });
  // ---- 앞줄 1: 백수아 대리. 스탠드 하나가 밤새 켜져 있다
  k.part('spot:sua_desk', () => {
    station(k, X[0], FRONT, false, () => {
      monitor(k, -8.6, -4.4, 0.12, ART.SCREEN.sheet, { w: 12 }); monitor(k, 3.8, -4.8, -0.06, ART.SCREEN.chat, { w: 12 }); desktop(k, -2.6);
      [[-15, 9.8, '#f0d873'], [-13.2, 11, '#f0a5bb'], [-2.6, 10.6, '#f0d873'], [-0.4, 11.2, '#8fd6a2'], [9.4, 9.6, '#f0d873'], [9.5, 6.8, '#9cc4f2']].forEach(([x, y, c]) => postit(k, x, y, -3.4, c, 2.1));
      stack(k, -12.4, 3.4, 6, 0.06, ART.approval); at(k, -6.6, 6.4, 0.2, () => { k.box(-1.3, 0, -1.1, 2.6, 0.7, 2.2, { t: '#c5323e/flat', all: M.ink }); k.box(1.9, 0, -0.6, 1.1, 3, 1.1, '#6b4a3e/plain'); });
      at(k, 12, 5.6, 0, () => { k.cyl(0, 0, 0, 1.9, 2.5, 4, 9, ART.ramen, { top: '#e8b98a/flat' }); k.at(0.4, 4.1, -1.6, { rx: -0.9 }, () => k.box(-2, 0, 0, 4, 3.4, 0.25, '#e4e6ec/flat')); k.rod([-1.8, 4.6, 1.8], [2.8, 5.2, -0.4], 0.22, '#d7c29c/flat'); k.rod([-1.4, 4.6, 2.3], [3.2, 5.2, 0.2], 0.22, '#d7c29c/flat'); });
      sheet(k, 6, 6.6, -0.12, ART.coupon, 5.4, 3); cactus(k, 14.4, -1.4);
    });
    // 스탠드
    k.hold(104, () => { k.cyl(82, DESK, 102.6, 2.3, 2.1, 0.9, 9, M.black, { top: M.black }); k.rod([82, 13.8, 102.6], [83, 24.4, 101.8], 0.42, M.dsteel); k.rod([83, 24.4, 101.8], [77.6, 28.6, 105.4], 0.42, M.dsteel);
    k.at(LAMP[0], LAMP[1], LAMP[2], { rz: -0.22, rx: 0.14 }, () => { k.cyl(0, 0.5, 0, 4.1, 1.7, 3.8, 10, '#cfc6bb/plain', { top: '#a79f98/flat', glow: 0.1 }); k.cyl(0, 0, 0, 4.2, 4.1, 0.6, 10, '#ffcf96/flat', { top: null, glow: 1 }); k.cyl(0, -0.2, 0, 3.4, 3.4, 0.2, 9, '#ffe2b8/flat', { glow: 1.2 }); }); });
    chair(k, X[0] - 1, 119.4, 0.1, { coat: ART.COAT.wool, tone: '#c9b7a4', scarf: '#8b4a58' });
    for (const [x, r] of [[74.4, 0.2], [77.2, 0.5]]) k.at(x, 0, 120, { ry: r }, () => { k.box(-0.9, 0, -2, 1.8, 0.7, 4, '#3d57a0/plain'); k.box(-0.9, 0.7, -0.6, 1.8, 0.8, 1.4, '#dfe4ee/flat'); });     // 삼선 슬리퍼
  });
}

// ================================================================== 나머지 가구
function rest(k) {
  k.part('furniture', () => {
    // 복합기: 위에 두고 간 출력물
    k.box(6, 0, 60, 26, 17, 21, { f: ART.copier, t: '#c3cad8/plain', all: '#a4abbc/plain' }); k.box(7, 17, 60, 24, 3.4, 16, { t: '#8b94a9/plain', all: '#d3d8e3/plain' });
    k.hold(78, () => k.at(26.5, 17, 78, { rx: -0.5 }, () => { k.box(-4, 0, -2, 8, 1.2, 4, M.dsteel); k.box(-3.2, 1.2, -1.4, 5, 0.2, 2.6, ART.lcd, { glow: 0.9 }); blink(k, 'ready', () => k.box(2.6, 1.2, -1, 0.9, 0.3, 0.9, '#7fe0a4/flat', { glow: 1.4 })); }));
    at(k, 14, 67, 0.1, () => stack(k, 0, 0, 3, 0), 20.4); at(k, 24.6, 65.6, 0, () => coffee(k, 0, 0), 20.4);
    // 정수기
    k.box(36.4, 0, 60, 10, 18.6, 11, { f: '#cdd4e2/plain', all: '#b2bacb/plain' }); k.box(38.2, 9.6, 71, 6.4, 4.4, 0.4, '#262c3d/flat'); k.box(39, 11.6, 71.4, 1.6, 1.4, 1, '#d8434d/flat'); k.box(42.2, 11.6, 71.4, 1.6, 1.4, 1, '#3f86d8/flat');
    k.cyl(41.4, 18.6, 65.4, 2.6, 4.6, 2, 10, '#8fbfe6/plain', { top: null }); k.cyl(41.4, 20.6, 65.4, 4.6, 4.6, 8, 10, '#8fbfe6/metal', { top: '#b7dcf6/plain', glow: 0.06 }); k.cyl(41.4, 0, 78, 2.6, 3, 5.4, 9, M.dsteel, { top: M.ink });
    // 축하 화분 (풍선은 여기에 묶여 있다)
    k.cyl(197.5, 0, 69, 5.2, 6.6, 9.4, 10, M.pot, { top: M.soil }); leaves(k, 197.5, 9, 69, 11, 6.4, 13, 11);
    k.box(192.6, 3, 74.9, 9.8, 3.4, 0.5, '#e2b6c4/plain'); k.box(198.8, -0.2, 75.2, 2.2, 5.6, 0.4, '#e2b6c4/flat');
    // 소파: 담요와 베개, 여기서 눈 붙인 사람이 있다
    k.box(5, 0, 143, 56, 10.6, 5.6, { f: M.sofa, t: M.sofaL, all: M.sofaD }); k.box(9.6, 0, 148.6, 46.8, 6.6, 15.4, { f: ART.sofaFront, t: M.sofaL, all: M.sofaD }); for (const x of [5, 56.2]) k.box(x, 0, 145, 4.8, 8.6, 20, { t: M.sofaL, all: M.sofa });
    at(k, 17, 153, 0, () => k.at(0, 6.6, 0, { rz: -0.25, ry: 0.2 }, () => k.box(-5, 0, -4, 10, 2.6, 8, '#cfd6e4/cloth')));
    k.cloth(12, 8, (u, v) => { const x = 27 + u * 26; const z = 146 + v * 20; const drop = z > 163.6 ? (z - 163.6) * 2.6 : 0; return [x + Math.sin(v * 9) * 0.6, (z < 149 ? 10.8 : 7.2) + 0.5 * Math.abs(Math.sin(u * 14 + v * 5)) - drop, Math.min(z, 164.4)]; }, (u, v) => (((u * 6) | 0) + ((v * 5) | 0)) & 1 ? '#5f77a8' : '#7088b6');
    // 낮은 탁자
    k.box(17, 4.4, 167.6, 32, 1, 8, { t: M.oak, all: M.oakEdge }); for (const x of [18, 46.6]) for (const z of [168.4, 174]) k.box(x, 0, z, 1.2, 4.4, 1.2, M.steel);
    k.at(0, 5.4, 0, () => { sheet(k, 24, 171.6, 0.2, ART.poster, 5, 6); sheet(k, 28, 172, -0.35, ART.doc, 5, 6); coffee(k, 35.4, 170.4); coffee(k, 38.6, 172.6, { straw: true }); can(k, 43.6, 171, '#3f7fc8'); });
    // 몬스테라
    k.cyl(68, 0, 152.6, 4.4, 5.8, 7.6, 10, M.pot, { top: M.soil }); leaves(k, 68, 7, 152.6, 12, 7.4, 11, 13);
    // 캐비닛 뒤에 쌓인 복사용지
    for (const [x, z, y, r] of [[219, 108.6, 0, 0.06], [231, 109.4, 0, -0.08], [224.6, 109, 6, 0.2]]) at(k, x, z, r, () => k.box(-5.4, 0, -4, 10.8, 6, 8, { f: '#d6dbe6/plain', t: '#c3cad8/card', all: '#aeb6c8/plain' }), y);
    // 상장 기념품 상자
    const cb = (x, y, z, w, h, d, r) => k.at(x, y, z, { ry: r }, () => k.box(-w / 2, 0, -d / 2, w, h, d, { f: ART.boxFace, t: ART.boxTop, all: '#a08059/card' }));
    cb(252.8, 0, 125, 14.4, 10.4, 13, 0.02); cb(269, 0, 126, 13.4, 10, 12.4, -0.08); cb(253.8, 10.4, 124.8, 13.6, 9.4, 12, -0.05); cb(255, 0, 113.4, 13, 8, 7.4, 0); cb(269.4, 0, 114, 12, 9, 8, 0.1);
    k.cyl(271.4, 10, 126.4, 1.7, 0.1, 4.4, 8, '#d9b964/plain');
    // 출입 게이트
    for (const x of [131.4, 176.4]) { k.box(x, 0, 159, 6.4, 15.6, 20, { f: '#8f98ae/metal', t: '#b9c1d1/metal', all: '#7c859c/metal' }); k.box(x + 1.2, 15.6, 173, 4, 0.5, 4, M.ink); k.box(x + 2.3, 16.1, 174.2, 1.8, 0.2, 1.6, '#ff6a70/flat', { glow: 1.6 }); k.box(x + 0.8, 10.6, 179, 4.8, 1, 0.2, '#79b6ff/flat', { glow: 0.9 }); }
    k.floor(145.6, 170, 168.6, 179, 0.3, k.atlas.mat('#3a4362/weave', 23, 9, 't'));
  });
  k.part('glass', () => { for (const [x, w] of [[137.8, 18.4], [157.6, 18.8]]) k.quad([x, 3, 165.4], [x + w, 3, 165.4], [x + w, 13.6, 165.4], [x, 13.6, 165.4], k.atlas.face(ART.glass, w, 10.6, 'f')); });
  k.part('spot:cabinet', () => {
    for (const [i, x] of [213, 227.4].entries()) k.box(x, 0, 118, 14, 21.6, 16.4, { f: ART.drawers(3, i ? '#8f98b0' : '#98a1b8', `file${i}`), t: '#a7b0c4/metal', all: '#6f7891/metal' });
    k.box(217, 21.6, 121, 9, 5, 9, { f: '#7d8bb0/plain', t: ART.doc, all: '#65729a/plain' }); at(k, 234.6, 126, 0.1, () => binders(k, 0, 0, 9, 7, 'cab', ['#3f4c74', '#8b93aa', '#3d6a8a']), 21.6);
  });
  k.part('spot:whiteboard', () => { k.box(134, 18, 57, 56, 33, 1.2, { f: ART.whiteboard, all: M.trim }, { snap: true }); k.box(136, 17, 57, 52, 1, 2.6, M.trim); for (const [x, c] of [[150, '#3d6cc0'], [155, '#d8434d'], [160, '#262b3b']]) k.box(x, 18, 58.4, 3.6, 0.8, 0.8, `${c}/flat`); });
  k.part('spot:clock', () => k.box(192.6, 33, 57, 13.4, 17, 1.4, { f: ART.clock, all: null }));   // 내려다보면 눌려 보이는 만큼 세로로 늘여서 둥글게
  k.part('spot:balloons', () => {
    const knot = [198, 9.6, 73.6];
    for (const [x, y, z, r, c] of [[204.8, 30.4, 77, 5.2, '#dcbf6c'], [194, 28.6, 76, 5, '#eceff8'], [198.4, 36.6, 70, 5, '#5673b8'], [188.4, 35.4, 71.4, 4.8, '#dcbf6c']]) { k.ball(x, y, z, r, r * 1.16, r, c); k.box(x - 0.6, y - r * 1.16 - 1, z - 0.6, 1.2, 1.2, 1.2, `${c}/flat`); k.rod(knot, [x, y - r * 1.16, z], 0.22, '#c9d0e0/flat'); }
    k.ball(203.6, 3.8, 80, 3.9, 3.4, 3.7, '#c8ad64', { seg: 9, rows: 6 }); k.rod(knot, [203.6, 6.8, 79.6], 0.22, '#c9d0e0/flat');              // 바람 빠진 풍선
    k.at(195.6, 24.4, 75.4, { rz: 0.12 }, () => k.box(-2.2, -3, 0, 4.4, 3, 0.3, { f: ART.doc, all: M.white }));                                    // '재무팀 파이팅! - 수아'
  });
  // 서버실: 앞벽만 온전하고 옆벽은 뒤로 갈수록 낮게 잘려 있다
  k.part('server', () => {
    const Z = 138.4; const H = 37;
    k.box(284.6, 0, Z, 5.4, H, 3.6, { f: ART.wall(0, H, '#7a829b'), t: CUT, all: '#6d7590/plain' }); k.box(312, 0, Z, 8, H, 3.6, { f: ART.wall(0, H, '#7a829b'), t: CUT, all: '#6d7590/plain' }); k.box(290, 31, Z, 22, H - 31, 3.6, { f: ART.wall(31, H - 31, '#7a829b'), t: CUT, all: null });
    k.poly([[284.6, 0, 103], [284.6, 0, Z], [284.6, H, Z], [284.6, 9, 103]], [[0, 0], [1, 0], [1, 1], [0, 0.24]], k.atlas.face(ART.wall(0, H, '#7a829b'), Z - 103, H, 'l'));
    k.quad([284.6, H, Z], [287.4, H, Z], [287.4, 9, 103], [284.6, 9, 103], null, '#141826'); k.poly([[287.4, 0, Z], [287.4, 0, 103], [287.4, 9, 103], [287.4, H, Z]], [[0, 0], [1, 0], [1, 0.24], [0, 1]], null, '#4f5873'); k.box(284.6, 0, 102.4, 35.4, 9, 1.6, { t: CUT, all: '#596280/plain' });
    for (const x of [291, 305]) k.box(x, 0.2, 117, 12, 25, 11, { f: ART.serverRack, t: '#2b3247/metal', all: '#1f2536/metal', l: ART.serverRack }, { glow: { f: 0.8, l: 0.5 } });
    k.rod([297, 25, 120], [311, 25, 121], 0.5, '#4d7fc0/flat');
  });
  k.part('spot:server_door', () => {
    k.box(290, 0, 139.6, 22, 31, 1.2, { f: ART.door, all: M.dsteel }); k.box(294.9, 14.9, 140.8, 2.8, 11.8, 0.1, { f: ART.doorWindow, all: null }, { glow: { f: 0.8 } }); k.box(313.6, 13, 142, 3.4, 5.4, 0.7, M.ink); blink(k, 'ready', () => k.box(314.5, 16, 142.7, 1.6, 1.2, 0.1, '#7fe0a4/flat', { glow: 1.5 }));
    sign(k, 301, null, 142, '서버실', { bg: '#cfd7e6', fg: '#1b2338', pad: [3, 1], glow: 0.12, on: 31.6 });
  });
}
/** 잎이 넓은 화분. 잎마다 가운데가 접힌 네 조각 */
export function leaves(k, x, y, z, ...o) { k.hold(slab(z), () => leaf(k, x, y, z, ...o)); }
function leaf(k, x, y, z, n, len, up, seed) {
  for (let i = 0; i < n; i++) {
    const a = i * 2.4 + seed; const t = i / n; const L = len * (0.75 + 0.4 * ((i * 7) % 5) / 4);
    k.at(x + Math.cos(a) * 1.2, y + up * (0.25 + 0.75 * t), z + Math.sin(a) * 1.2, { ry: -a + Math.PI / 2, rx: 0.35 + (1 - t) * 0.5 }, () => {
      const c = i % 3 ? '#5a9470' : '#6ea883'; const d = i % 3 ? '#3f7057' : '#4b8064'; const W = L * 0.52; const e = [[0, 0], [0, 0], [0, 0]];
      const q = (s, tint) => { const p = [[0, 0, 0], [s * W, 0.9, L * 0.42], [s * W * 0.62, 0.3, L * 0.86], [0, -0.6, L]]; const o = s > 0 ? p : [p[0], p[3], p[2], p[1]]; k.poly([...o].reverse(), [...e, [0, 0]], null, tint); k.poly(o, [...e, [0, 0]], null, '#33594a'); };
      q(1, c); q(-1, d);
    });
    if (i % 2) k.rod([x, y - 1, z], [x + Math.cos(a) * 1.4, y + up * (0.25 + 0.75 * t), z + Math.sin(a) * 1.4], 0.35, '#48705a/flat');
  }
}

// ================================================================== 창밖: 진짜로 멀리 서 있는 작은 건물들
function city(k, rnd, r2) {
  // 내려다보는 각도에 맞춰 지붕 높이를 정한다: 가까운 줄은 창 아래쪽에, 먼 줄은 위쪽에 겹겹이 보인다
  const { pitch, yaw } = k.atlas.rig; const s = Math.tan(pitch) / Math.cos(yaw); const ROWS = 8; const G = 10 - s * 270 - 40; const sky = new Float32Array(1300);   // sky: 앞줄 지붕들이 가리는 높이 (x + 400 번째 칸)
  k.part('city', () => {
    k.quad([-420, G, 40], [900, G, 40], [900, G, -520], [-420, G, -520], k.atlas.face(ART.street, 300, 200, 't'));
    for (let row = 0; row < ROWS; row++) {
      const z = 42 - row * 30; const haze = Math.min(2, (row / 2.6) | 0); const roofs = [];
      for (let x = -260 + rnd() * 12; x < 760;) {
        const w = 9 + ((rnd() * 4) | 0) * 4; const d = rnd() < 0.6 ? 6 : 9; const seen = 9 + row * 5.4 + rnd() * rnd() * 19; const top = seen - s * (55 - z); const i = (rnd() * 5) | 0; const f = ART.tower(i, haze); const H = 52; const near = x > -70 && x < 390 && !(x > 160 && x < 185);   // 창으로 보일 수 있는 자리
        k.hold(57 + (z - 57) * 0.5, () => {
        k.box(x, top - H, z - d, w, H, d, { f, l: f, r: f, t: ART.roof(haze), b: null });
        if (rnd() < 0.35) k.box(x + w * 0.25, top, z - d * 0.75, w * 0.35, 1.6 + rnd() * 1.6, d * 0.4, ['#1d2542/flat', '#26325a/flat', '#314071/flat'][haze]);
        if (rnd() < 0.1) { k.box(x + w * 0.5, top, z - d * 0.5, 0.6, 6, 0.6, '#3a466e/flat'); const lamp = () => k.box(x + w * 0.5 - 0.3, top + 6, z - d * 0.5, 1.2, 1.2, 1.2, '#ff6a6a/flat'); if (near) blink(k, 'tower', lamp); else lamp(); }
        // 가끔 켜졌다 꺼지는 창: 앞줄 건물에 안 가리고 창틀 안에 들어오는 높이에서 고른다
        const hid = Math.max(13, ...sky.subarray(x + 400, x + w + 401));
        for (let n = 0; n < 3; n++) {
          const v = hid + 0.6 + r2() * 4; const u = x + 1.4 + ((r2() * (w - 3)) | 0); const c = ['#ffd58a/flat', '#ffe9c0/flat', '#bcd4ff/flat'][(r2() * 3) | 0];
          if (near && v < Math.min(seen, 51) - 1.7) blink(k, 'window', () => k.box(u, v - s * (55 - z), z, 1.05, 1.1, 0.1, c));
        }
        });
        roofs.push([x, w, seen + s * d]);
        x += w + 1.6 + rnd() * 4;
      }
      for (const [x, w, h] of roofs) for (let i = (x + 400) | 0; i <= x + w + 400; i++) sky[i] = Math.max(sky[i], h);
    }
  });
}

/** 감식용 LED 스탠드. 조명 설정(looks.js)이 자리와 방향을 정한다 */
export function ledStand(k, { pos: [x, h, z], aim }) {
  at(k, x, z, 0, () => {
    for (let i = 0; i < 3; i++) { const a = i * 2.094 + 0.5; k.rod([0, 10, 0], [Math.cos(a) * 4.8, 0, Math.sin(a) * 4.8], 0.35, M.dsteel); }
    k.rod([0, 5, 0], [0, h - 3, 0], 0.42, M.steel);
    const dx = aim[0] - x; const dz = aim[2] - z; const flat = Math.hypot(dx, dz);
    k.at(0, h, 0, { ry: Math.atan2(dx, dz), rx: Math.atan2((h - aim[1]) * 0.3, flat) }, () => {
      k.box(-6.6, -4.4, -1.6, 13.2, 8.8, 1.7, '#3b445e/metal', { under: true });
      k.quad([-5.8, -3.6, 0.2], [5.8, -3.6, 0.2], [5.8, 3.6, 0.2], [-5.8, 3.6, 0.2], null, '#eef4ff', 1.5);
      for (const u of [-2, 2]) k.box(u - 0.2, -3.6, 0.2, 0.4, 7.2, 0.2, '#9fb0cf/flat', { glow: 0.5 });
      // 빛이 새지 않게 막는 날개
      for (const u of [-1, 1]) k.at(u * 6.6, 0, 0, { ry: u * 0.5 }, () => k.box(-0.25, -3.8, 0, 0.5, 7.6, 2.6, '#3b445e/metal'));
    });
  });
}

export function buildOffice(k, rnd, r2) { shell(k); cfo(k); island(k); rest(k); city(k, rnd, r2); }
