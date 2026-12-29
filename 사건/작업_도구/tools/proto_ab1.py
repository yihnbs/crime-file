import io
R='/Users/yubin/whiteout/game/frontend/proto3d/js/'
def patch(name, pairs):
    p=R+name; s=io.open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1, (name, s.count(a), a[:110])
        s=s.replace(a,b)
    io.open(p,'w',encoding='utf-8').write(s); print(name,'ok',len(pairs))

# ------------------------------------------------ 조립기: 꼭짓점마다 '시야가 돌 때 기준이 되는 깊이'(az)를 적는다
patch('kit.js', [
 ("const TAU = Math.PI * 2;\n", "const TAU = Math.PI * 2;\n/** 거의 붙어 있는 면끼리는 같은 깊이로 묶는다. 안 그러면 시야가 돌 때 둘 사이가 1픽셀씩 벌어졌다 붙었다 한다 */\nexport const slab = (z) => (z < 60 ? 57 : z > 90.3 && z < 94 ? 92 : Math.round(z / 2) * 2);\n"),
 ("    this.cur = null;\n  }\n", "    this.cur = null;\n    this.anchor = null;   // 시야 기준 깊이. null 이면 꼭짓점마다 자기 깊이를 쓴다 (→ 옆면이 드러난다)\n  }\n\n  /** 이 안에서 만든 것은 통째로 깊이 z 를 따른다. 작은 물건은 이래야 시야가 돌아도 모양이 안 일그러진다 */\n  hold(z, fn) { const keep = this.anchor; if (keep === null) this.anchor = z; fn(); this.anchor = keep; }\n\n  /** 지금 좌표계에서 앞뒤로 얇은 덩어리면 한 깊이로 묶는다 */\n  thin(cz, ez, fn) { if (this.anchor === null && ez < 6.5) this.hold(slab(cz), fn); else fn(); }\n"),
 ("{ p: [], n: [], u: [], c: [], g: [] }", "{ p: [], n: [], u: [], c: [], g: [], a: [] }"),
 ("o.c.push(...k); o.g.push(glow); }", "o.c.push(...k); o.g.push(glow); o.a.push(this.anchor ?? slab(v[i].z)); }"),
 ("  box(x, y, z, w, h, d, m, o = {}) {\n", "  box(x, y, z, w, h, d, m, o = {}) {\n    const e = this.m.elements;\n    this.thin(e[2] * (x + w / 2) + e[6] * (y + h / 2) + e[10] * (z + d / 2) + e[14], Math.abs(e[2] * w) + Math.abs(e[6] * h) + Math.abs(e[10] * d), () => this.block(x, y, z, w, h, d, m, o));\n  }\n\n  block(x, y, z, w, h, d, m, o) {\n"),
 ("  cyl(x, y, z, r0, r1, h, seg, m, o = {}) {\n", "  cyl(x, y, z, r0, r1, h, seg, m, o = {}) {\n    const e = this.m.elements; this.hold(slab(e[2] * x + e[6] * (y + h / 2) + e[10] * z + e[14]), () => this.tube(x, y, z, r0, r1, h, seg, m, o));\n  }\n\n  tube(x, y, z, r0, r1, h, seg, m, o) {\n"),
 ("  ball(x, y, z, rx, ry, rz, tint, o = {}) {\n", "  ball(x, y, z, rx, ry, rz, tint, o = {}) {\n    const e = this.m.elements; this.hold(slab(e[2] * x + e[6] * y + e[10] * z + e[14]), () => this.globe(x, y, z, rx, ry, rz, tint, o));\n  }\n\n  globe(x, y, z, rx, ry, rz, tint, o) {\n"),
 ("  /** 다각형 한 면", """  /**
   * 바닥. 화면 픽셀 한 줄마다 띠 하나로 나눈다. 시야가 돌면 줄마다 정수 픽셀씩만 밀리니까,
   * 그 줄에 서 있는 가구·인물과 늘 같이 움직이고 타일 무늬도 안 뭉개진다 (옛날 격투 게임 바닥과 같은 방식)
   */
  floor(x0, z0, x1, z1, y, R) {
    const { rig } = this.atlas; const c = Math.cos(rig.pitch); const s = Math.sin(rig.pitch); const row = (z) => (y * c - z * s) * rig.ppu; const at = (r) => (y * c - r / rig.ppu) / s;
    const v = (z) => R.v1 + ((R.v0 - R.v1) * (z - z0)) / (z1 - z0); let a = z0;
    for (let r = Math.ceil(row(z0)) - 1; a < z1 - 1e-6; r--) {
      const b = Math.min(z1, at(r)); if (b - a < 1e-6) continue; const F = { u0: R.u0, u1: R.u1, v0: v(b), v1: v(a) }; const from = a;
      this.hold((from + b) / 2, () => this.quad([x0, y, b], [x1, y, b], [x1, y, from], [x0, y, from], F)); a = b;
    }
  }

  /** 다각형 한 면"""),
 ("    g.setAttribute('glow', new THREE.Float32BufferAttribute(o.g, 1));\n", "    g.setAttribute('glow', new THREE.Float32BufferAttribute(o.g, 1));\n    g.setAttribute('az', new THREE.Float32BufferAttribute(o.a, 1));\n"),
])

# ------------------------------------------------ 카메라: 시야 돌리기
patch('rig.js', [
 ("    this.origin = new THREE.Vector2();", "    // 시야가 돈 정도: (기울기, 축이 되는 깊이, ppu, 픽셀 → 클립 좌표). 셰이더가 그대로 받아 쓴다\n    this.sway = new THREE.Vector4(0, 112, ppu, 2 / W); this.turn = 0;\n    this.origin = new THREE.Vector2();"),
 ("  lookAt(x, y, z) {", """  /**
   * 카메라를 옆으로 deg 도 돌아간 자리에서 본 것처럼 그린다 (+면 오른쪽에서).
   * 진짜로 돌리면 가로선이 전부 기울어 계단이 기어 다닌다. 그래서 깊이가 같은 면을 통째로 정수 픽셀만큼 옆으로 민다.
   * 앞뒤 물건이 어긋나고 옆면이 드러나는 건 같은데, 정면 글씨·가로선·인물은 늘 1:1 이다.
   */
  swing(deg) { this.turn = deg; this.sway.x = -Math.tan(THREE.MathUtils.degToRad(deg)); }

  /** 깊이 z 가 지금 옆으로 몇 픽셀 밀려 있나 */
  shift(z) { return Math.floor(this.sway.x * (z - this.sway.y) * this.ppu + 0.5); }

  lookAt(x, y, z) {"""),
 ("return [this.origin.x + v.dot(this.right) * this.ppu,", "return [this.origin.x + v.dot(this.right) * this.ppu + this.shift(z),"),
])

# ------------------------------------------------ 인물
patch('actors.js', [
 ("export function actorMaterial(map, fill) {\n", "export function actorMaterial(map, fill, shift) {\n"),
 ("    s.uniforms.uFill = { value: new THREE.Color(...fill) };\n", "    s.uniforms.uFill = { value: new THREE.Color(...fill) }; s.uniforms.uShift = shift;\n"),
 ("'#include <common>\\nvarying float vSide;').replace('#include <begin_vertex>', '#include <begin_vertex>\\n vSide = position.x;');", "'#include <common>\\nvarying float vSide; uniform float uShift;').replace('#include <begin_vertex>', '#include <begin_vertex>\\n vSide = position.x;').replace('#include <project_vertex>', '#include <project_vertex>\\n gl_Position.x += uShift*2./640.;');"),
 ("  constructor(scene, rig, tex, material, floorMat, atlas, {", "  /** shift: 시야가 돌 때 이 인물이 밀리는 픽셀 (두 재질이 같이 쓰는 유니폼) */\n  constructor(scene, rig, tex, material, floorMat, atlas, shift, {"),
 ("    this.rig = rig; this.pos = { x, z }; this.lift = 0;\n", "    this.rig = rig; this.pos = { x, z }; this.lift = 0; this.shift = shift;\n"),
 ("    this.caster.position.set(x, 0, z); this.blob.position.set(x, 0.22, z);\n  }\n", "    this.caster.position.set(x, 0, z); this.blob.position.set(this.mesh.position.x, 0.22, z); this.follow();\n  }\n\n  /** 시야가 돌면 발밑 바닥 줄과 똑같이 밀린다. 빛·그림자 계산은 원래 자리 그대로 */\n  follow() { this.shift.value = this.rig.shift(this.pos.z); }\n"),
])

# ------------------------------------------------ 후처리: 디더 무늬를 밀린 면에 붙여 둔다
patch('pixel.js', [
 ("uniform sampler3D tLut; uniform bool uPal;", "uniform sampler3D tLut; uniform bool uPal; uniform vec4 uSway; uniform vec3 uCam;"),
 ("  float b = who ? 0. : bayer(p-uOff)*uDither;", f"  // 시야가 돌면 깊이마다 다르게 밀린다. 점 무늬도 같이 밀어야 물건 위에서 헤엄치지 않는다\n  float wz = uCam.x-(gl_FragCoord.y-${{H/2}}.)/uPpu*uCam.y+(600.-d)*uCam.z; int sh = int(floor(uSway.x*(wz-uSway.y)*uPpu+.5));\n  float b = who ? 0. : bayer(p-uOff-ivec2(sh,0))*uDither;"),
 ("tLut: null, uPal: false,", "tLut: null, uPal: false, uSway: new THREE.Vector4(), uCam: new THREE.Vector3(),"),
 ("u.uOff.value.set(rig.origin.x & 3, rig.origin.y & 3);", "u.uOff.value.set(rig.origin.x & 3, rig.origin.y & 3);\n    u.uSway.value.copy(rig.sway); u.uCam.value.set(rig.target.z, Math.sin(rig.pitch), Math.cos(rig.pitch));"),
])
