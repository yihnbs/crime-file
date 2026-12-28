// Phaser 장소의 카메라. 평소에는 방 전체가 보이는 액자 구도로 걷는 쪽을 조금 늦게 따라오고, 부르면 대상에게 다가간다.
// 화면에 놓이는 자리는 늘 캔버스의 정수 픽셀이다. 안 그러면 방이 밀릴 때 도트가 떨린다.
import { Lens, Quake, frame } from './lens.js';

const PULL = 0.13;               // 형사가 방 가운데서 벗어난 거리의 이만큼만 따라간다
const LAG = 3.4;                 // 따라붙는 빠르기 (1초에 남은 거리의 몇 배)

export class Cam2D {
  /** cam: Phaser 카메라, zoom: 평소 배율, room: 방 크기 [가로, 세로] */
  constructor(cam, zoom, room) {
    this.cam = cam; this.room = room; this.near = room.map((v) => v / 2); this.quake = null; this.off = [0, 0];
    this.lens = new Lens(() => [zoom, ...this.near]); this.apply();
  }

  goal(me) { return this.room.map((v, i) => v / 2 + ((i ? me.y : me.x) - v / 2) * PULL); }

  /** 바로 그 자리로 (장소에 들어설 때) */
  jump(me) { this.near = this.goal(me); this.lens.reset(); this.apply(); }

  /** me: 따라갈 사람. 없으면 제자리 */
  step(dt, me) {
    if (me) { const k = 1 - Math.exp(-dt * LAG); this.goal(me).forEach((g, i) => { this.near[i] += (g - this.near[i]) * k; }); }
    if (this.quake) { const at = this.quake.step(dt); this.off = at || [0, 0]; if (!at) this.quake = null; }
    this.lens.step(dt); this.apply();
  }

  /** at() → 월드 점 [x, y] 를 화면의 (sx, sy) 자리에 놓고 zoom 배로 본다 */
  focus(at, zoom, [sx, sy], slack, ms) {
    return this.lens.to(() => frame(zoom, ...at(), sx, sy, [this.cam.width, this.cam.height], this.room, slack), ms);
  }

  release(ms) { return this.lens.to(this.lens.home, ms, true); }

  /** size: 처음 튀는 폭 (캔버스 픽셀). 0 이면 안 흔들린다 */
  shake(size, ms) { this.quake = size > 0 ? new Quake(size, ms) : null; this.off = [0, 0]; }

  apply() {
    const [z, x, y] = this.lens.now; this.z = z; this.cx = Math.round(x * z) / z; this.cy = Math.round(y * z) / z;
    this.cam.setZoom(z).centerOn(this.cx + this.off[0] / z, this.cy + this.off[1] / z);
  }

  /** 월드 점 → 화면 비율 0~1 */
  at(x, y) { return [0.5 + ((x - this.cx) * this.z) / this.cam.width, 0.5 + ((y - this.cy) * this.z) / this.cam.height]; }
}

/** 씬을 그 순간 그대로 멈춘다 / 다시 움직인다. update() 는 frozen 이면 바로 돌아가야 한다 */
export function hold(scene, on) { scene.frozen = on; scene.time.paused = on; if (on) scene.tweens.pauseAll(); else scene.tweens.resumeAll(); }
