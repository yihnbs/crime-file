// 손맛 에이전트에게 알려 줄 방법이 정말 되는지: 완성된 그림을 확대·이동하기, 인물만 남기고 어둡게 하기 (게임 파일은 안 고치고 화면 안에서만 바꿔 본다)
import { begin, put, sleep, shot } from './proto_game.mjs';
const { browser, page, errors } = await begin({ map: '3d' }); await sleep(3000); await put(page, 122, 151, 'side', true, 900);
const at = await page.evaluate(async () => {
  const v = (await import('/js/stage.js')).view(); const { pipe, rig } = v.set; const b = pipe.mBlit; const c = pipe.mCompose; const s = v.world.who('sua');
  b.uniforms.uZoom = { value: 1 }; b.uniforms.uCenter = { value: { x: 320, y: 180 } };
  b.fragmentShader = b.fragmentShader.replace('uniform vec2 uScale, uPush;', 'uniform vec2 uScale, uPush, uCenter; uniform float uZoom;').replace('vec2 t = vUv*S-uPush;', 'vec2 t = (vUv-.5)*S/uZoom+uCenter-uPush;').replace('max(uScale,1.)', 'max(uScale*uZoom,1.)'); b.needsUpdate = true;
  c.uniforms.uDim = { value: 1 }; c.fragmentShader = c.fragmentShader.replace('uniform sampler2D tColor,', 'uniform float uDim; uniform sampler2D tColor,').replace('c *= uExposure*uTint;', 'c *= uExposure*uTint*(who ? 1. : uDim);'); c.needsUpdate = true;
  window.__f = { b, c, v, set(z, x, y, dim) { b.uniforms.uZoom.value = z; b.uniforms.uCenter.value = { x, y: 360 - y }; c.uniforms.uDim.value = dim; v.dirty = true; v.draw(); } };
  v.run(false); return rig.project((s.x + v.world.me.x) / 2, 0, (s.y + v.world.me.y) / 2);
});
console.log(at); await page.evaluate(([x, y]) => window.__f.set(1.6, x, y - 25, 1), at); await sleep(80); await shot(page, 'focus_16'); await page.evaluate(([x, y]) => window.__f.set(2.4, x, y - 25, 0.22), at); await sleep(80); await shot(page, 'focus_24'); console.log(errors.length, errors.slice(0, 2)); await browser.close();
