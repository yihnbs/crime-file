// 프레임당 시간: 걷는 중(시야가 매 프레임 도는 상태) 계산 + 그리기 + readPixels 까지
import { open } from './proto_lib.mjs';
for (const [w, h] of [[1280, 720], [1920, 1080]]) {
  const { browser, page, errors } = await open('ab'); await page.setViewportSize({ width: w, height: h }); await page.waitForTimeout(200);
  const r = await page.evaluate(() => { const { stage: S, play } = window.proto; const R = S.pipe.renderer; const gl = R.getContext(); const p = new Uint8Array(4); const t = []; const cpu = []; play.put(8, 130); play.held.add('ArrowRight'); let mv = 0;
    for (let i = 0; i < 150; i++) { const x0 = play.walker.x; const a = performance.now(); play.step(1 / 60); S.render(); const b = performance.now(); R.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); const c = performance.now(); if (play.walker.x !== x0) mv++; if (i >= 10) { t.push(c - a); cpu.push(b - a); } } play.held.clear();
    t.sort((a, b) => a - b); cpu.sort((a, b) => a - b); const q = (v, f) => +v[Math.floor((v.length - 1) * f)].toFixed(2); const e = gl.getExtension('WEBGL_debug_renderer_info'); return { 중앙값: q(t, 0.5), 상위5퍼센트: q(t, 0.95), 최대: q(t, 1), 'CPU만 중앙값': q(cpu, 0.5), 걸은프레임: mv, 캔버스: `${R.domElement.width}x${R.domElement.height}`, gpu: gl.getParameter(e.UNMASKED_RENDERER_WEBGL), 끝x: Math.round(play.walker.x) }; });
  console.log(`${w}x${h}`, JSON.stringify(r), '오류', errors.length); await browser.close();
}
