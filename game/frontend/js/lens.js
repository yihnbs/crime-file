// 카메라가 대상에게 다가갔다가 돌아오는 움직임. 3D(완성된 그림을 확대)와 2D(Phaser 카메라)가 같이 쓴다.
// 목표는 [배율, 가운데 x, 가운데 y] 를 돌려주는 함수다. 그래서 대상이 움직이거나 시야가 돌아도 저절로 따라간다.
const OUT = (t) => 1 - (1 - t) ** 3;                                  // 휙 다가가서 사뿐히 멈춘다
const SOFT = (t) => (t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) ** 2);     // 천천히 떠나서 천천히 닿는다

export class Lens {
  /** home: 아무 데도 다가가지 않았을 때의 목표 */
  constructor(home) { this.home = home; this.finish = null; this.reset(); }

  /** 바로 제자리로 (장소에 들어설 때) */
  reset() { this.finish?.(); this.aim = this.home; this.t = 1; this.now = this.home(); }

  /** 지금 자리에서 목표까지 ms 동안 간다. 도착하면 끝나는 Promise. 가는 도중에 또 부르면 거기서부터 새 목표로 간다 */
  to(aim, ms, soft = false) {
    this.finish?.(); Object.assign(this, { aim, from: this.now, t: 0, len: ms / 1000, ease: soft ? SOFT : OUT });
    return new Promise((r) => {
      let late = 0; const end = () => { clearTimeout(late); if (this.finish === end) this.finish = null; r(); };
      late = setTimeout(end, ms + 150); this.finish = end;            // 그리기가 멈춰 있어도(까만 화면, 가려진 탭) 기다리는 쪽은 풀어 준다
    });
  }

  /** 한 프레임. 보는 자리가 달라졌으면 true */
  step(dt) {
    const was = this.now; const goal = this.aim();
    if (this.t < 1) {
      this.t = Math.min(1, this.t + dt / this.len); const k = this.ease(this.t);
      this.now = this.t < 1 ? goal.map((v, i) => this.from[i] + (v - this.from[i]) * k) : goal;
      if (this.t >= 1) this.finish?.();
    } else this.now = goal;
    return this.now.some((v, i) => v !== was[i]);
  }
}

/** 점 (x, y) 가 화면의 (sx, sy) 자리(0~1)에 오는 목표. view: 배율 1일 때 보이는 크기, room: 그림 크기,
 *  slack: 그림 바깥의 까만 곳을 [옆, 위, 아래] 로 이만큼까지만 보여 준다 (아래는 대화창이 덮어서 넉넉해도 된다) */
export function frame(z, x, y, sx, sy, view, room, [side, top, bottom]) {
  const hold = (v, half, size, a, b) => (half - a > size - half + b ? size / 2 : Math.max(half - a, Math.min(size - half + b, v)));
  const w = view[0] / z; const h = view[1] / z;
  return [z, hold(x + (0.5 - sx) * w, w / 2, room[0], side, side), hold(y + (0.5 - sy) * h, h / 2, room[1], top, bottom)];
}

/** 네모 a [x0, y0, x1, y1] 가 네모 b 에 가려진 비율 0~1. 형사가 조사할 물건을 가리고 섰는지 볼 때 쓴다 */
export function hidden(a, b) {
  const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]); const h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
  return w > 0 && h > 0 ? (w * h) / ((a[2] - a[0]) * (a[3] - a[1])) : 0;
}

/** 0~1 사이를 정해진 시간에 고르게 오가는 값 (비쳐 보이기, 어두워지기) */
export class Fade {
  constructor() { this.v = this.goal = 0; this.speed = 1; }
  reset() { this.v = this.goal = 0; }
  to(goal, ms) { this.goal = goal; this.speed = 1000 / ms; }
  /** 한 프레임. 값이 달라졌으면 true */
  step(dt) { const d = this.goal - this.v; if (!d) return false; this.v = Math.abs(d) <= dt * this.speed ? this.goal : this.v + Math.sign(d) * dt * this.speed; return true; }
}

/** 흔들림. 정수 픽셀로만 튀고 갈수록 잦아든다 */
export class Quake {
  /** size: 처음 튀는 폭 (픽셀) */
  constructor(size, ms) { this.size = size; this.left = this.len = ms / 1000; this.sign = 1; this.tick = 0; this.at = null; }
  /** 이번 프레임에 밀린 [가로, 세로]. 끝나면 null */
  step(dt) {
    this.left -= dt; this.tick -= dt; if (this.left <= 0) return null;
    if (this.tick <= 0) { this.tick = 0.03; this.sign = -this.sign; const a = this.size * (this.left / this.len) ** 1.5; this.at = [Math.round(this.sign * a * (0.7 + Math.random() * 0.3)), Math.round((Math.random() * 2 - 1) * a * 0.6)]; }
    return this.at;
  }
}
