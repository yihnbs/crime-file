// 지금 화면에 떠 있는 씬과, 씬을 바꾸는 일. main.js · dialog.js · fx.js 는 카메라나 조명을 직접 만지지 않고
// view() 가 돌려주는 씬의 메서드만 부른다. 씬은 셋이고 보이는 것만 그린다:
//   걸어 다니는 장소(12층, 로비, 국밥집, 302호, 복도) = Three.js (office3d/scene.js) · 2D 로 고른 장소 = Phaser 'office' · 심문실 = Phaser 'interro'
//
// 낮 장소의 씬이 갖추고 있는 것:
//   target                지금 말 걸거나 조사할 수 있는 대상 {kind, id, ...} 또는 null
//   face(id)              형사와 대상이 서로 돌아본다
//   nearbyOf(id)          이 인물 옆에 있는 다른 인물 id 목록
//   travel(to)            다른 장소로. 도착하면 끝나는 Promise
//   shake(power, ms)      화면 흔들림 (power 1 = 모순). 설정의 흔들림 세기를 곱한다. Promise (심문실에도 있다)
//   focus(id, shot)       카메라가 대상에게 다가간다. 도착하면 끝나는 Promise (심문실에도 있다)
//                         id = 조사 지점·인물 id, 'me' = 형사 / shot = 'look' 조사, 'talk' 대화, 'close' 모순
//   release(ms)           형사를 따라가는 원래 카메라로. Promise (심문실에도 있다)
//   freeze(on)            화면을 그 순간 그대로 멈춘다 / 다시 움직인다 (심문실에도 있다)
//   light(name, id)       조명. 'shock' = 대상만 남기고 어둡게, 'normal' = 원래대로. Promise (심문실에도 있다)
import { TOUCH } from './touch.js';
import { sfx } from './audio.js';
import { settings } from './settings.js';
import { PLACES } from './places.js';
import { World } from './world.js';
import OfficeScene from './scenes/OfficeScene.js';
import InterroScene from './scenes/InterroScene.js';

const FADE = 500;                // 장소를 옮길 때 어두워지는 시간 (ui.css 의 #game.dark 와 같다)
const box = document.getElementById('game');
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const forced = new URLSearchParams(location.search).get('map');           // 주소의 ?map=2d · ?map=3d 가 설정보다 먼저다
const want3d = () => (forced || settings.get('map')) !== '2d';

let phaser = null;
let room = null;                 // 3D 로 지은 장소들. 캔버스 하나를 같이 쓰고, 방은 처음 들어설 때 한 번만 짓는다
let making = null;
let world = null;                // 낮에 돌아다니는 장소. 사람들의 자리가 여기 있어서 씬을 새로 만들어도 이어진다
let now = null;

/** 지금 화면에 떠 있는 씬. 만들어지는 중이면 null */
export const view = () => now;

/** 3D 방은 짓는 데 1초쯤 걸린다. 시작 화면이 떠 있는 동안 12층을 미리 지어 둔다. 못 지으면 그 장소는 2D 로 연다. 지었으면 true */
export async function prepare(id = 'office') {
  if (!want3d() && !PLACES[id]?.deep) return false;       // deep: 2D 그림이 없는 장소
  making ||= import('./office3d/scene.js').then((m) => m.createRooms(box)).then((r) => { room = r; }, (e) => console.warn('3D 화면을 만들지 못해서 2D 로 연다', e));
  await making; if (!room?.has(id)) return false;
  try { await room.build(id); return true; } catch (e) { console.warn(`3D ${id} 을(를) 짓지 못해서 2D 로 연다`, e); return false; }
}

/** 까맣게. 다 까매지면 끝난다 */
function dim() { box.className = 'dark'; return wait(FADE); }
/** 다시 밝게. 안내 글씨는 방이 다 밝아진 뒤에 나온다 */
function lift() { box.className = 'dawn'; setTimeout(() => { if (box.className === 'dawn') box.className = ''; }, FADE); }

/** 사무실에서 하루를 시작한다. spot = 이어하기: 저장해 둔 장소와 자리 {place, x, y, row, flip} */
export async function start(spot) {
  await new Promise((done) => {
    phaser = window.game = new Phaser.Game({
      type: Phaser.AUTO,
      parent: box,
      width: 1280,                  // 배경 도트 한 칸이 3픽셀, 인물 도트가 2픽셀로 딱 떨어진다 (640 이면 배경이 1.5배라 들쭉날쭉하다)
      height: 720,
      pixelArt: true,
      input: { touch: !TOUCH },     // Phaser 가 손가락을 먼저 채 가면 화면을 눌러도 click 이 안 온다 (누르기는 js/world.js 와 js/ui/pad.js 가 받는다)
      backgroundColor: '#000000',
      scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
      // 첫 씬은 그림만 미리 받는다. 로비 문을 열었을 때 까만 화면에서 기다리지 않게
      scene: [{ key: 'load', preload() { OfficeScene.prototype.preload.call(this); }, create: () => done() }, OfficeScene, InterroScene],
    });
  });
  phaser.scene.remove('load');
  const w = new World(PLACES[spot?.place] ? spot.place : 'office'); if (spot) w.stand(spot);
  await open(w);
}

/** 같은 장소를 처음부터 다시 세운다. 사람들 자리가 바뀔 때, 화면이 가려진 동안 부른다 */
export async function reopen(id, spot) { const w = new World(id); if (spot) w.stand(spot); await open(w); }

/** 다른 장소로: 까매진다 → 그 장소를 연다 → 밝아진다 */
async function travel(to) {
  if (world.leaving) return;
  world.leaving = true; sfx.step(world.floor);
  await dim();
  await open(new World(to, world.id));
  lift();
}

/** 걷던 화면이 멈추면 안내 글과 사람을 감싸던 모서리도 같이 치운다. 지울 사람(world.js 의 prompt)이 더는 안 돌아서 그대로 남는다 */
function unhint() { for (const id of ['prompt', 'aim']) document.getElementById(id)?.classList.add('hidden'); }

/** 심문실로 들어간다. 화면이 가려진 동안 부른다. desk = {clock: [시, 분], cans: 책상의 캔커피 수} */
export async function enterInterro(npc, desk = null) {
  unhint(); phaser.scene.stop('office'); surface(false);
  now = await launch('interro', { npc, desk });
}

/** 심문실에서 나와 낮에 있던 자리로. 화면이 가려진 동안 부른다 */
export async function leaveInterro() {
  phaser.scene.stop('interro');
  await open(world);
}

/** 까만 화면으로 덮인 동안은 그리지 않는다. 다음 장면을 열면 저절로 깨어난다 */
export function rest() { unhint(); room?.run(false); phaser.loop.sleep(); }

/** 장소 하나를 지금 화면으로. 화면이 가려진 동안 부른다 */
async function open(w) {
  world = w; w.travel = travel;
  if (await prepare(w.id)) { w.furnish(true); phaser.scene.stop('office'); await room.open(w); surface(true); now = room; } else { w.furnish(false); surface(false); now = await launch('office', { world: w }); }
}

/** 3D 와 Phaser 중 보이는 쪽만 그린다 */
function surface(deep) {
  if (room) { room.canvas.classList.toggle('off', !deep); room.run(deep); }
  phaser.canvas.classList.toggle('off', deep);
  if (deep) phaser.loop.sleep(); else phaser.loop.wake();
}

/** Phaser 씬을 켜고 다 만들어지면 끝난다. 그림이 이미 있으면 start 안에서 바로 만들어지므로 기다리기부터 걸어 둔다 */
function launch(key, data) {
  now = null;
  const s = phaser.scene.getScene(key);
  return new Promise((r) => { s.sys.events.once('create', () => r(s)); phaser.scene.start(key, data); });
}

// 설정에서 맵을 바꾸면 걸어 다니는 장소에 있을 때는 그 자리에서 바로, 아니면 다음 장소에 들어설 때 바뀐다
settings.on('map', async () => {
  if (forced || !now || now !== room && !phaser.scene.isActive('office') || world.leaving) return;
  world.leaving = true;
  await Promise.all([dim(), prepare(world.id)]);
  await open(world);
  world.leaving = false; lift();
});
