// 조명 값을 페이지 안에서 바꿔 보며 비교: node proto_tune.mjs out.png "x,z" "코드1" "코드2" ...   (코드 안에서 L=조명, u=후처리 값, S=stage)
import fs from 'node:fs'; import { execFileSync } from 'node:child_process'; import { open, save } from './proto_lib.mjs'; import { TOOLS, LIGHT } from './proto_in.mjs';
const [out, pos, ...codes] = process.argv.slice(2); const W = '/private/tmp/claude-501/s/604077061137/scratchpad/proto_work'; const [x, z] = pos.split(',').map(Number);
const res = await Promise.all(codes.map(async (c, i) => { const { browser, page, errors } = await open('ab'); try { await page.evaluate(TOOLS + LIGHT); await page.evaluate(`(() => { const S = window.proto.stage; const L = S.lights; const u = S.pipe.mCompose.uniforms; ${c}; window.proto.play.put(${x}, ${z}); })()`); await save(page, `${W}/tune_${i}.png`, { k: 1 }); return [await page.evaluate('window.lightReport()'), errors]; } finally { await browser.close(); } }));
res.forEach(([r, e], i) => { console.log(`\n[${i}] ${codes[i] || '그대로'}`, e.length ? e : ''); for (const [k, v] of Object.entries(r)) console.log('  ', k, JSON.stringify(v)); });
execFileSync('python3', ['-I', '-c', `
from PIL import Image
n=${codes.length}; c=2 if n>1 else 1; r=(n+c-1)//c
o=Image.new('RGB',(646*c,366*r),(90,90,90))
for i in range(n): o.paste(Image.open(f'${W}/tune_{i}.png').convert('RGB'),((i%c)*646,(i//c)*366))
o.save('${out}')
`]);
