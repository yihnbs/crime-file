// 여러 방이 같이 쓰는 뼈대와 소품: 방 껍데기(바닥·뒷벽·옆벽·천장), 걷어 낸 앞벽, 현관, 자판기, 화분.
// 좌표는 12층과 같다. 바닥은 z 57~180, 뒷벽은 z 53~57, 벽 높이 58.
import * as ART from './art.js';
import * as ART2 from './art2.js';
import { WALL, CUT, M, at, blink, leaves } from './office.js';
import { shade } from './paint.js';

/**
 * 방 껍데기.
 *   floor  바닥 그림 · wall 뒷벽 그림을 주는 함수 (y0, H, x0, W) => paint (없으면 base 색 벽지) · base 벽 색 · skirt 걸레받이 색 (null 이면 없음)
 *   holes  뒷벽에 뚫을 창 [[x0, x1], …] · sill 창의 [아래, 위] 높이
 *   more   껍데기에 붙어서 창 모양 그림자를 같이 만드는 것들 (창틀, 블라인드)
 */
export function shell(k, { floor, wall, base = '#878da6', skirt = '#4c546d', holes = [], sill = [12, 52], slab = ART.slab, under = '#343c58', edge = '#6b748e/metal', more } = {}) {
  const art = wall || ((y, h) => ART.wall(y, h, base)); const top = `${shade(base, -0.12)}/plain`; const side = `${shade(base, -0.18)}/plain`;
  k.part('shell', () => {
    k.box(-4, -9, 53, 328, 9, 130, { f: slab, l: slab, r: slab, t: null, b: null });
    k.quad([-4, -0.05, 183], [324, -0.05, 183], [324, -0.05, 53], [-4, -0.05, 53], null, under);   // 줄마다 밀릴 때 벽과의 틈으로 어둠이 새지 않게 받친다
    k.floor(0, 57, 320, 180, 0.01, k.atlas.face(floor, 320, 123, 't'));
    k.box(-4, -0.4, 180, 328, 0.8, 3, edge);
    const seg = (x, y, w, h) => k.box(x, y, 53, w, h, 4, { f: art(y, h, x, w), t: y + h >= WALL ? CUT : top, l: side, r: side, b: null }, { under: y > 0 });
    if (!holes.length) seg(-4, 0, 328, WALL);
    else { const [y0, y1] = sill; seg(-4, 0, 328, y0); seg(-4, y1, 328, WALL - y1); let x = -4; for (const [a, b] of holes) { seg(x, y0, a - x, y1 - y0); x = b; } seg(x, y0, 324 - x, y1 - y0); }
    if (skirt) k.box(0, 0, 57, 320, 3, 0.7, `${skirt}/plain`);
    more?.();
  });
  // 옆벽: 앞으로 올수록 비스듬히 잘려 있다. 정면에서 보면 단면만 보이지만 옆에서 오는 빛을 막는다
  const Z0 = 53; const Z1 = 183; const ZC = 100; const LOW = 7; const dark = shade(base, -0.1);
  const shape = [[Z1, 0], [Z0, 0], [Z0, WALL], [ZC, WALL], [Z1, LOW]]; const uv = shape.map(([z, y]) => [(Z1 - z) / (Z1 - Z0), y / WALL]);
  k.part('wallL', () => {
    k.poly(shape.map(([z, y]) => [0, y, z]), uv, k.atlas.face(ART.wall(0, WALL, dark), 130, WALL, 'r'), null, 0.07);
    k.quad([-4, WALL, ZC], [0, WALL, ZC], [0, WALL, Z0], [-4, WALL, Z0], null, '#141826'); k.quad([-4, LOW, Z1], [0, LOW, Z1], [0, WALL, ZC], [-4, WALL, ZC], null, '#141826'); k.quad([-4, -9, Z1], [0, -9, Z1], [0, LOW, Z1], [-4, LOW, Z1], null, '#20263a');
    k.quad([-4, 0, 53], [-4, 0, 183], [-4, 3.4, 183], [-4, 3.4, 53], null, '#39425f');
  });
  k.part('wallR', () => {
    k.poly([...shape].reverse().map(([z, y]) => [320, y, z]), uv.map(([u, v]) => [1 - u, v]).reverse(), k.atlas.face(ART.wall(0, WALL, dark), 130, WALL, 'l'), null, 0.07);
    k.quad([320, WALL, ZC], [324, WALL, ZC], [324, WALL, Z0], [320, WALL, Z0], null, '#141826'); k.quad([320, LOW, Z1], [324, LOW, Z1], [324, WALL, ZC], [320, WALL, ZC], null, '#141826'); k.quad([320, -9, Z1], [324, -9, Z1], [324, LOW, Z1], [320, LOW, Z1], null, '#20263a');
    k.quad([324, 0, 183], [324, 0, 53], [324, 3.4, 53], [324, 3.4, 183], null, '#39425f');
  });
  k.part('stubL', () => k.box(-4, 0, 53, 4, 3.4, 130, { t: CUT, all: '#3a4260/plain' }));
  k.part('stubR', () => k.box(320, 0, 53, 4, 3.4, 130, { t: CUT, all: '#3a4260/plain' }));
  // 천장은 안 보이지만 위에서 오는 빛은 막는다 → 창이나 문 모양으로만 빛이 든다
  k.part('ceiling', () => k.box(-8, WALL, 53, 336, 1, 130, '#000000/flat', { under: true }));
}

/**
 * 걷어 낸 앞벽. 화면에는 안 보이고, 밖에서 드는 빛만 문과 창 모양으로 잘라 준다 (그림자 전용).
 * holes: 뚫린 자리 [[x0, x1, 아래, 위], …] (왼쪽부터), posts: 세로 살 [[x, 아래, 위], …], bars: 가로 살 [[x0, x1, 높이], …]
 */
export function frontWall(k, { holes, posts = [], bars = [], z = 181 }) {
  k.part('front', () => {
    const B = (x, y, w, h) => { if (w > 0.01 && h > 0.01) k.box(x, y, z, w, h, 2, '#000000/flat', { under: true }); };
    let x = -80; for (const [a, b, y0, y1] of holes) { B(x, 0, a - x, WALL); B(a, 0, b - a, y0); B(a, y1, b - a, WALL - y1); x = b; } B(x, 0, 400 - x, WALL);
    for (const [px, y0, y1] of posts) B(px - 0.9, y0, 1.8, y1 - y0); for (const [a, b, y] of bars) B(a, y, b - a, 1.6);
    for (const sx of [-8, 324]) k.box(sx, 0, 53, 4, WALL, 130, '#000000/flat');                        // 옆벽의 잘린 자리로 빛이 새지 않게
  });
}

/**
 * 현관: 앞벽의 밑동과 문기둥, 문턱, 발판. x0~x1 이 드나드는 자리.
 * glass: 밑동 위에 남겨 둔 유리 [[x0, x1], …] (유리벽을 낮게 잘라 낸 모양), posts: 그 유리의 세로 살 x 들
 */
export function entrance(k, x0, x1, { mat = ART2.doormat(), frame = M.rail, stub = '#3a4260/plain', glass = [], posts = [], cut = 11 } = {}) {
  k.part('room', () => {
    for (const [a, b] of [[-4, x0], [x1, 324]]) k.box(a, 0, 176.6, b - a, 3.4, 3.4, { t: CUT, all: stub });
    for (const x of [x0 - 1.6, x1]) { k.box(x, 0, 176, 1.6, 15, 4.4, frame); k.box(x - 0.3, 15, 175.7, 2.2, 0.8, 5, M.trim); }                // 문기둥 (윗부분은 걷어 냈다)
    k.box(x0, 0, 179.2, x1 - x0, 0.5, 1.4, M.dsteel);                                                                                       // 문턱 레일
    k.floor(x0 + 6, 160, x1 - 6, 177.4, 0.12, k.atlas.face(mat, x1 - x0 - 12, 17.4, 't'));
    for (const x of posts) k.box(x - 0.6, 3.4, 177.6, 1.2, cut - 3.4, 1.2, frame);
    for (const [a, b] of glass) k.box(a, cut, 177.6, b - a, 0.7, 1.2, M.trim);
  });
  if (glass.length) k.part('glass', () => { for (const [a, b] of glass) k.quad([a, 3.4, 178.2], [b, 3.4, 178.2], [b, cut, 178.2], [a, cut, 178.2], k.atlas.face(ART.glass, b - a, cut - 3.4, 'f')); });
}

/** 벽에 난 문. (x, w) 가 문짝, 문틀이 그 둘레를 두른다. o.sign: 문 위 간판을 만드는 함수 */
export function doorway(k, x, w, h, art, o = {}) {
  const z = o.z ?? 57; const f = o.frame ?? M.dsteel;
  k.box(x - 1.4, 0, z, 1.4, h + 1.4, 1.2, f); k.box(x + w, 0, z, 1.4, h + 1.4, 1.2, f); k.box(x - 1.4, h, z, w + 2.8, 1.4, 1.2, f);
  k.box(x, 0, z, w, h, 0.7, { f: art, all: f }, { glow: { f: o.glow || 0 } });
}

/** 자판기. 원점은 왼쪽-뒤 바닥. c: 몸통 색, front: 앞면 그림, lamp: 진열창 불빛 색 */
export function vending(k, x, z, w, h, d, c, front) {
  k.box(x, 0, z, w, h, d, { f: front, t: `${shade(c, 0.1)}/plain`, all: `${shade(c, -0.2)}/plain` }, { glow: { f: 0.55 } });
  k.box(x - 0.3, h, z - 0.3, w + 0.6, 0.8, d + 0.6, `${shade(c, -0.3)}/plain`);
  blink(k, 'ready', () => k.box(x + w - 3.2, h * 0.62, z + d, 1, 1, 0.1, '#7fe0a4/flat', { glow: 1.6 }));
}

/** 큰 화분. 원점은 화분 가운데 바닥 */
export function plant(k, x, z, o = {}) {
  const r = o.r ?? 5; const h = o.h ?? 9; const c = o.pot ?? M.pot;
  k.cyl(x, 0, z, r * 0.8, r, h, 10, c, { top: M.soil }); k.cyl(x, h - 1.2, z, r + 0.5, r + 0.5, 1.2, 10, c, { top: null });
  leaves(k, x, h, z, o.n ?? 12, o.len ?? 7.6, o.up ?? 13, o.seed ?? 5);
}

/** 벽에 붙은 소화기 */
export const extinguisher = (k, x, z) => at(k, x, z, 0, () => { k.cyl(0, 0, 0, 1.5, 1.5, 6.4, 8, '#b23a44/plain', { top: '#8f2d36/flat' }); k.box(-0.6, 6.4, -0.6, 1.2, 1.6, 1.2, M.dsteel); k.rod([0.4, 7.4, 0], [2.2, 5, 0.6], 0.3, M.ink); k.box(-1, 2.4, 1.4, 2, 2, 0.2, '#e8e2c8/flat'); });
