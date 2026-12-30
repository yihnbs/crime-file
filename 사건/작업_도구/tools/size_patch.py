# 시야 고정 + 인물 전용 촘촘한 층. python size_patch.py <frontend 폴더>. 바꿀 자리가 정확히 하나가 아니면 아무것도 안 쓰고 멈춘다
import sys; from pathlib import Path
F=Path(sys.argv[1])/'js'; new={}
def edit(name, *pairs):
    t=new.get(name) or (F/name).read_text()
    for a,b in pairs:
        n=t.count(a)
        if n!=1: raise SystemExit(f'{name}: {n}곳 일치 → {a[:90]!r}')
        t=t.replace(a,b)
    new[name]=t

# ---------------------------------------------------------------- 후처리
edit('office3d/pixel.js',
("""// 렌더 순서: 방을 640×360 으로 그림 → 구석 그늘(AO) → 약한 블룸 → 외곽선·색 수 제한 → 화면 크기로 확대
// 인물 픽셀은 알파를 0.5 로 적어 두고(MASK), 외곽선·디더·거친 색 제한에서 뺀다 → 얼굴이 안 뭉개진다.
""","""// 렌더 순서: 방을 640×360 으로 그림 → 구석 그늘(AO) → 약한 블룸 → 외곽선·색 수 제한 ┐
//            인물만 1280×720 으로 그림 → 같은 노출·대비, 디더와 거친 색 제한은 없이 ┴→ 겹쳐서 화면 크기로 확대
// 인물을 방보다 두 배 촘촘하게 그려서, 작게 서 있어도 얼굴이 안 뭉개진다.
"""),
("""export const MASK = 0.5;
export const HOT = 0.88;           // 지금 조사할 수 있는 물건의 표시. 외곽선 단계에서 테두리를 빛낸다
export const VEIL = 0.62;          // 그 물건이 인물 뒤에 가려진 자리. 테두리를 점선으로 비춰 준다
""","""export const FINE = 2;             // 인물 층은 방보다 몇 배 촘촘한가
export const CAST_LAYER = 6;       // 인물 층에 그리는 것들 (인물, 식은땀, 그 앞의 유리)
export const HOT = 0.88;           // 지금 조사할 수 있는 물건의 표시. 외곽선 단계에서 테두리를 빛낸다
"""),
("""const COMPOSE = `${HEAD}
""","""// 색 다루기: 방과 인물이 같이 쓴다. grade = 번지는 빛·노출·색조·비네트·밝은 곳 누르기
const COLOR = `
uniform sampler2D tB1, tB2; uniform float uBloom, uSat, uContrast, uVig, uExposure; uniform vec3 uTint;
vec3 lab(vec3 c){ vec3 m = vec3(dot(c,vec3(.4122214708,.5363325363,.0514459929)), dot(c,vec3(.2119034982,.6806995451,.1073969566)), dot(c,vec3(.0883024619,.2817188376,.6299787005)));
  m = pow(max(m,0.),vec3(1./3.)); return vec3(dot(m,vec3(.2104542553,.7936177850,-.0040720468)), dot(m,vec3(1.9779984951,-2.4285922050,.4505937099)), dot(m,vec3(.0259040371,.7827717662,-.8086757660))); }
vec3 rgb(vec3 c){ vec3 m = vec3(c.x+.3963377774*c.y+.2158037573*c.z, c.x-.1055613458*c.y-.0638541728*c.z, c.x-.0894841775*c.y-1.2914855480*c.z); m = m*m*m;
  return vec3(dot(m,vec3(4.0767416621,-3.3077115913,.2309699292)), dot(m,vec3(-1.2684380046,2.6097574011,-.3413193965)), dot(m,vec3(-.0041960863,-.7034186147,1.7076147010))); }
vec3 srgb(vec3 c){ c = clamp(c,0.,1.); return mix(c*12.92, 1.055*pow(c,vec3(1./2.4))-.055, step(.0031308,c)); }
vec3 grade(vec3 c, float bloom){
  c += (texture(tB1,vUv).rgb*.55 + texture(tB2,vUv).rgb*.75)*uBloom*bloom;
  c *= uExposure*uTint;
  vec2 e = (vUv-.5)*vec2(1.05,1.15); c *= 1.-uVig*smoothstep(.18,.62,dot(e,e)*1.6);
  float m = max(c.r,max(c.g,c.b)); c = mix(c, vec3(m), .5*smoothstep(.7,2.6,m));   // 아주 밝으면 흰 쪽으로 → 스탠드 밑이 불처럼 타지 않는다
  return mix(c, .78+.22*(1.-exp(-(c-.78)/.22)), step(.78,c));         // 밝은 곳만 부드럽게 눌러 준다
}
float contrast(float l){ return clamp((l-.42)*uContrast+.42,0.,1.); }`;

const COMPOSE = `${HEAD}${COLOR}
"""),
("""uniform sampler2D tColor, tDepth, tAO, tB1, tB2;
uniform vec2 uRange; uniform float uPpu, uBloom, uAO, uLevels, uChroma, uDither, uSat, uContrast, uVig, uExposure;
uniform vec3 uTint; uniform ivec2 uOff;""","""uniform sampler2D tColor, tDepth, tAO;
uniform vec2 uRange; uniform float uPpu, uAO, uLevels, uChroma, uDither;
uniform ivec2 uOff;"""),
("""bool actor(ivec2 p){ return texelFetch(tColor, clamp(p, ivec2(0), ivec2(${W - 1},${H - 1})), 0).a < .75; }
vec3 lab(vec3 c){ vec3 m = vec3(dot(c,vec3(.4122214708,.5363325363,.0514459929)), dot(c,vec3(.2119034982,.6806995451,.1073969566)), dot(c,vec3(.0883024619,.2817188376,.6299787005)));
  m = pow(max(m,0.),vec3(1./3.)); return vec3(dot(m,vec3(.2104542553,.7936177850,-.0040720468)), dot(m,vec3(1.9779984951,-2.4285922050,.4505937099)), dot(m,vec3(.0259040371,.7827717662,-.8086757660))); }
vec3 rgb(vec3 c){ vec3 m = vec3(c.x+.3963377774*c.y+.2158037573*c.z, c.x-.1055613458*c.y-.0638541728*c.z, c.x-.0894841775*c.y-1.2914855480*c.z); m = m*m*m;
  return vec3(dot(m,vec3(4.0767416621,-3.3077115913,.2309699292)), dot(m,vec3(-1.2684380046,2.6097574011,-.3413193965)), dot(m,vec3(-.0041960863,-.7034186147,1.7076147010))); }
vec3 srgb(vec3 c){ c = clamp(c,0.,1.); return mix(c*12.92, 1.055*pow(c,vec3(1./2.4))-.055, step(.0031308,c)); }
bool hot(ivec2 p){ float a = texelFetch(tColor, clamp(p, ivec2(0), ivec2(${W - 1},${H - 1})), 0).a; return abs(a-${HOT}) < .05 || abs(a-${VEIL}) < .05; }
""","""bool hot(ivec2 p){ return abs(texelFetch(tColor, clamp(p, ivec2(0), ivec2(${W - 1},${H - 1})), 0).a-${HOT}) < .05; }
"""),
("""vec4 s = texelFetch(tColor,p,0); bool who = s.a < .75; vec3 c = s.rgb;""","""vec3 c = texelFetch(tColor,p,0).rgb;"""),
("""  if (!who) {
    ivec2 N[4]""","""  {
    ivec2 N[4]"""),
("if(d-q[i]>uEdge.x && !actor(p+N[i])) sil = 1.;","if(d-q[i]>uEdge.x) sil = 1.;"),
("바깥 한 칸은 번지는 빛. 인물에 가려진 테두리는 점선\n","바깥 한 칸은 번지는 빛\n"),
("""  if (uGlow > 0. && who) { if (((p.x+p.y)&1) == 0 && !hot(p) && beside(p)) rim = .7; }
  else if (uGlow > 0.) {""","""  if (uGlow > 0.) {"""),
("""  vec3 glow = texture(tB1,vUv).rgb*.55 + texture(tB2,vUv).rgb*.75;
  c += glow*uBloom*(who ? .3 : 1.);
  c *= uExposure*uTint;
  vec2 e = (vUv-.5)*vec2(1.05,1.15); c *= 1.-uVig*smoothstep(.18,.62,dot(e,e)*1.6);
  float m = max(c.r,max(c.g,c.b)); c = mix(c, vec3(m), .5*smoothstep(.7,2.6,m));   // 아주 밝으면 흰 쪽으로 → 스탠드 밑이 불처럼 타지 않는다
  c = mix(c, .78+.22*(1.-exp(-(c-.78)/.22)), step(.78,c));          // 밝은 곳만 부드럽게 눌러 준다
  vec3 L = lab(c);
  L.x = mix(L.x, clamp((L.x-.42)*uContrast+.42,0.,1.), who ? .35 : 1.); L.yz *= uSat;
  // 색 수 제한: 배경은 거칠게(+4×4 디더), 인물은 곱게
  float nl = who ? 72. : uLevels; float nc = who ? 160. : uChroma;
""","""  vec3 L = lab(grade(c, 1.)); L.x = contrast(L.x); L.yz *= uSat;
  // 색 수 제한 (+4×4 디더)
"""),
("float b = who ? 0. : bayer(","float b = bayer("),
("bool pal = uPal && !who;                                          // 배경은 정해 둔 색(팔레트)만 쓴다\n  if (pal) L.x += b*.045; else if (!empty || L.x > .02) { L.x = floor(L.x*nl+.5+b)/nl; L.yz = floor(L.yz*nc+.5+b*.5)/nc; }\n  vec3 f = srgb(rgb(L)); if (pal) f =",
 "if (uPal) L.x += b*.045; else if (!empty || L.x > .02) { L.x = floor(L.x*uLevels+.5+b)/uLevels; L.yz = floor(L.yz*uChroma+.5+b*.5)/uChroma; }\n  vec3 f = srgb(rgb(L)); if (uPal) f =   // 방은 정해 둔 색(팔레트)만 쓴다\n   "),
("if (uView==3) f = glow*uBloom; if (uView==4) f = vec3(who);\n  o = vec4(f,1.);\n}`;","if (uView==3) f = grade(vec3(0.),1.);\n  o = vec4(f, rim > .5 ? 1. : 0.);                                  // 알파 = 빛나는 테두리. 인물 층이 읽는다\n}`;\n\n"
 "// 인물 층. 방과 같은 빛 처리를 하되 도트 그림의 색을 지킨다. 조사할 물건의 테두리가 뒤에 있으면 그 자리를 점선으로 비워서 비쳐 보이게 한다\n"
 "const CAST = `${HEAD}${COLOR}\nuniform sampler2D tCast, tRoom;\nvoid main(){\n  ivec2 p = ivec2(gl_FragCoord.xy); ivec2 q = p/${FINE}; vec4 s = texelFetch(tCast,p,0);\n"
 "  if (s.a <= 0. || (((q.x+q.y)&1) == 0 && texelFetch(tRoom,q,0).a > .5)) { o = vec4(0.); return; }\n"
 "  vec3 L = lab(grade(s.rgb, .3)); L.x = mix(L.x, contrast(L.x), .35); L.yz *= uSat;\n"
 "  L.x = floor(L.x*72.+.5)/72.; L.yz = floor(L.yz*160.+.5)/160.; o = vec4(srgb(rgb(L))*s.a, s.a);\n}`;"),
("""const BLIT = `${HEAD} uniform sampler2D tMap; uniform vec2 uScale, uPush, uEye; uniform float uZoom;
void main(){
  const vec2 S = vec2(${W}.,${H}.); vec2 t = (vUv-.5)*S/uZoom+uEye-uPush; vec2 i = floor(t); vec2 d = t-i-.5; vec2 k = max(uScale*uZoom,1.); vec2 r = .5-.5/k;
  vec2 in01 = step(vec2(0.),t)*step(t,S); o = vec4(texture(tMap, (i+.5+(d-clamp(d,-r,r))*k)/S).rgb*in01.x*in01.y, 1.);
}`;""","""const BLIT = `${HEAD} uniform sampler2D tMap, tCast; uniform vec2 uScale, uPush, uEye; uniform float uZoom;
vec4 dots(sampler2D map, vec2 t, vec2 S, vec2 k){ k = max(k,1.); vec2 i = floor(t); vec2 d = t-i-.5; vec2 r = .5-.5/k; return texture(map, (i+.5+(d-clamp(d,-r,r))*k)/S); }
void main(){
  const vec2 S = vec2(${W}.,${H}.); vec2 t = (vUv-.5)*S/uZoom+uEye-uPush; vec2 k = uScale*uZoom; vec2 in01 = step(vec2(0.),t)*step(t,S);
  vec4 a = dots(tCast, t*${FINE}., S*${FINE}., k/${FINE}.); o = vec4((dots(tMap, t, S, k).rgb*(1.-a.a)+a.rgb)*in01.x*in01.y, 1.);
}`;"""),
("""    const T = (t) => t.texture;
""","""    this.cast = new THREE.WebGLRenderTarget(W * FINE, H * FINE, { type: THREE.HalfFloatType, ...near });
    this.castOut = new THREE.WebGLRenderTarget(W * FINE, H * FINE, { depthBuffer: false });   // 완성된 인물 층 (알파를 곱해 둔 sRGB 값)
    const T = (t) => t.texture;
"""),
("    this.mBlit = pass(BLIT, { tMap: T(this.out),","    this.mCast = pass(CAST, { tCast: T(this.cast), tRoom: T(this.out) });\n    for (const k of ['tB1', 'tB2', 'uBloom', 'uSat', 'uContrast', 'uVig', 'uExposure', 'uTint']) this.mCast.uniforms[k] = this.mCompose.uniforms[k];   // 같은 값을 같이 쓴다\n    this.mBlit = pass(BLIT, { tMap: T(this.out), tCast: T(this.castOut),"),
("""    r.setRenderTarget(this.main); r.render(scene, rig.camera);
""","""    r.setRenderTarget(this.main); r.render(scene, rig.camera);
    r.shadowMap.autoUpdate = false; rig.camera.layers.set(CAST_LAYER); r.setClearAlpha(0);    // 그림자 지도는 방금 그린 것을 같이 쓴다
    r.setRenderTarget(this.cast); r.render(scene, rig.camera); rig.camera.layers.set(0); r.setClearAlpha(1);
"""),
("""    this.draw(this.mCompose, this.out);
""","""    this.draw(this.mCompose, this.out); this.draw(this.mCast, this.castOut);
"""),
("/** 완성된 640×360 그림을 위→아래 순서의 RGBA 로 읽는다 */","/** 완성된 640×360 방 그림(인물 없이)을 위→아래 순서의 RGBA 로 읽는다 */"),
)

# ---------------------------------------------------------------- 인물
edit('office3d/actors.js',
("import { MASK } from './pixel.js';","import { CAST_LAYER, FINE } from './pixel.js';"),
("const CW = 36; const CH = 51;                      // spr_*_sm.png 한 칸","const CW = 60; const CH = 85;                      // spr_*_fine.png 한 칸 (design/art_v2/sprites_fine.py). 인물 층에 1:1 로 그린다\nexport const WIDE = CW / FINE; export const TALL = CH / FINE;   // 화면에서 차지하는 크기 (640×360 픽셀)"),
("""/** 알파에 인물 표시를 적는다 → 후처리가 외곽선과 색 수 제한에서 빼 준다 */
export const mark = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `#include <opaque_fragment>\\n gl_FragColor.a = ${MASK.toFixed(1)};`); };
""","""/** 방의 물건 뒤에 있는 자리는 그리지 않는다. depth: 방의 깊이 그림 (640×360) */
function behind(s, depth) {
  s.uniforms.tRoom = { value: depth };
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\\nuniform highp sampler2D tRoom;')
    .replace('void main() {', `void main() {\\n if (texelFetch(tRoom, ivec2(gl_FragCoord.xy)/${FINE}, 0).r < gl_FragCoord.z-.0005) discard;`);
}
"""),
("""export function actorMaterial(map, fill, shift) {
  const m = new THREE.MeshLambertMaterial({ map, alphaTest: 0.5 });
  m.onBeforeCompile = (s) => {
    s.uniforms.uFill = { value: new THREE.Color(...fill) }; slide(s, shift); mark(s);""","""export function actorMaterial(map, fill, shift, depth) {
  const m = new THREE.MeshLambertMaterial({ map, alphaTest: 0.5, blending: THREE.NoBlending }); const alpha = m.userData.alpha = { value: 1 };
  m.onBeforeCompile = (s) => {
    s.uniforms.uFill = { value: new THREE.Color(...fill) }; s.uniforms.uAlpha = alpha; slide(s, shift); behind(s, depth);"""),
("varying float vSide; uniform vec3 uFill;')","varying float vSide; uniform vec3 uFill; uniform float uAlpha;')\n      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\\n gl_FragColor.a = uAlpha;')"),
("""/** 비쳐 보이는 인물. 알파(인물 표시)를 적지 않고 색만 얹으므로, 뒤에 있는 물건의 외곽선과 빛이 그대로 보인다 */
function ghostOf(m) {
  const g = m.clone(); g.onBeforeCompile = m.onBeforeCompile;
  return Object.assign(g, { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.ConstantAlphaFactor, blendDst: THREE.OneMinusConstantAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
}

""",""),
("this.mesh = new THREE.Mesh(this.geo, material); this.solid = material; this.ghost = ghostOf(material);\n    this.mesh.scale.set(CW / rig.ppu, CH / rig.ppu / Math.cos(rig.pitch), 1);   // 선 채로 기울기만큼 늘려서, 화면에서는 정확히 36×51 픽셀",
 "this.mesh = new THREE.Mesh(this.geo, material); this.mesh.layers.set(CAST_LAYER);\n    this.mesh.scale.set(WIDE / rig.ppu, TALL / rig.ppu / Math.cos(rig.pitch), 1);   // 선 채로 기울기만큼 늘려서, 인물 층에서는 정확히 60×85 픽셀"),
("// 그림자용 판은 실제 키(22×32)로\n    this.cgeo = new THREE.PlaneGeometry(22, 32).translate(0, 16, 0);","// 그림자용 판은 실제 키로\n    this.cgeo = new THREE.PlaneGeometry(18.4, 26.6).translate(0, 13.3, 0);"),
("const w = 17; const d = 9.5;","const w = 14.2; const d = 8;"),
("fade(k) { this.ghost.blendAlpha = 1 - 0.72 * k; this.mesh.material = k > 0 ? this.ghost : this.solid; }","fade(k) { this.mesh.material.userData.alpha.value = 1 - 0.72 * k; }"),
("const u0 = (col * CW) / 108; const u1 = ((col + 1) * CW) / 108; const v1 = 1 - (ROW[row] * CH) / 153; const v0 = 1 - ((ROW[row] + 1) * CH) / 153;","const u0 = col / 3; const u1 = (col + 1) / 3; const v1 = 1 - ROW[row] / 3; const v0 = 1 - (ROW[row] + 1) / 3;"),
("this.rig.snap(x, 0, z, this.mesh.position);","this.rig.snap(x, 0, z, this.mesh.position, FINE);"),
)
edit('office3d/rig.js',
("""  /** 인물의 발 위치를 픽셀 격자에 맞춘다. 그래야 도트 그림의 한 텍셀이 정확히 한 픽셀이 된다 */
  snap(x, y, z, out = new THREE.Vector3()) {
    out.set(x, y, z);
    const a = out.dot(this.right) * this.ppu; const b = out.dot(this.up) * this.ppu;
    out.addScaledVector(this.right, (Math.round(a) - a) / this.ppu);
    out.y += (Math.ceil(b - 1e-4) - b) / this.ppu / Math.cos(this.pitch);""","""  /** 인물의 발 위치를 픽셀 격자에 맞춘다. 그래야 도트 그림의 한 텍셀이 정확히 한 픽셀이 된다. fine: 640×360 의 몇 배 촘촘한 격자인가 */
  snap(x, y, z, out = new THREE.Vector3(), fine = 1) {
    out.set(x, y, z); const n = this.ppu * fine;
    const a = out.dot(this.right) * n; const b = out.dot(this.up) * n;
    out.addScaledVector(this.right, (Math.round(a) - a) / n);
    out.y += (Math.ceil(b - 1e-4) - b) / n / Math.cos(this.pitch);"""),
)
edit('office3d/diorama.js',
("import { PixelPipeline, HOT, VEIL } from './pixel.js';","import { PixelPipeline, HOT, CAST_LAYER } from './pixel.js';"),
("""  // 같은 물건을 인물 위에 표시만 한 번 더 적는다 (색은 안 건드린다). 큰 값만 남기는 섞기라서 인물(0.5) 자리만 바뀐다
  const veil = new THREE.MeshBasicMaterial({ transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.OneFactor, blendEquationAlpha: THREE.MaxEquation });
  veil.onBeforeCompile = (s) => { skew(s, sway); s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `#include <opaque_fragment>\\n gl_FragColor.a = ${VEIL};`); };
""",""),
("room, hot, veil, wallL","room, hot, wallL"),
("spr_${id}_sm.png","spr_${id}_fine.png"),
("actorMaterial(sheets[id], look.fill, shift)","actorMaterial(sheets[id], look.fill, shift, pipe.main.depthTexture)"),
("  const L = lights(scene, look, rig);\n","  const L = lights(scene, look, rig); scene.traverse((o) => { if (o.isLight) o.layers.enable(CAST_LAYER); }); parts.glass?.layers.enable(CAST_LAYER);   // 유리 너머에 서면 인물에도 유리 빛이 덮인다\n"),
("  const veil = new THREE.Mesh(undefined, mat.veil); veil.frustumCulled = veil.visible = false; veil.renderOrder = 7; scene.add(veil);\n",""),
("if (next) { next.material = mat.hot; veil.geometry = next.geometry; } veil.visible = !!next; lit = next;","if (next) next.material = mat.hot; lit = next;"),
("/** 반투명한 것들이 인물 표시(알파)를 지우지 않게 하는 섞기 */","/** 반투명한 것들이 알파(물건 표시, 인물 층의 투명도)를 지우지 않게 하는 섞기 */"),
)
edit('office3d/alive.js',
("import { mark, slide } from './actors.js';","import { slide, TALL, WIDE } from './actors.js';\nimport { CAST_LAYER, FINE } from './pixel.js';"),
("keepMask: 인물 표시를 지우지 않는 섞기","keepMask: 알파를 지우지 않는 섞기"),
("// 식은땀 한 방울. 인물과 같은 도트 크기(화면 1:1)로 세운다","// 식은땀 한 방울. 인물 층에 그린다"),
("{ slide(s, this.shift); mark(s); };","slide(s, this.shift);"),
("drop.name = 'sweat'; scene.add(drop);","drop.name = 'sweat'; drop.layers.set(CAST_LAYER); scene.add(drop);"),
("rig.snap(who.x + 13 / rig.ppu, 0, who.y + 0.2, drop.position);","rig.snap(who.x + (WIDE * 0.36) / rig.ppu, 0, who.y + 0.2, drop.position, FINE);"),
("drop.position.y += (41 - Math.min(f, 2))","drop.position.y += (Math.round(TALL * 0.8) - Math.min(f, 2))"),
)
# ---------------------------------------------------------------- 시야 고정
edit('office3d/looks.js',
("// sway: 걸으면 도는 시야 {max: 방 양 끝에서의 각도(도), pivot: 제자리에 있는 깊이(z)}\n","// sway: (선택) 걸으면 도는 시야 {max: 방 양 끝에서의 각도(도), pivot: 제자리에 있는 깊이(z)}. 없으면 고정. 게임은 고정으로 정했다\n"),
("이사실에서 센 빛이 비스듬히 새고, 걸으면 시야가 돈다","이사실에서 센 빛이 비스듬히 샌다. 시야는 고정"),
("walls: ['wallL', 'wallR'], sway: { max: 12, pivot: 100 },","walls: ['wallL', 'wallR'],"),
)
edit('office3d/sway.js',("// strength 하나로 줄이거나 키우거나(0~2) 끌 수 있다(0). 게임에서는 설정의 sway 값이다.","// looks.js 의 시안에 sway 가 있을 때만 돈다. 게임에 쓰는 시안(ab)에는 없어서 시야가 고정이다."))
s=(F/'settings.js').read_text(); import re
line=[l for l in s.split('\n') if l.strip().startswith('sway:')]; assert len(line)==1
new['settings.js']=s.replace(line[0]+'\n','')
edit('office3d/scene.js',
(" this.sway.strength = settings.get('sway'); settings.on('sway', (v) => { this.sway.strength = v; });",""),
("import { Sway } from './sway.js';","import { Sway } from './sway.js';\nimport { TALL, WIDE } from './actors.js';"),
("const HEAD = 54; ","const HEAD = TALL + 3; "),
("half: 18,","half: WIDE / 2,"),
("[fx - 12, fy - 48, fx + 12, fy]","[fx - WIDE / 3, fy - TALL * 0.94, fx + WIDE / 3, fy]"),
("return [((Math.round(a) - x) * z) / W + 0.5, ((Math.floor(b + 1e-4) - y) * z) / H + 0.5];","return [((Math.round(a * 2) / 2 - x) * z) / W + 0.5, ((Math.floor(b * 2 + 1e-4) / 2 - y) * z) / H + 0.5];"),
)
t=new['office3d/scene.js']
for k in ('talk','close'):
    m=re.search(r"(  %s: \{ zoom: [\d.]+, up: )(\d+)"%k,t); assert m; t=t.replace(m[0],m[1]+str(round(int(m[2])*5/6)))
new['office3d/scene.js']=t
# ---------------------------------------------------------------- 2D
edit('scenes/OfficeScene.js',
("// AI 시트에서 변환한 32px 스프라이트가 있으면 그걸 쓴다 (design/art_v2/sprites_ai.py)\nconst sprOf = (k) => ({ file: `spr_${k}_sm.png`, w: 36, h: 51 });   // 캐릭터 시트 한 칸 (design/art_v2/shrink_sprites.py)","const sprOf = (k) => ({ file: `spr_${k}_fine.png`, w: 60, h: 85 });   // 캐릭터 시트 한 칸 (design/art_v2/sprites_fine.py)"),
("배경 도트는 3픽셀, 인물 도트는 2픽셀이라 안 깨진다","배경 도트는 3픽셀, 인물 도트는 1픽셀이라 안 깨진다"),
("const SPR_SCALE = 2 / ZOOM;","const SPR_SCALE = 1 / ZOOM;"),
("const HEAD = 36; ","const HEAD = 30; "),
("p.y - 1, 15, 5, 0x000000","p.y - 1, 13, 4.4, 0x000000"),
("[me.x - 8, me.y - 33, me.x + 8, me.y]","[me.x - 7, me.y - 27, me.x + 7, me.y]"),
)
t=new['scenes/OfficeScene.js']
for k in ('talk','close'):
    m=re.search(r"(  %s: \{ zoom: [\d.]+, up: )(\d+)"%k,t); assert m; t=t.replace(m[0],m[1]+str(round(int(m[2])*5/6)))
new['scenes/OfficeScene.js']=t
for n,t in new.items(): (F/n).write_text(t); print('고침',n)
# ---------------------------------------------------------------- 사건 현장 조명: 바닥이 하얗게 날아가서 낮췄다
t=(F/'office3d/looks.js').read_text(); head,rest=t.split('  // 무대처럼 정면.',1)
for a,b in [('room: 26, top: 2.4','room: 18, top: 1'),('power: 6000','power: 2200'),('power: 3200','power: 1200')]:
    assert head.count(a)==1,a; head=head.replace(a,b)
(F/'office3d/looks.js').write_text(head+'  // 무대처럼 정면.'+rest); print('조명')
