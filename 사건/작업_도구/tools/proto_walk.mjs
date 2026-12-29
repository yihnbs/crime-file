// 형사를 여러 자리에 세우고 찍는다: node proto_walk.mjs ab out.png "x,z[,각도최대]" ...
import { open, save } from './proto_lib.mjs';
import { execFileSync } from 'node:child_process';
const [v, out, k, ...spots] = process.argv.slice(2); const W = '/private/tmp/claude-501/s/604077061137/scratchpad/proto_work';
const { browser, page, errors } = await open(v);
try {
  for (const [i, s] of spots.entries()) { const [x, z, max, pivot] = s.split(',').map(Number); await page.evaluate(([x, z, max, pivot]) => { const p = window.proto.play; if (max !== undefined && !Number.isNaN(max)) p.sway.max = max; if (pivot) p.stage.rig.sway.y = pivot; p.put(x, z); }, [x, z, max, pivot]); await save(page, `${W}/walk_${i}.png`, { k: +k }); }
  if (errors.length) console.log(errors);
} finally { await browser.close(); }
execFileSync('python3', ['-I', '-c', `
from PIL import Image
ims=[Image.open(f'${W}/walk_{i}.png').convert('RGB') for i in range(${spots.length})]
w=max(m.width for m in ims); o=Image.new('RGB',(w,sum(m.height+6 for m in ims)),(90,90,90)); y=0
for m in ims: o.paste(m,(0,y)); y+=m.height+6
o.save('${out}'); print(o.size)
`], { stdio: 'inherit' });
