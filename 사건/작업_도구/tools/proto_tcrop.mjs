// 조명 값을 바꿔 가며 같은 자리를 확대 비교: node proto_tcrop.mjs out.png 배율 "x,y,w,h" "위치x,z" "코드1" "코드2" ...
import { execFileSync } from 'node:child_process'; import { open, save } from './proto_lib.mjs';
const [out, k, crop, pos, ...codes] = process.argv.slice(2); const W = '/private/tmp/claude-501/s/604077061137/scratchpad/proto_work'; const [x, z] = pos.split(',').map(Number);
await Promise.all(codes.map(async (c, i) => { const { browser, page, errors } = await open('ab'); try { await page.evaluate(`(() => { const S = window.proto.stage; const L = S.lights; const u = S.pipe.mCompose.uniforms; ${c}; window.proto.play.put(${x}, ${z}); })()`); await save(page, `${W}/tc_${i}.png`, { k: +k, crop: crop.split(',').map(Number) }); if (errors.length) console.log(errors); } finally { await browser.close(); } }));
execFileSync('python3', ['-I', '-c', `
from PIL import Image
ims=[Image.open(f'${W}/tc_{i}.png').convert('RGB') for i in range(${codes.length})]; w,h=ims[0].size; c=2 if len(ims)>1 else 1; r=(len(ims)+c-1)//c
o=Image.new('RGB',((w+6)*c,(h+6)*r),(90,90,90))
for i,m in enumerate(ims): o.paste(m,((i%c)*(w+6),(i//c)*(h+6)))
o.save('${out}'); print(o.size)
`], { stdio: 'inherit' });
