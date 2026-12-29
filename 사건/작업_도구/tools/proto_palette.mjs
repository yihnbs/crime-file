// 장면에서 배경 팔레트를 뽑는다: 색 제한을 끄고 그린 그림 → OKLab k-평균. 넓은 면만 색을 독차지하지 않게 드문 색에 무게를 더 준다
import fs from 'node:fs';
import { open } from './proto_lib.mjs';
const K = +(process.argv[2] || 96); const vs = ['a', 'b', 'c'];
const file = '/Users/yubin/whiteout/game/frontend/proto3d/js/palettes.js';
const res = await Promise.all(vs.map(async (v) => {
  const { browser, page, errors } = await open(v);
  try {
    return await page.evaluate(async (K) => {
      const { oklab } = await import('/proto3d/js/pixel.js'); const { stage: S } = window.proto; const u = S.pipe.mCompose.uniforms; const keep = [u.uPal.value, u.uLevels.value, u.uChroma.value, u.uDither.value];
      u.uPal.value = false; u.uLevels.value = 600; u.uChroma.value = 1200; u.uDither.value = 0; S.render(); const px = S.pipe.read(); u.uView.value = 4; S.render(); const who = S.pipe.read(); u.uView.value = 0; [u.uPal.value, u.uLevels.value, u.uChroma.value, u.uDither.value] = keep;
      const bins = new Map(); for (let i = 0; i < px.length; i += 4) { if (who[i] > 127) continue; const [r, g, b] = [px[i], px[i + 1], px[i + 2]]; if (r + g + b < 6) continue; const k = ((r >> 2) << 12) | ((g >> 2) << 6) | (b >> 2); const e = bins.get(k); if (e) { e[0]++; e[1] += r; e[2] += g; e[3] += b; } else bins.set(k, [1, r, g, b]); }
      const pts = [...bins.values()].map(([n, r, g, b]) => { const [x, y, z] = oklab(r / n / 255, g / n / 255, b / n / 255); return { w: n ** 0.35, p: [x, y * 2.2, z * 2.2], c: [r / n, g / n, b / n] }; });
      let seed = 7; const rnd = () => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff); const D = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
      const C = [[0.09, 0, -0.01]]; const near = pts.map((q) => D(q.p, C[0]));
      while (C.length < K) { let s = 0; for (let i = 0; i < pts.length; i++) s += near[i] * pts[i].w; let t = rnd() * s; let j = 0; while (j < pts.length - 1 && (t -= near[j] * pts[j].w) > 0) j++; C.push([...pts[j].p]); for (let i = 0; i < pts.length; i++) near[i] = Math.min(near[i], D(pts[i].p, C[C.length - 1])); }
      let own; for (let it = 0; it < 24; it++) { own = pts.map((q) => { let b = 0; let bd = 9; for (let k = 0; k < K; k++) { const d = D(q.p, C[k]); if (d < bd) { bd = d; b = k; } } return b; }); const acc = C.map(() => [0, 0, 0, 0]); pts.forEach((q, i) => { const a = acc[own[i]]; a[0] += q.w; for (let j = 0; j < 3; j++) a[j + 1] += q.w * q.p[j]; }); acc.forEach((a, k) => { if (a[0]) C[k] = [a[1] / a[0], a[2] / a[0], a[3] / a[0]]; }); }
      const sum = C.map(() => [0, 0, 0, 0]); pts.forEach((q, i) => { const a = sum[own[i]]; a[0] += q.w; for (let j = 0; j < 3; j++) a[j + 1] += q.w * q.c[j]; });
      const hex = sum.filter((a) => a[0]).map((a) => a.slice(1).map((v) => Math.round(v / a[0]))); hex.sort((a, b) => oklab(a[0] / 255, a[1] / 255, a[2] / 255)[0] - oklab(b[0] / 255, b[1] / 255, b[2] / 255)[0]);
      return { n: bins.size, hex: hex.map((c) => `#${c.map((v) => v.toString(16).padStart(2, '0')).join('')}`) };
    }, K);
  } finally { if (errors.length) console.log(v, errors); await browser.close(); }
}));
const fmt = (l) => { const rows = []; for (let i = 0; i < l.length; i += 16) rows.push(`    ${l.slice(i, i + 16).map((h) => `'${h}'`).join(', ')},`); return `[\n${rows.join('\n')}\n  ]`; };
fs.writeFileSync(file, `// 시안별 배경 팔레트 (어두운 색 → 밝은 색). 색 제한을 끄고 그린 장면에서 뽑았다. 조명을 바꾸면 다시 뽑아야 한다\nexport const PALETTES = {\n${vs.map((v, i) => `  ${v}: ${fmt(res[i].hex)},`).join('\n')}\n};\n`);
console.log(res.map((r, i) => `${vs[i]}: 원래 색 묶음 ${r.n} → ${r.hex.length}`).join(' | '));
