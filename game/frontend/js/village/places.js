// 「수상한 마을」의 맵. 때마다 색이 다른 다섯 장소이고 자리는 하나다. 숫자는 office3d/village.js 의 것을 그대로 불러다 쓴다.
import { tr } from '../i18n.js';
import { store } from '../api.js';
import { SEATS, placeOn } from '../office3d/village.js';
import { PLACES } from '../places.js';

const IDS = ['village_dusk', 'village_day', 'village_day3', 'village_eve', 'village_night'];
for (const id of IDS) PLACES[id] = { name: tr('village.name'), deep: true, me: 'sodam', tint: 0xffffff, fg: [], blocks: [], spots: [], exits: [], npcs: [], extras: [], spawn: { _: { x: 170, y: 130, facing: 'side' } } };

export const VILLAGE_START = { place: 'village_dusk', x: 170, y: 130, row: 'side', flip: true };

/** 이 토막의 마을로 꾸민다: 그날의 돌과 흙, 선 사람, 지금 눌러 볼 수 있는 곳(b.open)만. 마을 토막이 아니면 false */
export function dress(b) {
  const id = b.places?.[0] ?? b.place; if (!IDS.includes(id)) return false;
  const { doors, spots, ...day } = placeOn(store.state.day); const open = b.open ?? [];
  Object.assign(PLACES[id], day, { edge,
    spots: spots.filter((s) => open.includes(s.id)).map((s) => ({ ...s, label: tr(`village.spot.${s.id}`) })),
    exits: Object.entries(doors).map(([k, d]) => ({ ...d, to: k === 'hall' ? 'v_hall' : k })).filter((d) => open.includes(d.to)).map((d) => ({ ...d, label: tr(`village.door.${d.to}`) })),
    extras: b.seats ? SEATS[b.seats].filter((p) => !b.only || b.only.includes(p.id)).map((p) => ({ ...(b.mute ? { r: 0 } : {}), ...(b.walk?.id === p.id && b.walk.there ? { ...p, x: b.walk.to[0], y: b.walk.to[1], row: 'down', flip: false } : p) })) : [],      // mute: 아직 말을 걸 수 없다. 서 있기만 한다
  });
  return true;
}

/** 맵 끝을 밀고 있나. 발이 닿은 쪽의 이름, 아니면 null (world.js 의 step 이 본다) */
function edge({ x, y }, dx, dy) {
  if (dy > 0 && y > 174) return x > 190 && x < 262 ? 'road' : 'field';
  return (dx > 0 && x > 311) || (dx < 0 && x < 7) ? 'hill' : null;
}
/** 더 못 가는 까닭 한 줄. 날과 밤낮에 따라 다르다 */
export const edgeLine = (kind) => { const b = store.state.beat; const place = b.places?.[0] ?? b.place; return tr(`village.edge.${kind}.${kind !== 'road' ? 'any' : place === 'village_night' ? 'night' : store.state.day > 1 ? 'rain' : 'first'}`); };
