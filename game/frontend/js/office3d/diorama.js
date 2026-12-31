// 방 모델 + 카메라 + 조명 + 인물을 한 장면으로 조립한다. 움직이는 건 scene.js 가 한다.
// 어떤 방인지는 rooms.js 의 한 칸(room)이 정한다: look, build, cast, anchor, 그리고 그 방만의 조명·먼지·깜빡임.
// 부품 이름으로 그리는 법이 갈린다: shell·wall*·stub*·ceiling·lid·front·glass·mask·city·blink:* 는 저마다 정해진 대로,
// spot:<id> 는 조사 지점(테두리가 빛난다), lamp*·decal* 은 그림자를 만들지 않는 것(갓등, 바닥의 발자국), 나머지는 보통 물건.
import { artOf } from '../busts.js';
import * as THREE from 'three';
import { Rig } from './rig.js';
import { HOT, CAST_LAYER } from './pixel.js';
import { Atlas } from './paint.js';
import { dday } from './art.js';
import { Kit } from './kit.js';
import { Actor, actorMaterial, slide } from './actors.js';
import { Alive } from './alive.js';
import { roomLights, CEILING_LAYER, LID_LAYER, WINDOW_LAYER, FRONT_LAYER } from './lights.js';

// 부드러운 그림자의 난수 무늬가 화면 좌표에 묶여 있으면 카메라가 움직일 때 가장자리가 지글거린다 → 고정
THREE.ShaderChunk.shadowmap_pars_fragment = THREE.ShaderChunk.shadowmap_pars_fragment.replaceAll('interleavedGradientNoise( gl_FragCoord.xy ) * PI2', '0.7');

/** 반투명한 것들이 알파(물건 표시, 인물 층의 투명도)를 지우지 않게 하는 섞기 */
const keepMask = (add) => ({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: add ? THREE.OneFactor : THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });

/** 시야가 돈 만큼 꼭짓점을 옆으로 민다. 화면 위치만 바꾸므로 빛과 그림자 계산은 그대로다 */
const skew = (s, sway) => {
  s.uniforms.uSway = sway;
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float az; uniform vec4 uSway;').replace('#include <project_vertex>', '#include <project_vertex>\n gl_Position.x += floor(uSway.x*(az-uSway.y)*uSway.z+.5)*uSway.w;');
};

/**
 * 도트식 빛. 물건 색 × 밝기를 그대로 곱하지 않고, 밝기를 단계(steps)로 끊어서 단계마다 정해 둔 색을 곱한다.
 * steps: [[이 밝기 아래면, [r, g, b]], …] 어두운 것부터. tint: 빛의 색(노란 등, 푸른 창)을 얼마나 남기나
 */
const stepped = (s, { steps, tint = 0.5 }) => {
  const v = (a) => `vec3(${a.map((n) => n.toFixed(3)).join(',')})`; const pick = steps.slice(0, -1).map(([t, c]) => `e < ${t.toFixed(3)} ? ${v(c)} : `).join('') + v(steps.at(-1)[1]);
  s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `if (vGlow <= 0.) { vec3 l = outgoingLight/max(diffuseColor.rgb, vec3(.004)); float e = dot(l, vec3(.3,.6,.1)); vec3 hue = mix(vec3(1.), l/max(e,.001), ${tint.toFixed(2)}); outgoingLight = diffuseColor.rgb*(${pick})*hue; }\n#include <opaque_fragment>`);
};

function materials(map, sway, toon, tag) {
  const room = new THREE.MeshLambertMaterial({ map, vertexColors: true, shadowSide: THREE.DoubleSide });
  const lit = (s) => {   // glow: 화면·LED·전구처럼 스스로 빛나는 면
    skew(s, sway);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float glow; varying float vGlow;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vGlow = glow;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vGlow;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += diffuseColor.rgb*vGlow;');
    if (toon) stepped(s, toon);
  };
  room.onBeforeCompile = lit;
  // 지금 조사할 수 있는 물건: 같은 재질에 표시만 적는다 (테두리는 pixel.js 가 그린다)
  const hot = room.clone(); hot.onBeforeCompile = (s) => { lit(s); s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `#include <opaque_fragment>\n gl_FragColor.a = ${HOT};`); };
  // 옆벽: 카메라가 그 벽 바깥으로 돌아가면 밑동만 남기고 스르륵 낮춘다. 안 그러면 벽이 방을 가린다
  const wall = () => { const m = room.clone(); const drop = m.userData.drop = { value: 0 }; m.onBeforeCompile = (s) => { lit(s); s.uniforms.uDrop = drop; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uDrop;').replace('#include <begin_vertex>', '#include <begin_vertex>\n transformed.y = mix(transformed.y, min(transformed.y, 3.4), uDrop);'); }; return m; };
  // three 는 onBeforeCompile 의 글자가 같으면 같은 셰이더로 보고 돌려쓴다. 그러면 먼저 연 방의 빛 단계(toon)가 다른 방에도 걸린다. tag 가 있는 방은 저마다 따로 만든다
  const own = (m) => { if (tag) m.customProgramCacheKey = () => `${tag}|${m.onBeforeCompile}`; return m; }; own(room); own(hot);
  const bare = (o) => { const m = new THREE.MeshBasicMaterial(o); m.onBeforeCompile = (s) => skew(s, sway); return m; };
  return {
    room, hot, wallL: own(wall()), wallR: own(wall()),
    city: bare({ map, vertexColors: true, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.EqualStencilFunc }),
    mask: bare({ colorWrite: false, depthWrite: false, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp }),
    glass: bare({ map, vertexColors: true, side: THREE.DoubleSide, ...keepMask(false) }),
  };
}

/** 인물 발밑의 둥근 그늘 */
function blobMaterial(map, shift) {
  const m = new THREE.MeshBasicMaterial({ map, vertexColors: true, ...keepMask(false) });
  m.onBeforeCompile = (s) => slide(s, shift);
  return m;
}

/** 인물 그림은 방끼리 같이 쓴다 */
const sheets = new Map(); const loader = new THREE.TextureLoader();
const sheet = (assets, id) => { const key = assets + artOf(id); if (!sheets.has(key)) sheets.set(key, loader.loadAsync(`${assets}spr_${artOf(id)}_fine.png`).then((t) => { t.colorSpace = THREE.SRGBColorSpace; t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; return t; })); return sheets.get(key); };

/** pipe: 화면에 그리는 관(방끼리 같이 쓴다), room: rooms.js 의 한 칸, assets: 인물 그림이 있는 폴더 */
export async function createDiorama(pipe, room, assets) {
  const { look } = room; const rig = new Rig(look); pipe.palette(look.palette ?? null, true);   // 색 표는 만드는 데 0.3초쯤 걸려서 미리 만들어 둔다
  const atlas = new Atlas(rig); const kit = new Kit(atlas); room.build(kit, look);
  const pics = Object.fromEntries(await Promise.all(room.cast.map(async (id) => [id, await sheet(assets, id)])));

  const scene = new THREE.Scene(); const map = atlas.texture(); const sway = { value: rig.sway }; const mat = materials(map, sway, look.toon, look.tag); const parts = {};
  for (const name of kit.parts.keys()) {
    if (/^(wall|stub)/.test(name) && !look.walls.includes(name)) continue;
    const far = /^blink:(tower|window)/.test(name);
    const m = parts[name] = new THREE.Mesh(kit.geometry(name), far ? mat.city : mat[name] || mat.room); m.name = name; m.frustumCulled = false;
    if (far) m.renderOrder = -8; else if (name.startsWith('blink:')) m.receiveShadow = true; else if (name === 'mask') m.renderOrder = -10; else if (name === 'city') m.renderOrder = -9; else if (name === 'glass') m.renderOrder = 5;
    else { m.receiveShadow = true; m.castShadow = !/^(lamp|decal)/.test(name); if (name === 'ceiling') m.layers.set(CEILING_LAYER); if (name === 'lid') m.layers.set(LID_LAYER); if (name === 'front') m.layers.set(FRONT_LAYER); if (name === 'shell' || (look.toon && /^wall/.test(name))) m.layers.enable(WINDOW_LAYER); }
    scene.add(m);
  }
  const L = (room.lights || roomLights)(scene, look, rig); scene.traverse((o) => { if (o.isLight) o.layers.enable(CAST_LAYER); }); parts.glass?.layers.enable(CAST_LAYER);   // 유리 너머에 서면 인물에도 유리 빛이 덮인다
  const actors = {};
  const add = (id, tex) => { const shift = { value: 0 }; actors[id] = new Actor(scene, rig, tex, actorMaterial(tex, look.fill, shift, pipe.main.depthTexture), blobMaterial(map, shift), atlas, shift); };
  for (const id of room.cast) add(id, pics[id]);
  const alive = new Alive({ scene, rig, parts, lights: L, skew: (m) => { m.onBeforeCompile = (s) => skew(s, sway); return m; }, keepMask, dust: room.dust, rhythm: room.rhythm, tick: room.tick });
  /** 카메라가 벽 바깥으로 1.5도만 돌아가도 그 벽은 다 낮아진다 */
  const walls = () => { const t = rig.turn / 1.5; if (parts.wallL) mat.wallL.userData.drop.value = Math.max(0, Math.min(1, -t)); if (parts.wallR) mat.wallR.userData.drop.value = Math.max(0, Math.min(1, t)); };
  /** 조사 지점 하나에만 빛 표시를 켠다 (null 이면 끈다) */
  let lit = null; const mark = (id) => { const next = parts[`spot:${id}`] || null; if (next === lit) return; if (lit) lit.material = mat.room; if (next) next.material = mat.hot; lit = next; };
  /** 이 장소에 지금 있는 사람과 물건만 보이게 한다. 이야기가 나아가면 생기는 물건은 places 의 show 가 정한다 */
  let gone = [];
  let wrote = null;                // 벽과 입간판에 적힌 날 (화이트보드, 로비 입간판)
  const enter = async (world) => {
    if (wrote !== dday.text) { wrote = dday.text; for (const n of ['whiteboard', 'dday_box']) if (atlas.redo(n)) map.needsUpdate = true; }
    for (const n of gone) if (parts[n]) parts[n].visible = true; gone = world.place.hide ?? []; for (const n of gone) if (parts[n]) parts[n].visible = false;      // 날이 바뀌어 없어진 것 (시신)
    for (const p of world.people) if (!actors[p.id]) { add(p.id, await sheet(assets, p.id)); map.needsUpdate = true; }
    const here = new Set(world.people.map((p) => p.id)); for (const [id, a] of Object.entries(actors)) a.show(here.has(id));
    for (const [name, on] of Object.entries(world.place.show ?? {})) if (parts[name]) parts[name].visible = !!on();
  };
  /** 다른 방으로 갔다. 다시 올 때까지 그림자 지도를 내려놓는다 (방마다 수십 MB) */
  const sleep = () => { mark(null); scene.traverse((o) => { if (o.isLight && o.shadow?.map) { o.shadow.map.dispose(); o.shadow.map = null; } }); };
  map.needsUpdate = true;   // 인물 그림자까지 다 그린 뒤에 올린다
  return { THREE, id: room.id, scene, rig, pipe, parts, actors, alive, lights: L, look, walls, mark, enter, sleep, anchor: room.anchor || {}, spots: [...kit.parts.keys()].filter((n) => n.startsWith('spot:')).map((n) => n.slice(5)), signs: kit.signs, render: () => pipe.render(scene, rig) };
}
