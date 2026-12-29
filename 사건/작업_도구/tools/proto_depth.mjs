// 방 안쪽·앞쪽으로 갈 때 내려다보는 각을 바꾸면 어떤지 시험: node proto_depth.mjs "0,3,6" [그림저장]
import { open } from './proto_lib.mjs'; import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
const degs = (process.argv[2] || '0,3,6').split(',').map(Number); const W0 = '/private/tmp/claude-501/s/604077061137/scratchpad/proto_work';
const run = async (deg) => {
  const { stage: S } = window.proto; const { rig, pipe } = S; const { Rig } = await import('/proto3d/js/rig.js'); const W = 640; const H = 360; rig.swing(0);
  for (const a of Object.values(S.actors)) { a.mesh.visible = a.blob.visible = false; a.caster.visible = false; }
  const shot = (z) => { const s = Math.max(-1, Math.min(1, (z - 118) / 58)); pipe.render(S.scene, new Rig({ ...S.look, pitch: 38 + deg * s })); return pipe.read(); };
  const pack = (px) => { const o = new Uint32Array(W * H); for (let i = 0; i < o.length; i++) o[i] = (px[i * 4] << 16) | (px[i * 4 + 1] << 8) | px[i * 4 + 2]; return o; };
  const f = []; let ch = 0; let fl = 0; let n = 0; for (let z = 60; z <= 176; z += 88 / 60) { f.push(pack(shot(z))); if (f.length >= 4) { const [a, b, c, d] = f.slice(-4); n++; for (let k = 0; k < a.length; k++) if (b[k] !== a[k]) { ch++; if (c[k] === a[k] || d[k] === a[k]) fl++; } f.shift(); } }
  const url = (px) => { const a = Object.assign(document.createElement('canvas'), { width: W, height: H }); a.getContext('2d').putImageData(new ImageData(px, W, H), 0, 0); return a.toDataURL('image/png'); };
  return { r: { deg, 바뀜평균: Math.round(ch / n), 깜빡임평균: Math.round(fl / n) }, back: url(shot(60)), front: url(shot(176)) };
};
const res = await Promise.all(degs.map(async (d) => { const { browser, page, errors } = await open('ab'); try { const r = await page.evaluate(run, d); return [r, errors.length]; } finally { await browser.close(); } }));
for (const [r, e] of res) { console.log(JSON.stringify(r.r), '오류', e); for (const k of ['back', 'front']) fs.writeFileSync(`${W0}/depth_${r.r.deg}_${k}.png`, Buffer.from(r[k].split(',')[1], 'base64')); }
execFileSync('python3', ['-I', '-c', `
from PIL import Image
d=${JSON.stringify(degs)}
o=Image.new('RGB',(1286,366*len(d)),(90,90,90))
for i,a in enumerate(d):
    for j,k in enumerate(['back','front']): o.paste(Image.open(f'${W0}/depth_{a}_{k}.png').convert('RGB'),(j*646,i*366))
o.save('${W0}/depth.png')
`]);
