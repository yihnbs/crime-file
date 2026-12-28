// 3D 장소를 하나만 띄워 보는 페이지.
//   index.html?v=ab | a | b | c           12층 사무실의 시안 (숫자 1·2·3·4 키로도 바꾼다). ab 가 게임에 들어간 것이다
//   index.html?room=lobby | gukbap | ward | hall   다른 장소
//   &at=120,90 서는 자리 · &row=up 보는 쪽 · &ch=2 「기억을 잃은 목격자」의 몇 장인지 · &turn=0.5 시야가 도는 세기 (0 이면 끔)
// 방 모델·조명·걷기는 게임 코드(js/office3d, js/world.js)를 그대로 불러 쓴다. 게임에 저장된 설정은 바꾸지 않는다.
import { LOOKS } from '../../js/office3d/looks.js';
import { createRooms } from '../../js/office3d/scene.js';
import { World } from '../../js/world.js';
import { PLACES } from '../../js/places.js';
import { seat } from '../../js/witness/places.js';

const q = new URLSearchParams(location.search); const id = Object.hasOwn(LOOKS, q.get('v')) ? q.get('v') : 'ab'; const look = LOOKS[id];
const place = Object.hasOwn(PLACES, q.get('room')) ? q.get('room') : 'office';
document.title = place === 'office' ? `시안 ${id.toUpperCase()} · ${look.name}` : PLACES[place].name;
const links = [...document.querySelectorAll('nav a')]; for (const a of links) a.classList.toggle('on', place === 'office' ? a.dataset.v === id : a.dataset.room === place);

const room = await createRooms(document.getElementById('game'), { assets: '../assets/', looks: { office: look } }); const tip = document.getElementById('tip');
seat(+q.get('ch') || 1);
const world = new World(place); world.furnish(true); if (q.has('at')) { const [x, y] = q.get('at').split(',').map(Number); world.stand({ x, y, row: q.get('row') || 'down', flip: false }); }
await room.open(world); room.canvas.className = ''; room.run(true);
const turn = (v) => {
  room.sway.strength = Math.max(0, Math.min(2, Math.round(v * 10) / 10));
  tip.textContent = `방향키·WASD 걷기${room.set.look.sway ? `   [ ] 시야 세기 ${Math.round(room.sway.strength * 100)}%` : ''}   (조사와 대화는 게임에서)`;
};
turn(q.has('turn') ? +q.get('turn') || 0 : 1);

addEventListener('keydown', (e) => {
  const a = links['1234'.indexOf(e.key)]; if (a && place === 'office' && a.dataset.v !== id) location.search = `?v=${a.dataset.v}`;
  if (e.key === '[') turn(room.sway.strength - 0.1); if (e.key === ']') turn(room.sway.strength + 0.1);
});
window.proto = { id: place === 'office' ? id : place, room, world, ready: true };   // 팔레트 도구(design/3d_시안/도구)가 쓴다
