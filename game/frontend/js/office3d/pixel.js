// 렌더 순서: 방을 640×360 으로 그림 → 구석 그늘(AO) → 약한 블룸 → 외곽선·색 수 제한 ┐
//            인물만 1280×720 으로 그림 → 같은 노출·대비, 디더와 거친 색 제한은 없이 ┴→ 겹쳐서 화면 크기로 확대
// 인물을 방보다 두 배 촘촘하게 그려서, 작게 서 있어도 얼굴이 안 뭉개진다.
import * as THREE from 'three';
import { W, H } from './rig.js';

export const FINE = 2;             // 인물 층은 방보다 몇 배 촘촘한가
export const CAST_LAYER = 6;       // 인물 층에 그리는 것들 (인물, 식은땀, 그 앞의 유리)
export const HOT = 0.88;           // 지금 조사할 수 있는 물건의 표시. 외곽선 단계에서 테두리를 빛낸다

const VERT = `in vec3 position; out vec2 vUv; void main(){ vUv = position.xy*.5+.5; gl_Position = vec4(position.xy,0.,1.); }`;
const HEAD = `precision highp float; precision highp int; precision highp sampler3D; in vec2 vUv; out vec4 o;`;

const AO = `${HEAD}
uniform sampler2D tDepth; uniform vec2 uRange; uniform float uPpu, uRadius;
float dist(ivec2 p){ return uRange.x + texelFetch(tDepth, clamp(p, ivec2(0), textureSize(tDepth,0)-1), 0).r*(uRange.y-uRange.x); }
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy); float d = dist(p);
  if (d > uRange.y-1.) { o = vec4(1.); return; }
  float l=dist(p-ivec2(1,0)), r=dist(p+ivec2(1,0)), b=dist(p-ivec2(0,1)), t=dist(p+ivec2(0,1));
  float dx = abs(r-d)<abs(d-l) ? r-d : d-l; float dy = abs(t-d)<abs(d-b) ? t-d : d-b;
  vec3 n = normalize(cross(vec3(1./uPpu,0.,-dx), vec3(0.,1./uPpu,-dy)));
  float occ = 0.;
  for (int i=0;i<16;i++){
    float a = float(i)*.3927*2. + (i>7 ? .39 : 0.); float rad = (i>7 ? 1. : .42)*uRadius*uPpu;
    ivec2 q = ivec2(round(vec2(cos(a),sin(a))*rad));
    vec3 v = vec3(vec2(q)/uPpu, -(dist(p+q)-d)); float L = length(v);
    occ += max(dot(n,v)/L-.1, 0.)*(1.-smoothstep(uRadius*.9, uRadius*2.2, L));
  }
  o = vec4(1.-clamp(occ/16.*2.1,0.,1.));
}`;

const BRIGHT = `${HEAD}
uniform sampler2D tMap; uniform float uThr;
void main(){ ivec2 p = ivec2(gl_FragCoord.xy)*2; vec3 c=vec3(0.);
  for(int i=0;i<4;i++){ vec4 s = texelFetch(tMap,p+ivec2(i&1,i>>1),0); c += min(max(s.rgb-uThr,0.),vec3(3.))*step(.75,s.a); }
  o = vec4(c*.25,1.); }`;

const BLUR = `${HEAD}
uniform sampler2D tMap; uniform vec2 uDir;
void main(){ vec3 c = texture(tMap,vUv).rgb*.227; float w[4]=float[4](.194,.121,.054,.016);
  for(int i=0;i<4;i++){ vec2 q=uDir*float(i+1); c += (texture(tMap,vUv+q).rgb+texture(tMap,vUv-q).rgb)*w[i]; }
  o = vec4(c,1.); }`;

// 색 다루기: 방과 인물이 같이 쓴다. grade = 번지는 빛·노출·색조·비네트·밝은 곳 누르기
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
uniform sampler2D tColor, tDepth, tAO;
uniform vec2 uRange; uniform float uPpu, uAO, uLevels, uChroma, uDither;
uniform ivec2 uOff; uniform vec2 uEdge; uniform int uView; uniform sampler3D tLut; uniform bool uPal; uniform vec4 uSway; uniform vec3 uCam; uniform float uGlow, uDark, uK; uniform vec2 uPool; uniform bool uToon;
float dist(ivec2 p){ return uRange.x + texelFetch(tDepth, clamp(p, ivec2(0), textureSize(tDepth,0)-1), 0).r*(uRange.y-uRange.x); }
bool hot(ivec2 p){ return abs(texelFetch(tColor, clamp(p, ivec2(0), textureSize(tDepth,0)-1), 0).a-${HOT}) < .05; }
bool beside(ivec2 p){ return hot(p+ivec2(1,0))||hot(p-ivec2(1,0))||hot(p+ivec2(0,1))||hot(p-ivec2(0,1)); }
float bayer(ivec2 p){ p &= 3; int v[16]=int[16](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5); return (float(v[p.y*4+p.x])+.5)/16.-.5; }
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy); vec3 c = texelFetch(tColor,p,0).rgb;
  float d = dist(p); bool empty = d > uRange.y-1.;
  float sil = 0., ridge = 0., groove = 0.; ivec2 near = p;
  {
    ivec2 N[4]=ivec2[4](ivec2(-1,0),ivec2(1,0),ivec2(0,-1),ivec2(0,1)); float q[4];
    for(int i=0;i<4;i++){ q[i]=dist(p+N[i]); if(d-q[i]>uEdge.x) { if(sil<.5||q[i]<dist(near)) near = p+N[i]; sil = 1.; } }
    float T = uEdge.y/uPpu;
    if (abs(q[0]-d)<uEdge.x*1.5 && abs(q[1]-d)<uEdge.x*1.5) { float k=q[0]+q[1]-2.*d; if(k>T) ridge=1.; if(k<-T) groove=1.; }
    if (abs(q[2]-d)<uEdge.x*1.5 && abs(q[3]-d)<uEdge.x*1.5) { float k=q[2]+q[3]-2.*d; if(k>T) ridge=1.; if(k<-T) groove=1.; }
    // 도트식: 그늘은 두 단계로 끊고, 외곽선은 앞에 있는 물건의 색을 어둡고 푸르게 눌러서 1도트로 긋는다
    if (uToon) { float a = texelFetch(tAO,p,0).r; c *= a > .3 ? vec3(1.) : vec3(.62,.68,.8);
      if (sil > .5) c = texelFetch(tColor,near,0).rgb*vec3(.13,.15,.24)+vec3(.004,.005,.012); else c *= 1.+.3*ridge-.34*groove*(1.-ridge);
    } else if (!empty) {
      c *= mix(1., texelFetch(tAO,p,0).r, uAO);
      c *= 1. + .42*ridge*(1.-sil) - .22*groove*(1.-ridge);
      c *= 1. - .62*sil;
    }
  }
  // 조사할 물건: 안쪽은 아주 살짝 밝게, 바깥 한 칸은 밝은 테두리, 그 바깥 한 칸은 번지는 빛
  float rim = 0.;
  if (uGlow > 0.) {
    if (hot(p)) c = c*(1.+.3*uGlow)+.012*uGlow;
    else if (beside(p)) rim = .85;
    else if (hot(p+ivec2(2,0))||hot(p-ivec2(2,0))||hot(p+ivec2(0,2))||hot(p-ivec2(0,2))||hot(p+1)||hot(p-1)||hot(p+ivec2(1,-1))||hot(p+ivec2(-1,1))) rim = .24;
  }
  vec3 L = lab(grade(c, 1.)); L.x = contrast(L.x); L.yz *= uSat;
  // 모순 조명: 대상의 발밑(uPool)만 남기고 방을 어둡게. 어두워지기만 하니까 하얗게 날아가지 않는다
  float pool = 1.-smoothstep(.25,1.,length((vec2(p)/uK-uPool)/vec2(44.,20.))); L.x *= 1.-uDark*(.62-.5*pool); L.yz *= 1.-uDark*.3*(1.-pool);
  // 색 수 제한 (+4×4 디더)
  // 시야가 돌면 깊이마다 다르게 밀린다. 점 무늬도 같이 밀어야 물건 위에서 헤엄치지 않는다
  float wz = uCam.x-(gl_FragCoord.y-${H/2}.*uK)/uPpu*uCam.y+(600.-d)*uCam.z; int sh = int(floor(uSway.x*(wz-uSway.y)*uPpu+.5));
  float b = bayer(p-uOff-ivec2(sh,0))*uDither;
  if (uPal) L.x += b*.045; else if (!empty || L.x > .02) { L.x = floor(L.x*uLevels+.5+b)/uLevels; L.yz = floor(L.yz*uChroma+.5+b*.5)/uChroma; }
  vec3 f = srgb(rgb(L)); if (uPal) f =   // 방은 정해 둔 색(팔레트)만 쓴다
    empty && L.x < .03 ? vec3(0.) : texelFetch(tLut, ivec3(f*63.+.5), 0).rgb;
  f = mix(f, mix(vec3(1.,.94,.82), vec3(1.,.62,.12), smoothstep(.55,.8,dot(f,vec3(.3,.6,.1)))), rim*uGlow);   // 하얗게 밝은 사건 현장에서는 호박색 테두리라야 보인다
  if (uView==1) f = texelFetch(tAO,p,0).rrr; if (uView==2) f = vec3(sil,ridge,groove); if (uView==3) f = grade(vec3(0.),1.);
  o = vec4(f, rim > .5 ? 1. : 0.);                                  // 알파 = 빛나는 테두리. 인물 층이 읽는다
}`;

// 인물 층. 방과 같은 빛 처리를 하되 도트 그림의 색을 지킨다. 조사할 물건의 테두리가 뒤에 있으면 그 자리를 점선으로 비워서 비쳐 보이게 한다
const CAST = `${HEAD}${COLOR}
uniform sampler2D tCast, tRoom;
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy); ivec2 q = p*textureSize(tRoom,0)/textureSize(tCast,0); vec4 s = texelFetch(tCast,p,0);
  if (s.a <= 0. || (((q.x+q.y)&1) == 0 && texelFetch(tRoom,q,0).a > .5)) { o = vec4(0.); return; }
  vec3 L = lab(grade(s.rgb, .3)); L.x = mix(L.x, contrast(L.x), .35); L.yz *= uSat;
  L.x = floor(L.x*72.+.5)/72.; L.yz = floor(L.yz*160.+.5)/160.; o = vec4(srgb(rgb(L))*s.a, s.a);
}`;

// 확대. 창이 640×360 의 정수배면 그대로 최근접이다. 정수배가 아닐 때 최근접만 쓰면 도트가 2칸짜리·3칸짜리로 들쭉날쭉해져서
// 시야가 돌 때 지글거린다 → 도트 경계의 화면 픽셀 하나만 옆 도트와 섞어서 도트 크기를 고르게 한다
// uZoom·uEye: 카메라가 다가가는 연출. 완성된 그림의 uEye 자리를 가운데 놓고 uZoom 배로 본다 (방을 다시 그리지 않아서 색과 도트가 그대로다)
const BLIT = `${HEAD} uniform sampler2D tMap, tCast; uniform vec2 uScale, uPush, uEye; uniform float uZoom;
vec4 dots(sampler2D map, vec2 t, vec2 S, vec2 k){ k = max(k,1.); vec2 i = floor(t); vec2 d = t-i-.5; vec2 r = .5-.5/k; return texture(map, (i+.5+(d-clamp(d,-r,r))*k)/S); }
void main(){
  const vec2 S = vec2(${W}.,${H}.); vec2 t = (vUv-.5)*S/uZoom+uEye-uPush; vec2 k = uScale*uZoom; vec2 in01 = step(vec2(0.),t)*step(t,S);
  vec4 a = dots(tCast, t*${FINE}., S*${FINE}., k/${FINE}.); float K = float(textureSize(tMap,0).x)/S.x; o = vec4((dots(tMap, t*K, S*K, k/K).rgb*(1.-a.a)+a.rgb)*in01.x*in01.y, 1.);
}`;

const pass = (frag, uniforms) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: frag, uniforms: Object.fromEntries(Object.entries(uniforms).map(([k, v]) => [k, { value: v }])), depthTest: false, depthWrite: false, blending: THREE.NoBlending });

/** sRGB(0~1) → OKLab. 셰이더의 lab() 과 같은 식 */
export function oklab(r, g, b) {
  const f = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); const [x, y, z] = [f(r), f(g), f(b)];
  const l = Math.cbrt(0.4122214708 * x + 0.5363325363 * y + 0.0514459929 * z); const m = Math.cbrt(0.2119034982 * x + 0.6806995451 * y + 0.1073969566 * z); const s = Math.cbrt(0.0883024619 * x + 0.2817188376 * y + 0.6299787005 * z);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}

export class PixelPipeline {
  constructor(canvas) {
    this.k = 1;
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance' });
    r.setPixelRatio(1); r.autoClear = true; r.setClearColor(0x000000, 1); r.info.autoReset = false;
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    const half = { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter };
    const near = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter };
    const depth = new THREE.DepthTexture(W, H, THREE.UnsignedInt248Type); depth.format = THREE.DepthStencilFormat;
    this.main = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, ...near, stencilBuffer: true, depthTexture: depth });
    this.ao = new THREE.WebGLRenderTarget(W, H, { format: THREE.RedFormat, depthBuffer: false, ...near });
    this.b1 = [0, 1].map(() => new THREE.WebGLRenderTarget(W / 2, H / 2, half));
    this.b2 = [0, 1].map(() => new THREE.WebGLRenderTarget(W / 4, H / 4, half));
    this.out = new THREE.WebGLRenderTarget(W, H, { depthBuffer: false });   // 완성된 640×360 그림 (sRGB 값)
    this.cast = new THREE.WebGLRenderTarget(W * FINE, H * FINE, { type: THREE.HalfFloatType, ...near });
    this.castOut = new THREE.WebGLRenderTarget(W * FINE, H * FINE, { depthBuffer: false });   // 완성된 인물 층 (알파를 곱해 둔 sRGB 값)
    const T = (t) => t.texture;
    this.mAO = pass(AO, { tDepth: depth, uRange: new THREE.Vector2(1, 1400), uPpu: 1, uRadius: 9 });
    this.mBright = pass(BRIGHT, { tMap: T(this.main), uThr: 0.9 });
    this.mBlur = pass(BLUR, { tMap: null, uDir: new THREE.Vector2() });
    this.mCompose = pass(COMPOSE, {
      tColor: T(this.main), tDepth: depth, tAO: T(this.ao), tB1: T(this.b1[0]), tB2: T(this.b2[0]), uRange: new THREE.Vector2(1, 1400),
      uPpu: 1, uBloom: 0.5, uAO: 0.8, uLevels: 30, uChroma: 64, uDither: 0.7, uSat: 1, uContrast: 1, uVig: 0.5, uExposure: 1,
      uTint: new THREE.Color(1, 1, 1), uOff: new THREE.Vector2(), uEdge: new THREE.Vector2(3, 1.05), uView: 0, tLut: null, uPal: false, uSway: new THREE.Vector4(), uCam: new THREE.Vector3(), uGlow: 0, uDark: 0, uPool: new THREE.Vector2(), uK: 1, uToon: false,
    });
    this.mCast = pass(CAST, { tCast: T(this.cast), tRoom: T(this.out) });
    for (const k of ['tB1', 'tB2', 'uBloom', 'uSat', 'uContrast', 'uVig', 'uExposure', 'uTint']) this.mCast.uniforms[k] = this.mCompose.uniforms[k];   // 같은 값을 같이 쓴다
    this.mBlit = pass(BLIT, { tMap: T(this.out), tCast: T(this.castOut), uScale: new THREE.Vector2(1, 1), uPush: new THREE.Vector2(), uZoom: 1, uEye: new THREE.Vector2(W / 2, H / 2) });
    const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    this.quad = new THREE.Mesh(tri, this.mBlit); this.quad.frustumCulled = false;
    this.stage = new THREE.Scene(); this.stage.add(this.quad); this.flat = new THREE.Camera();
  }

  /** 방을 640×360 의 k 배로 촘촘하게 그린다 (rig.fine). toon: 도트식 채색을 켠다 */
  fine(k, toon) {
    const u = this.mCompose.uniforms; u.uK.value = k; u.uToon.value = !!toon; u.uEdge.value.set(toon?.edge ?? 3, 1.05); if (k === this.k) return;
    this.k = k; for (const [t, n] of [[this.main, 1], [this.ao, 1], [this.out, 1], [this.b1[0], 2], [this.b1[1], 2], [this.b2[0], 4], [this.b2[1], 4]]) t.setSize((W * k) / n, (H * k) / n);
  }

  draw(mat, target) { this.quad.material = mat; this.renderer.setRenderTarget(target); this.renderer.render(this.stage, this.flat); }

  /** 시안의 후처리 값 적용 */
  grade(g) {
    const u = this.mCompose.uniforms;
    for (const [k, v] of Object.entries(g)) { if (k === 'uTint') u.uTint.value.setRGB(...v); else if (k === 'uThr') this.mBright.uniforms.uThr.value = v; else if (k === 'uRadius') this.mAO.uniforms.uRadius.value = v; else u[k].value = v; }
  }

  /** 배경 팔레트(hex 목록). 어떤 색이 어느 팔레트 색이 될지 64³ 표로 미리 만들어 둔다 (방마다 한 번만). null 이면 끈다. ready: 표만 만들어 두고 지금 화면의 색은 건드리지 않는다 */
  palette(list, ready = false) {
    const u = this.mCompose.uniforms; if (!ready) u.uPal.value = !!list; if (!list) return;
    this.luts ||= new Map(); if (this.luts.has(list)) { if (!ready) u.tLut.value = this.luts.get(list); return; }
    const N = 64; const P = list.map((h) => { const v = parseInt(h.slice(1), 16); const c = [v >> 16, (v >> 8) & 255, v & 255]; return { c, l: oklab(c[0] / 255, c[1] / 255, c[2] / 255) }; });
    const d = new Uint8Array(N * N * N * 4); let i = 0;
    for (let b = 0; b < N; b++) for (let g = 0; g < N; g++) for (let r = 0; r < N; r++) {
      const [x, y, z] = oklab(r / 63, g / 63, b / 63); let best = 9; let q = P[0];
      for (const p of P) { const e = (p.l[0] - x) ** 2 + 5 * ((p.l[1] - y) ** 2 + (p.l[2] - z) ** 2); if (e < best) { best = e; q = p; } }
      d[i++] = q.c[0]; d[i++] = q.c[1]; d[i++] = q.c[2]; d[i++] = 255;
    }
    const t = new THREE.Data3DTexture(d, N, N, N); t.minFilter = t.magFilter = THREE.NearestFilter; t.unpackAlignment = 1; t.needsUpdate = true; if (!ready) u.tLut.value = t; this.luts.set(list, t);
  }

  render(scene, rig) {
    const r = this.renderer; r.info.reset();
    r.shadowMap.autoUpdate = true;
    r.setRenderTarget(this.main); r.render(scene, rig.camera);
    r.shadowMap.autoUpdate = false; rig.camera.layers.set(CAST_LAYER); r.setClearAlpha(0);    // 그림자 지도는 방금 그린 것을 같이 쓴다
    r.setRenderTarget(this.cast); r.render(scene, rig.camera); rig.camera.layers.set(0); r.setClearAlpha(1);
    const shadows = r.shadowMap.enabled; r.shadowMap.enabled = false;
    const { near, far } = rig.camera;
    this.mAO.uniforms.uRange.value.set(near, far); this.mAO.uniforms.uPpu.value = rig.ppu * this.k; this.draw(this.mAO, this.ao);
    this.draw(this.mBright, this.b1[0]);
    this.blur(this.b1, (W * this.k) / 2, (H * this.k) / 2, 1.0);
    this.mBlur.uniforms.tMap.value = this.b1[0].texture; this.mBlur.uniforms.uDir.value.set(0, 0); this.draw(this.mBlur, this.b2[0]);
    this.blur(this.b2, (W * this.k) / 4, (H * this.k) / 4, 1.6);
    const u = this.mCompose.uniforms;
    u.uRange.value.set(near, far); u.uPpu.value = rig.ppu * this.k; u.uOff.value.set(rig.origin.x & 3, rig.origin.y & 3);
    u.uSway.value.copy(rig.sway); u.uCam.value.set(rig.target.z, Math.sin(rig.pitch), Math.cos(rig.pitch));
    this.draw(this.mCompose, this.out); this.draw(this.mCast, this.castOut);
    this.show();
    r.shadowMap.enabled = shadows;
  }

  /** 완성된 그림을 화면에 올린다. 보는 자리만 달라졌으면 방은 다시 안 그리고 이것만 부른다 */
  show() { this.draw(this.mBlit, null); }

  blur(pair, w, h, step) {
    const u = this.mBlur.uniforms;
    u.tMap.value = pair[0].texture; u.uDir.value.set(step / w, 0); this.draw(this.mBlur, pair[1]);
    u.tMap.value = pair[1].texture; u.uDir.value.set(0, step / h); this.draw(this.mBlur, pair[0]);
  }

  /** 완성된 640×360 방 그림(인물 없이)을 위→아래 순서의 RGBA 로 읽는다 */
  read(target = this.out) {
    const a = new Uint8Array(W * H * 4); this.renderer.readRenderTargetPixels(target, 0, 0, W, H, a);
    const b = new Uint8ClampedArray(a.length); const n = W * 4;
    for (let y = 0; y < H; y++) b.set(a.subarray((H - 1 - y) * n, (H - y) * n), y * n);
    return b;
  }

  /** 모순 조명. k = 0 평소 ~ 1 어둡게, (x, y) = 밝게 남길 바닥 (640×360 픽셀) */
  dark(k, x, y) { const u = this.mCompose.uniforms; u.uDark.value = k; u.uPool.value.set(x, H - y); }

  /** 화면(기기 픽셀) 크기에 맞춘다 */
  resize(w, h) { this.renderer.setSize(w, h, false); this.mBlit.uniforms.uScale.value.set(w / W, h / H); }

  /** 완성된 그림을 통째로 몇 도트 민다 (화면 흔들림). 방 바깥이 까매서 가장자리가 티 나지 않는다 */
  push(x, y) { this.mBlit.uniforms.uPush.value.set(x, -y); }

  /** 완성된 그림의 (x, y) 를 화면 가운데에 놓고 zoom 배로 본다. 멈춰 있을 때 도트가 화면 픽셀에 딱 맞게 자리를 맞춘다 */
  look(zoom, x, y) { const u = this.mBlit.uniforms; const k = u.uScale.value.x * zoom; u.uZoom.value = zoom; u.uEye.value.set(Math.round(x * k) / k, H - Math.round(y * k) / k); }

  /** 도트 한 칸이 화면 픽셀의 정수배가 되는, want 에 가장 가까운 배율 */
  crisp(want) { const s = this.mBlit.uniforms.uScale.value.x; return Math.max(1, Math.round(s * want)) / s; }
}
