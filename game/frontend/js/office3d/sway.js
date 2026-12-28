// 걸으면 도는 시야. 형사가 방 왼쪽으로 가면 카메라도 왼쪽으로 돌아가서 가구 옆면이 드러난다.
// looks.js 의 시안에 sway 가 있을 때만 돈다. 게임에 쓰는 시안(ab)에는 없어서 시야가 고정이다.
export class Sway {
  /** max: 방 양 끝에서의 각도(도), pivot: 축이 되는 깊이(z). 이 깊이의 물건은 제자리에 있고 앞뒤가 서로 반대로 어긋난다 */
  constructor(rig, { max = 0, pivot = 100, mid = 160, half = 150 } = {}) {
    Object.assign(this, { rig, max, mid, half, strength: 1 }); rig.sway.y = pivot;
  }

  goal(x) { return Math.max(-1, Math.min(1, (x - this.mid) / this.half)) * this.max * this.strength; }

  /** 바로 그 각도로 (장소에 들어설 때) */
  jump(x) { this.rig.swing(this.goal(x)); }

  /** 한 프레임 따라간다. 처음엔 부드럽게 붙고, 마지막은 질질 끌지 않고 딱 멈춘다. 움직였으면 true */
  step(x, dt) {
    const e = this.goal(x) - this.rig.turn; if (!e) return false;
    const s = Math.max(Math.abs(e) * 6, 0.8) * dt;
    this.rig.swing(Math.abs(e) <= s ? this.goal(x) : this.rig.turn + Math.sign(e) * s); return true;
  }
}
