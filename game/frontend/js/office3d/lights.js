// 방의 조명. 12층 사무실은 손으로 맞춘 그대로(officeLights), 나머지 장소는 looks 의 lights 목록대로(roomLights) 단다.
import * as THREE from 'three';
import { LAMP } from './office.js';
import { SHADOW_LAYER } from './actors.js';

// 그림자 지도마다 골라 그리는 것들. 화면에는 안 보이고 빛만 막는 부품이 여기 산다
export const CEILING_LAYER = 3; export const LID_LAYER = 4; export const WINDOW_LAYER = 5; export const FRONT_LAYER = 7;
/** 빛을 가리는 것의 이름 → 층. room = 방 안의 물건, cast = 인물, ceiling = 천장, lid = 구멍 뚫린 천장, window = 창틀(껍데기), front = 걷어 낸 앞벽 */
const BY = { room: 0, cast: SHADOW_LAYER, ceiling: CEILING_LAYER, lid: LID_LAYER, window: WINDOW_LAYER, front: FRONT_LAYER };

export function officeLights(scene, look, rig) {
  const all = {};
  all.hemi = new THREE.HemisphereLight(...look.hemi); scene.add(all.hemi);
  // 카메라 쪽에서 아주 약하게 받쳐 주는 빛: 의자에 걸린 외투처럼 앞을 보는 면이 새까맣게 뭉치지 않게
  all.front = new THREE.DirectionalLight(...look.front); all.front.position.copy(rig.back).addScaledVector(rig.right, -0.35).multiplyScalar(200); scene.add(all.front);
  // 하얀 블라인드와 책상에 되튄 이사실 안쪽 빛 (그림자 없음)
  all.room = new THREE.PointLight('#e8f0ff', look.room, 92, 1.1); all.room.position.set(258, 45, 79); scene.add(all.room);
  // 이사실 천장 등. 천장을 걷어 낸 모형이라 등은 안 보이고 빛만 방 모양대로 떨어진다
  const top = all.top = new THREE.SpotLight('#eef3ff', look.top, 0, 0.27, 0.2, 0); top.position.set(265, 300, 74); top.target.position.set(265, 0, 75); top.castShadow = true; top.shadow.mapSize.set(1024, 1024);
  Object.assign(top.shadow.camera, { near: 200, far: 330 }); top.shadow.bias = -0.0008; top.shadow.normalBias = 0.4; top.shadow.radius = 2; for (const l of [SHADOW_LAYER, LID_LAYER]) top.shadow.camera.layers.enable(l); scene.add(top, top.target);
  const M = look.moon; const mid = new THREE.Vector3(160, 0, 112);
  const moon = all.moon = new THREE.DirectionalLight(M.color, M.power);
  moon.position.copy(mid).addScaledVector(new THREE.Vector3(...M.from).normalize(), 320); moon.target.position.copy(mid); moon.castShadow = true;
  Object.assign(moon.shadow.camera, { left: -190, right: 190, top: 130, bottom: -130, near: 10, far: 700 }); moon.shadow.mapSize.set(2048, 2048);
  moon.shadow.bias = -0.0006; moon.shadow.normalBias = 0.5; moon.shadow.radius = M.soft;
  moon.shadow.camera.layers.enable(SHADOW_LAYER); if (M.ceiling) moon.shadow.camera.layers.enable(CEILING_LAYER);
  scene.add(moon, moon.target);
  // 창 모양 달빛. 창틀·블라인드·인물만 그림자를 만들고 책상은 무시한다 → 바닥에 창살 무늬가 조각나지 않고 깔린다
  if (look.pane) {
    const w = all.pane = new THREE.DirectionalLight(look.pane.color, look.pane.power); w.position.copy(mid).addScaledVector(new THREE.Vector3(...look.pane.from).normalize(), 320); w.target.position.copy(mid); w.castShadow = true;
    Object.assign(w.shadow.camera, { left: -190, right: 190, top: 130, bottom: -130, near: 10, far: 700 }); w.shadow.mapSize.set(2048, 2048); w.shadow.bias = -0.0006; w.shadow.normalBias = 0.5; w.shadow.radius = 1.2;
    w.shadow.camera.layers.set(WINDOW_LAYER); w.shadow.camera.layers.enable(CEILING_LAYER); w.shadow.camera.layers.enable(SHADOW_LAYER); scene.add(w, w.target);
  }
  all.leds = look.leds.map((d) => {
    const s = new THREE.SpotLight(d.color || '#eef4ff', d.power, 0, d.angle, 0.55, 1.5);
    s.position.set(...d.pos); s.target.position.set(...d.aim); s.castShadow = true; s.shadow.mapSize.set(1024, 1024);
    s.shadow.camera.near = 6; s.shadow.camera.far = 320; s.shadow.bias = -0.0012; s.shadow.normalBias = 0.4; s.shadow.radius = d.soft; s.shadow.camera.layers.enable(SHADOW_LAYER);
    // 등이 자기 스탠드에 가리지 않게 전구를 판 앞에 둔다
    s.position.addScaledVector(new THREE.Vector3(...d.aim).sub(s.position).normalize(), 2.4); scene.add(s, s.target); return s;
  });
  if (look.haze) { const h = look.haze; all.haze = new THREE.PointLight(h.color, h.power, h.reach, 1.1); all.haze.position.set(...h.pos); scene.add(all.haze); }
  // 이 방에서 따뜻한 빛은 백수아 자리 스탠드 하나뿐
  const lamp = all.lamp = new THREE.SpotLight('#ffc284', 92 * look.lamp, 120, 1.18, 0.85, 1.25);
  lamp.position.set(LAMP[0], LAMP[1] - 0.6, LAMP[2]); lamp.target.position.set(LAMP[0] - 2.4, 0, LAMP[2] + 4); lamp.castShadow = true; lamp.shadow.mapSize.set(512, 512);
  lamp.shadow.camera.near = 1; lamp.shadow.bias = -0.002; lamp.shadow.normalBias = 0.3; lamp.shadow.radius = 1.5; lamp.shadow.camera.layers.enable(SHADOW_LAYER);
  all.bounce = new THREE.PointLight('#ffd0a2', 20 * look.lamp, 56, 1); all.bounce.position.set(LAMP[0] - 2, LAMP[1] - 1, LAMP[2] + 9);
  scene.add(lamp, lamp.target, all.bounce);
  // 켜진 모니터의 푸른빛 [x, 높이, z, 세기]
  all.screens = [[62, 21, 110, 1], [100, 20, 110, 0.7], [131, 21, 110, 1.05], [68, 20, 85, 0.75], [132, 19, 82, 0.9]].map(([x, y, z, p]) => { const l = new THREE.PointLight('#5f9dff', 62 * p * look.screens, 52, 1.35); l.position.set(x, y, z); scene.add(l); return l; });
  const server = new THREE.PointLight('#8fd0d8', 30, 46, 1.4); server.position.set(296.6, 21, 148); scene.add(server);   // 서버실 문 유리에서 새는 빛
  return all;
}

/**
 * looks 의 lights 목록대로 단다. 한 줄이 등 하나다.
 *   { kind: 'point', color, power, pos: [x, 높이, z], reach, decay }                   사방으로 퍼지는 빛 (그림자 없음)
 *   { kind: 'spot', color, power, pos, aim, angle, blur, reach, decay, shadow }        갓 달린 등, 스탠드
 *   { kind: 'sun', color, power, from: [빛이 오는 쪽], mid, shadow }                    달빛, 창으로 드는 빛, 가로등
 * shadow: { size, soft, bias, by: ['room', 'cast', 'ceiling', 'window', 'front' …] }   by = 이 빛을 가리는 것 (기본: 방 안의 물건과 인물)
 * name 을 주면 그 이름으로 꺼내 쓸 수 있다 (깜빡이는 TV 불빛처럼 나중에 세기를 바꾸는 등)
 */
export function roomLights(scene, look, rig) {
  const all = { list: [] };
  all.hemi = new THREE.HemisphereLight(...look.hemi); scene.add(all.hemi);
  all.front = new THREE.DirectionalLight(...look.front); all.front.position.copy(rig.back).addScaledVector(rig.right, -0.35).multiplyScalar(200); scene.add(all.front);
  for (const d of look.lights) {
    let l;
    if (d.kind === 'point') { l = new THREE.PointLight(d.color, d.power, d.reach ?? 0, d.decay ?? 1.2); l.position.set(...d.pos); }
    else if (d.kind === 'spot') { l = new THREE.SpotLight(d.color, d.power, d.reach ?? 0, d.angle ?? 0.8, d.blur ?? 0.6, d.decay ?? 1.2); l.position.set(...d.pos); l.target.position.set(...d.aim); scene.add(l.target); }
    else { const mid = new THREE.Vector3(...(d.mid ?? [160, 0, 112])); l = new THREE.DirectionalLight(d.color, d.power); l.position.copy(mid).addScaledVector(new THREE.Vector3(...d.from).normalize(), 320); l.target.position.copy(mid); scene.add(l.target); }
    if (d.shadow && d.kind !== 'point') {
      const s = d.shadow; const c = l.shadow.camera; l.castShadow = true; l.shadow.mapSize.set(s.size ?? 1024, s.size ?? 1024); l.shadow.bias = s.bias ?? (d.kind === 'sun' ? -0.0006 : -0.0012); l.shadow.normalBias = s.normalBias ?? 0.45; l.shadow.radius = s.soft ?? 1.2;
      if (d.kind === 'sun') Object.assign(c, { left: -190, right: 190, top: 130, bottom: -130, near: 10, far: 700 }); else { c.near = s.near ?? 4; c.far = s.far ?? 360; }
      const by = s.by ?? ['room', 'cast']; c.layers.disableAll(); for (const n of by) c.layers.enable(BY[n]);
    }
    scene.add(l); all.list.push(l); if (d.name) all[d.name] = l;
  }
  return all;
}
