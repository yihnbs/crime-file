// 도트 인물: 카메라를 보는 판 + 발밑 그림자 + 빛 쪽으로 돌려 드리우는 실시간 그림자
import * as THREE from 'three';
import { CAST_LAYER, FINE } from './pixel.js';
import { blob } from './art.js';

const CW = 60; const CH = 93;                      // spr_*_fine.png 한 칸 (design/art_v2/sprites_tall.py). 인물 층에 1:1 로 그린다
export const WIDE = CW / FINE; export const TALL = CH / FINE;   // 화면에서 차지하는 크기 (640×360 픽셀)
const ROW = { down: 0, side: 1, up: 2 };
export const SHADOW_LAYER = 2;                     // 그림자 지도에만 그리는 것들

/** 시야가 돌 때 이 인물(과 발밑 그늘, 식은땀)을 통째로 shift 픽셀만큼 옆으로 민다 */
export function slide(s, shift) {
  s.uniforms.uShift = shift;
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uShift;').replace('#include <project_vertex>', '#include <project_vertex>\n gl_Position.x += uShift*2./640.;');
}
/** 방의 물건 뒤에 있는 자리는 그리지 않는다. depth: 방의 깊이 그림 (640×360) */
function behind(s, depth) {
  s.uniforms.tRoom = { value: depth };
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform highp sampler2D tRoom;')
    .replace('void main() {', `void main() {\n if (texelFetch(tRoom, ivec2(gl_FragCoord.xy)*textureSize(tRoom,0)/ivec2(1280,720), 0).r < gl_FragCoord.z-.0005) discard;`);
}

/** 인물 재질. 도트 그림의 색은 그대로 두고, 살짝 둥근 법선으로 옆에서 오는 빛만 얹는다 */
export function actorMaterial(map, fill, shift, depth) {
  const m = new THREE.MeshLambertMaterial({ map, alphaTest: 0.5, blending: THREE.NoBlending }); const alpha = m.userData.alpha = { value: 1 }; const dim = m.userData.dim = { value: 1 };
  m.onBeforeCompile = (s) => {
    s.uniforms.uFill = { value: new THREE.Color(...fill) }; s.uniforms.uAlpha = alpha; s.uniforms.uDim = dim; slide(s, shift); behind(s, depth);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vSide;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vSide = position.x;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vSide; uniform vec3 uFill; uniform float uAlpha, uDim;')
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\n gl_FragColor = vec4(gl_FragColor.rgb*uDim, uAlpha);')
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize(vec3(vSide*2.4, .5, .75));')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += diffuseColor.rgb*uFill;');
  };
  return m;
}

/** 그림자를 그릴 때만 판을 빛 쪽으로 돌린다. 안 그러면 옆에서 오는 빛에 실처럼 가는 그림자가 생긴다 */
function casterDepth() {
  const m = new THREE.MeshDepthMaterial();
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <project_vertex>', `
      mat3 toWorld = transpose(mat3(viewMatrix)); vec3 foot = modelMatrix[3].xyz;
      vec3 L = projectionMatrix[3][3] == 1. ? toWorld[2] : -(toWorld*viewMatrix[3].xyz) - foot;
      vec3 f = normalize(vec3(L.x, 1e-4, L.z)); vec3 r = vec3(f.z, 0., -f.x);
      vec4 mvPosition = viewMatrix*vec4(foot + r*position.x + vec3(0., position.y, 0.), 1.); gl_Position = projectionMatrix*mvPosition;`);
  };
  return m;
}

export class Actor {
  /** shift: 시야가 돌 때 이 인물이 밀리는 픽셀 (두 재질이 같이 쓰는 유니폼) */
  constructor(scene, rig, tex, material, floorMat, atlas, shift) {
    this.rig = rig; this.pos = { x: NaN, z: NaN }; this.lift = 0; this.shift = shift;
    this.geo = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0);
    this.mesh = new THREE.Mesh(this.geo, material); this.mesh.layers.set(CAST_LAYER);
    this.mesh.scale.set(WIDE / rig.ppu, TALL / rig.ppu / Math.cos(rig.pitch), 1);   // 선 채로 기울기만큼 늘려서, 인물 층에서는 정확히 60×93 픽셀
    this.mesh.rotation.y = rig.yaw; this.mesh.frustumCulled = false; this.mesh.name = 'actor';
    // 그림자용 판은 실제 키로
    this.cgeo = new THREE.PlaneGeometry(18.4, 29.1).translate(0, 14.55, 0);
    this.caster = new THREE.Mesh(this.cgeo, new THREE.MeshBasicMaterial({ map: tex, alphaTest: 0.5, side: THREE.DoubleSide }));
    this.caster.customDepthMaterial = casterDepth(); this.caster.castShadow = true; this.caster.layers.set(SHADOW_LAYER); this.caster.frustumCulled = false;
    const w = 14.2; const d = 8; const R = atlas.art('blob', Math.round(w * rig.ppu * rig.fine), Math.round(d * rig.ppu * rig.fine * Math.sin(rig.pitch)), blob);
    const g = new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2); g.setAttribute('uv', new THREE.Float32BufferAttribute([R.u0, R.v1, R.u1, R.v1, R.u0, R.v0, R.u1, R.v0], 2));
    g.setAttribute('color', new THREE.Float32BufferAttribute(new Array(12).fill(1), 3));
    this.blob = new THREE.Mesh(g, floorMat); this.blob.rotation.y = rig.yaw; this.blob.renderOrder = 1;
    scene.add(this.mesh, this.caster, this.blob);
  }

  /** js/world.js 의 사람 하나를 보이는 대로 옮긴다. 지난번과 달라졌으면 true */
  pose(p) {
    const flip = p.row === 'side' && p.flip; const lift = p.up ? 1 : 0;   // 숨쉬기: 그림을 늘이지 않고 덩어리째 1픽셀만 올린다
    const turned = p.col !== this.col || p.row !== this.row || flip !== this.flip;
    const moved = p.x !== this.pos.x || p.y !== this.pos.z || lift !== this.lift;
    if (turned) { Object.assign(this, { col: p.col, row: p.row, flip }); this.frame(p.col, p.row, flip); }
    if (moved) { this.lift = lift; this.place(p.x, p.y); }
    this.shift.value = this.rig.shift(p.y);   // 시야가 돌면 발밑 바닥 줄과 똑같이 밀린다. 빛·그림자 계산은 원래 자리 그대로
    return turned || moved;
  }

  /** 이 장소에 지금 있는 사람인가. 없는 사람은 그림자까지 치운다 */
  show(on) { this.mesh.visible = this.caster.visible = this.blob.visible = on; }

  /** 조사할 물건을 가리고 섰을 때 비쳐 보이게. k = 0 그대로 ~ 1 거의 투명 */
  fade(k) { this.mesh.material.userData.alpha.value = 1 - 0.72 * k; }

  /** 모순 조명에서 대상이 아닌 사람을 살짝 어둡게. k = 0 그대로 ~ 1 어둡게 */
  dim(k) { this.mesh.material.userData.dim.value = 1 - 0.5 * k; }

  frame(col, row, flip) {
    const u0 = col / 3; const u1 = (col + 1) / 3; const v1 = 1 - ROW[row] / 3; const v0 = 1 - (ROW[row] + 1) / 3;
    const [a, b] = flip ? [u1, u0] : [u0, u1];
    for (const g of [this.geo, this.cgeo]) { g.attributes.uv.array.set([a, v1, b, v1, a, v0, b, v0]); g.attributes.uv.needsUpdate = true; }
  }

  place(x, z) {
    this.pos = { x, z };
    this.rig.snap(x, 0, z, this.mesh.position, FINE); this.mesh.position.y += this.lift / this.rig.ppu / Math.cos(this.rig.pitch);
    this.caster.position.set(x, 0, z); this.blob.position.set(this.mesh.position.x, 0.22, z);
  }
}
