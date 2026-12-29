// 느린 게 일이 많아서인지, 그래픽 칩이 쉬엄쉬엄 돌아서인지 가른다
import { open } from './proto_lib.mjs';
const { browser, page, errors } = await open('ab');
const r = await page.evaluate(() => new Promise((ok) => { const { stage: S, play } = window.proto; const R = S.pipe.renderer; const gl = R.getContext(); const p = new Uint8Array(4); const T = { '한 주기에 1번': [], '한 주기에 5번 중 첫째': [], '5번 중 다섯째': [], '그림자 다시 안 그림(5번 중 다섯째)': [] }; let i = 0; play.put(8, 130);
  const one = () => { const a = performance.now(); S.render(); R.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); return performance.now() - a; };
  const f = () => { i++; S.rig.swing(-12 + (i % 48) * 0.5); if (i <= 150) { const t = one(); if (i > 30) T['한 주기에 1번'].push(t); } else if (i <= 300) { const t = []; for (let k = 0; k < 5; k++) t.push(one()); if (i > 170) { T['한 주기에 5번 중 첫째'].push(t[0]); T['5번 중 다섯째'].push(t[4]); } } else { const keep = S.pipe.render; const t = []; const sm = R.shadowMap; Object.defineProperty(sm, 'autoUpdate', { get: () => false, set: () => {}, configurable: true }); for (let k = 0; k < 5; k++) t.push(one()); if (i > 320) T['그림자 다시 안 그림(5번 중 다섯째)'].push(t[4]); }
    if (i < 420) requestAnimationFrame(f); else ok(Object.fromEntries(Object.entries(T).map(([k, v]) => { v.sort((a, b) => a - b); return [k, [+v[v.length >> 1].toFixed(2), +v[Math.floor(v.length * 0.95)].toFixed(2)]]; }))); }; requestAnimationFrame(f); }));
console.log('중앙값/상위5%', JSON.stringify(r, null, 1), errors.length); await browser.close();
