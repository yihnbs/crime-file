// 한 장 그리는 데 드는 시간을 GPU 까지 합쳐서 (그린 뒤 1픽셀을 읽어서 끝날 때까지 기다린다). 인자: 너비 높이 dpr
import { begin, sleep } from './proto_game.mjs';
const [w = 1280, h = 720, dpr = 1] = process.argv.slice(2); const { browser, page, errors } = await begin({ map: '3d', width: +w, height: +h, dpr: +dpr }); await sleep(2500);
console.log(w, h, dpr, JSON.stringify(await page.evaluate(async () => {
  const v = (await import('/js/stage.js')).view(); v.run(false); const gl = v.set.pipe.renderer.getContext(); const px = new Uint8Array(4); const T = []; const me = v.world.me;
  for (let i = 0; i < 200; i++) { me.x = 100 + i; me.y = 150; v.sway.step(me.x, 1 / 60); const t = performance.now(); v.dirty = true; v.draw(); gl.readPixels(5, 5, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); T.push(performance.now() - t); if (i % 20 === 0) await new Promise((r) => { setTimeout(r); }); }
  T.sort((a, b) => a - b); const i = v.set.pipe.renderer.info; return { 중앙: +T[100].toFixed(2), p95: +T[190].toFixed(2), 최대: +T[199].toFixed(2), 그리기호출: i.render.calls, 삼각형: i.render.triangles, 그래픽카드: gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER) };
})), errors.length); await browser.close();
