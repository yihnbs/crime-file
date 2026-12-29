// 「기억을 잃은 목격자」의 병실과 복도. 칸의 뜻은 js/places.js 와 같다. 그림: design/art_v2/ward.py (가구를 옮기면 같이 옮긴다)
import { PLACES } from '../places.js';

let chapter = 1;
const at = (id, x, y, flip = false, row = 'side') => ({ id, x, y, row, flip });
// 장마다 누가 어디에 서 있나
const SEATS = {
  1: { ward: [at('det', 106, 98, true), at('sunja', 212, 100, false, 'down')], hall: [] },
  2: { ward: [at('sera', 110, 92, true), at('mansu', 156, 106, false, 'down'), at('sunja', 212, 100, false, 'down')], hall: [at('det', 128, 82, false, 'down'), at('doyun', 84, 118)] },
  3: { ward: [at('sera', 110, 92, true), at('mansu', 156, 106, false, 'down'), at('sunja', 212, 100, false, 'down')], hall: [at('det', 128, 82, false, 'down'), at('doyun', 84, 118)] },
  4: { ward: [at('det', 106, 98, true), at('mansu', 156, 106, false, 'down'), at('sunja', 212, 100, false, 'down')], hall: [at('sera', 128, 82, false, 'down'), at('doyun', 60, 96)] },
};
const SPOTS = { ward: ['w_hand', 'w_locker', 'w_window', 'w_monitor', 'w_charger', 'w_food'], hall: ['h_station', 'h_vending', 'h_board', 'h_clock', 'h_floor', 'h_bag'] };
export const placeOf = (spot) => (SPOTS.ward.includes(spot) ? 'ward' : 'hall');
export const BED = { x: 82, y: 112, row: 'down', flip: false };       // 깨어난 자리

export function seat(n) {
  chapter = n;
  for (const id of ['ward', 'hall']) PLACES[id].npcs = SEATS[n][id];
  PLACES.ward.spots = WARD.filter((s) => s.id !== 'w_food' || n > 1);
  PLACES.hall.spots = HALL.filter((s) => s.id !== 'h_bag' || n > 1);
}

const WARD = [
  { id: 'w_hand', x: 99, y: 60, r: 15, label: '거울' }, { id: 'w_locker', x: 211, y: 62, r: 14, label: '사물함' },
  { id: 'w_window', x: 157, y: 60, r: 24, label: '창문' }, { id: 'w_monitor', x: 83, y: 100, r: 10, label: '심박 모니터' },
  { id: 'w_charger', x: 94, y: 88, r: 12, label: '충전기' }, { id: 'w_food', x: 158, y: 128, r: 16, label: '보온병' },
];
const HALL = [
  { id: 'h_station', x: 192, y: 66, r: 20, label: '간호사실' }, { id: 'h_vending', x: 257, y: 66, r: 12, label: '자판기' },
  { id: 'h_board', x: 97, y: 61, r: 15, label: '게시판' }, { id: 'h_clock', x: 132, y: 58, r: 12, label: '벽시계' },
  { id: 'h_floor', x: 130, y: 150, r: 26, label: '젖은 바닥' }, { id: 'h_bag', x: 222, y: 148, r: 18, label: '보온병 가방' },
];

Object.assign(PLACES, {
  ward: {
    name: '302호', bg: 'ward_bg', fgKey: 'ward_fg', tint: 0xdfeaf2, me: 'yeoreum', floor: 'marble',
    fg: [[9, 20, 18, 76, 95], [27, 36, 46, 71, 105], [73, 58, 25, 42, 99], [223, 36, 46, 71, 105], [270, 64, 18, 36, 99], [134, 110, 48, 26, 127]],
    decals: [['ward_food', 127.1, () => chapter > 1]],
    rain: [[121, 8, 34, 33], [160, 8, 33, 18]], pulse: [[76, 67, 13]],
    blocks: [
      [0, 0, 320, 60], [28, 38, 72, 105], [10, 60, 27, 95], [73, 60, 93, 99], [202, 58, 221, 63], [224, 38, 268, 105], [270, 60, 288, 99], [134, 110, 182, 128],
      [0, 177, 320, 180], [0, 0, 3, 180], [317, 0, 320, 180],
    ],
    props: [[91, 60, 111, 65], [20, 142, 42, 160], [236, 144, 302, 164]],   // 세면대, 휠체어, 보호자 간이침대 (3D 맵에만 있다)
    show: { 'spot:w_food': () => chapter > 1 },                             // 3D 맵의 부품 가운데 이야기가 나아가야 생기는 것
    spots: WARD, exits: [{ to: 'hall', x: 298, y: 62, r: 16, label: '복도로 나가기' }], npcs: [], extras: [],
    spawn: { _: { x: BED.x, y: BED.y, facing: 'down' }, hall: { x: 298, y: 72, facing: 'down' } },
  },
  hall: {
    name: '3층 복도', bg: 'hall_bg', fgKey: 'hall_fg', tint: 0xdbe6f2, me: 'yeoreum', floor: 'marble',
    fg: [[168, 118, 90, 31, 147]],
    decals: [['hall_prints', -940, () => chapter > 3]],
    props: [[100, 138, 108, 144], [18, 151, 68, 170], [294, 154, 308, 166]],   // 미끄럼 주의 판, 이동 침대, 화분 (3D 맵에만 있다)
    show: { 'decal:prints': () => chapter > 3, 'spot:h_bag': () => chapter > 1 },
    rain: [[283, 11, 12, 30], [298, 11, 12, 30]],
    blocks: [[0, 0, 320, 60], [146, 58, 238, 65], [245, 58, 270, 65], [168, 122, 256, 147], [0, 177, 320, 180], [0, 0, 3, 180], [317, 0, 320, 180]],
    spots: HALL,
    exits: [{ to: 'ward', x: 36, y: 62, r: 16, label: '302호로 들어가기' }], npcs: [], extras: [],
    spawn: { _: { x: 36, y: 72, facing: 'down' }, ward: { x: 36, y: 72, facing: 'down' } },
  },
});
seat(1);
