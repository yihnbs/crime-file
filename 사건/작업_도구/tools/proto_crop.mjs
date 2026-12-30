// 확대 조각 모음: node proto_crop.mjs out.png 배율 "a:x,y,w,h" "b:x,y,w,h" ...  → 세로로 이어 붙인다
import { open, save } from './proto_lib.mjs';
import { execFileSync } from 'node:child_process';
const [out, k, ...list] = process.argv.slice(2); const W = '/private/tmp/claude-501/s/604077061137/scratchpad/proto_work'; const by = {};
list.forEach((s, i) => { const [v, r] = s.split(':'); (by[v] ||= []).push([i, r.split(',').map(Number)]); });
await Promise.all(Object.entries(by).map(async ([v, rs]) => { const { browser, page, errors } = await open(v); try { for (const [i, crop] of rs) await save(page, `${W}/crop_${i}.png`, { k: +k, crop }); if (errors.length) console.log(v, errors); } finally { await browser.close(); } }));
execFileSync('python3', ['-I', '-c', `
from PIL import Image
import sys
ims=[Image.open(f'${W}/crop_{i}.png').convert('RGB') for i in range(${list.length})]
cols=2 if len(ims)>2 else 1
rows=[ims[i:i+cols] for i in range(0,len(ims),cols)]
w=max(sum(m.width+6 for m in r) for r in rows); h=sum(max(m.height for m in r)+6 for r in rows)
o=Image.new('RGB',(w,h),(70,70,70)); y=0
for r in rows:
    x=0
    for m in r: o.paste(m,(x,y)); x+=m.width+6
    y+=max(m.height for m in r)+6
o.save('${out}'); print(o.size)
`], { stdio: 'inherit' });
