// 벽 뚫기 검사: 프레임 길이를 들쭉날쭉하게 하면서 오래 마구 걷는다
import { open } from './proto_lib.mjs';
const { browser, page, errors } = await open('ab');
console.log(JSON.stringify(await page.evaluate(() => { const { play, stage } = window.proto; play.draw = () => {}; let s = 11; const rnd = () => ((s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff); const K = ['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown']; const b = [1e9, 1e9, -1e9, -1e9]; let bad = 0; let first = null; const seen = new Set();
  for (let i = 0; i < 120000; i++) { play.held.clear(); play.held.add(K[(rnd() * 4) | 0]); if (rnd() < 0.5) play.held.add(K[(rnd() * 4) | 0]); const n = 1 + ((rnd() * 40) | 0); const dt = 1 / 144 + rnd() * (0.05 - 1 / 144); for (let k = 0; k < n; k++) { play.step(dt); const w = play.walker; if (play.hit(w.x, w.y)) { bad++; first ||= [w.x, w.y, dt]; } b[0] = Math.min(b[0], w.x); b[1] = Math.min(b[1], w.y); b[2] = Math.max(b[2], w.x); b[3] = Math.max(b[3], w.y); } const p = play.pick(); if (p) seen.add(p.id + ''); }
  return { 막힌곳에들어간횟수: bad, 처음: first, 돌아다닌범위: b.map((v) => +v.toFixed(1)), 잡힌것: [...seen] }; })), errors.length); await browser.close();
