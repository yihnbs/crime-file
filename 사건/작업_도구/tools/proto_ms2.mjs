// 무엇이 느린지: 같은 페이지에서 세 가지를 번갈아 잰다
import { open } from './proto_lib.mjs';
const { browser, page, errors } = await open('ab');
const r = await page.evaluate(() => { const { stage: S, play } = window.proto; const R = S.pipe.renderer; const gl = R.getContext(); const p = new Uint8Array(4); const T = { 정지: [], 시야만: [], 걷기: [] };
  const time = (k, fn) => { const a = performance.now(); fn(); S.render(); R.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); T[k].push(performance.now() - a); };
  for (let r = 0; r < 6; r++) { play.put(8, 130); for (let i = 0; i < 40; i++) time('정지', () => {}); for (let i = 0; i < 40; i++) time('시야만', () => { S.rig.swing(-12 + i * 0.5); }); play.put(8, 130); play.held.add('ArrowRight'); for (let i = 0; i < 40; i++) time('걷기', () => play.step(1 / 60)); play.held.clear(); }
  return Object.fromEntries(Object.entries(T).map(([k, v]) => { v = v.slice(10).sort((a, b) => a - b); const q = (f) => +v[Math.floor((v.length - 1) * f)].toFixed(2); return [k, [q(0.5), q(0.95), q(1)]]; })); });
console.log('중앙값/상위5%/최대', JSON.stringify(r), errors.length); await browser.close();
