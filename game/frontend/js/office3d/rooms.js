// 3D 로 지은 장소들. 한 칸이 한 장소다 (js/places.js 의 id 와 같다).
//   look    카메라·조명·후처리 (12층은 looks.js, 나머지는 그 방 파일의 LOOK)
//   build   조립기(kit)로 방을 짓는 함수. 조사 지점은 'spot:<id>' 부품으로 따로 만든다
//   anchor  안내 글씨('Space · 휴지통')가 붙는 곳 {id: [x, 높이, z]}. 나가는 곳은 가는 장소 id 로 적는다
//   cast    이 장소에 설 수 있는 사람들 (그림을 미리 받아 둔다. 여기 없는 사람이 오면 그때 받는다)
//   lights  (선택) 조명을 손으로 다는 함수. 없으면 look.lights 목록대로 단다 (lights.js)
//   dust · rhythm · tick  (선택) 떠다니는 먼지·김, 깜빡임 박자, 박자마다 할 일 (alive.js)
import { LOOKS } from './looks.js';
import { buildOffice, ledStand, ANCHOR, LAMP } from './office.js';
import { officeLights } from './lights.js';
import { rng } from './paint.js';
import { buildLobby, ANCHOR as LOBBY_ANCHOR, LOOK as LOBBY_LOOK } from './lobby.js';
import { buildHall, ANCHOR as HALL_ANCHOR, LOOK as HALL_LOOK, LIFE as HALL_LIFE } from './hall.js';
import { buildWard, ANCHOR as WARD_ANCHOR, LOOK as WARD_LOOK, LIFE as WARD_LIFE } from './ward.js';
import { buildWardA, LOOK_A, LIFE_A } from './ward_a.js';
import { draft } from '../draft.js';
import { buildGukbap, ANCHOR as GUKBAP_ANCHOR, LOOK as GUKBAP_LOOK, LIFE as GUKBAP_LIFE } from './gukbap.js';

const office = {
  look: LOOKS.ab, anchor: ANCHOR, cast: ['det', 'sua', 'boss', 'sunja'], lights: officeLights,
  build(k, look) { buildOffice(k, rng('브릿지페이 12층'), rng('창밖 불빛')); k.part('room', () => look.leds.forEach((d) => ledStand(k, d))); },
  dust: [
    [9, '#ffd49a', (r) => [LAMP[0] - 11 + r() * 20, 12 + r() * 10, LAMP[2] + 1 + r() * 9]],           // 백수아 자리 스탠드 불빛 속
    [14, '#dbe7ff', (r) => { const k = r(); return [303 - k * 62, 36 - k * 27 + r() * 6, 75 + k * 12 + r() * 3]; }],   // 이사실 LED 빛줄기를 따라
  ],
};

const lobby = { look: LOBBY_LOOK, anchor: LOBBY_ANCHOR, cast: ['det', 'guard'], build: buildLobby };

const gukbap = { look: GUKBAP_LOOK, anchor: GUKBAP_ANCHOR, cast: ['det', 'owner', 'kim'], build: buildGukbap, ...GUKBAP_LIFE };
const ward = { look: WARD_LOOK, anchor: WARD_ANCHOR, cast: ['yeoreum', 'det', 'sunja', 'sera', 'mansu'], build: buildWard, ...WARD_LIFE };
if (draft === 'a') Object.assign(ward, { look: LOOK_A, build: buildWardA, ...LIFE_A });
const hall = { look: HALL_LOOK, anchor: HALL_ANCHOR, cast: ['yeoreum', 'det', 'doyun', 'sera'], build: buildHall, ...HALL_LIFE };

export const ROOMS = { office, lobby, gukbap, ward, hall };
for (const [id, r] of Object.entries(ROOMS)) r.id = id;
