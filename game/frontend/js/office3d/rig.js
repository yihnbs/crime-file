// 기울어진 직교 카메라. 늘 화면 픽셀 한 칸 단위로만 움직여서 화면이 떨리지 않는다.
import * as THREE from 'three';

export const W = 640;
export const H = 360;

export class Rig {
  /** yaw: 좌우 회전(도, +면 카메라가 오른쪽), pitch: 내려다보는 각(도), ppu: 월드 1단위 = 화면 몇 픽셀 */
  constructor({ yaw, pitch, ppu, target, toon = null }) {
    const t = THREE.MathUtils.degToRad(yaw); const p = THREE.MathUtils.degToRad(pitch);
    this.yaw = t; this.pitch = p; this.ppu = ppu;
    this.fine = toon ? 2 : 1;            // 방을 640×360 의 몇 배로 촘촘하게 그리나. 2 면 방의 도트가 인물 도트와 같은 크기다
    this.toon = toon;                    // 도트식 채색: 빛을 단계로 끊고 무늬에서 자잘한 점을 뺀다 (LOOK 의 toon)
    this.right = new THREE.Vector3(Math.cos(t), 0, -Math.sin(t));
    this.up = new THREE.Vector3(-Math.sin(t) * Math.sin(p), Math.cos(p), -Math.cos(t) * Math.sin(p));
    this.back = new THREE.Vector3(Math.sin(t) * Math.cos(p), Math.sin(p), Math.cos(t) * Math.cos(p));   // 방 → 카메라 방향
    this.camera = new THREE.OrthographicCamera(-W / 2 / ppu, W / 2 / ppu, H / 2 / ppu, -H / 2 / ppu, 1, 1400);
    this.target = new THREE.Vector3();
    // 시야가 돈 정도: (기울기, 축이 되는 깊이, ppu, 픽셀 → 클립 좌표). 셰이더가 그대로 받아 쓴다
    this.sway = new THREE.Vector4(0, 112, ppu, 2 / W); this.turn = 0;
    this.origin = new THREE.Vector2();   // 월드 원점이 화면에서 몇 픽셀째인지 (디더 무늬를 월드에 붙이는 데 쓴다)
    this.lookAt(...target);
  }

  /**
   * 카메라를 옆으로 deg 도 돌아간 자리에서 본 것처럼 그린다 (+면 오른쪽에서).
   * 진짜로 돌리면 가로선이 전부 기울어 계단이 기어 다닌다. 그래서 깊이가 같은 면을 통째로 정수 픽셀만큼 옆으로 민다.
   * 앞뒤 물건이 어긋나고 옆면이 드러나는 건 같은데, 정면 글씨·가로선·인물은 늘 1:1 이다.
   */
  swing(deg) { this.turn = deg; this.sway.x = -Math.tan(THREE.MathUtils.degToRad(deg)); }

  /** 깊이 z 가 지금 옆으로 몇 픽셀 밀려 있나 */
  shift(z) { return Math.floor(this.sway.x * (z - this.sway.y) * this.ppu + 0.5); }

  lookAt(x, y, z) {
    const g = new THREE.Vector3(x, y, z);
    const a = Math.round(g.dot(this.right) * this.ppu); const b = Math.round(g.dot(this.up) * this.ppu);
    this.origin.set(W / 2 - a, H / 2 - b);
    // 화면에 나란한 두 방향만 픽셀에 맞춘다. 깊이 방향은 그림에 영향이 없다
    this.target.copy(g).addScaledVector(this.right, a / this.ppu - g.dot(this.right)).addScaledVector(this.up, b / this.ppu - g.dot(this.up));
    this.camera.position.copy(this.target).addScaledVector(this.back, 600);
    this.camera.up.set(0, 1, 0);
    this.camera.lookAt(this.target);
    this.camera.updateMatrixWorld();
  }

  /** 월드 점 → 내부 화면 픽셀 (왼쪽 위가 0,0) */
  project(x, y, z) {
    const v = new THREE.Vector3(x, y, z);
    return [this.origin.x + v.dot(this.right) * this.ppu + this.shift(z), H - (this.origin.y + v.dot(this.up) * this.ppu)];
  }

  /** 인물의 발 위치를 픽셀 격자에 맞춘다. 그래야 도트 그림의 한 텍셀이 정확히 한 픽셀이 된다. fine: 640×360 의 몇 배 촘촘한 격자인가 */
  snap(x, y, z, out = new THREE.Vector3(), fine = 1) {
    out.set(x, y, z); const n = this.ppu * fine;
    const a = out.dot(this.right) * n; const b = out.dot(this.up) * n;
    out.addScaledVector(this.right, (Math.round(a) - a) / n);
    out.y += (Math.ceil(b - 1e-4) - b) / n / Math.cos(this.pitch);
    return out;
  }
}
