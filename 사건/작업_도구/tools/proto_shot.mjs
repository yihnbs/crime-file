import { open, save } from './proto_lib.mjs';
const OUT = '/private/tmp/claude-501/s/604077061137/scratchpad/proto_work';
const vs = (process.argv[2] || 'a,b,c').split(',');
await Promise.all(vs.map(async (v) => {
  const t = Date.now(); const { browser, page, errors, warns } = await open(v);
  try {
    await save(page, `${OUT}/${v}.png`);
    const info = await page.evaluate(() => { const { stage: s } = window.proto; const at = s.parts.shell.material.map.image; return { calls: s.pipe.renderer.info.render.calls, tris: s.pipe.renderer.info.render.triangles, atlas: at.width }; });
    console.log(v, 'ms', Date.now() - t, JSON.stringify(info), 'errors', JSON.stringify(errors), 'warns', JSON.stringify(warns.slice(0, 4)));
  } finally { await browser.close(); }
}));
