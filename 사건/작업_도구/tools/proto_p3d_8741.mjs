// proto3d 네 시안 확인: 에러, 걷기, 시야 세기 키, 설정 안 건드림, 스크린샷
import { launch } from './drive.mjs';
const OUT = '../proto_work/g';
await Promise.all(['ab', 'a', 'b', 'c'].map(async (v) => {
  const { browser, page, errors } = await launch(); const warns = []; page.on('console', (m) => { if (m.type() === 'warning') warns.push(m.text()); });
  await page.goto(`http://127.0.0.1:8741/proto3d/index.html?v=${v}`); await page.waitForFunction(() => window.proto?.ready, null, { timeout: 15000 }); await page.waitForTimeout(600);
  const st = () => page.evaluate(() => { const { room } = window.proto; return { x: +room.world.me.x.toFixed(1), y: +room.world.me.y.toFixed(1), turn: +room.set.rig.turn.toFixed(2), 세기: room.sway.strength, 글씨: document.getElementById('prompt').className ? null : document.getElementById('prompt').textContent, 저장: localStorage.getItem('whiteout.settings') }; });
  const a = await st(); await page.screenshot({ path: `${OUT}/p3d_${v}.png` });
  await page.keyboard.down('KeyA'); await page.waitForTimeout(500); await page.keyboard.up('KeyA'); await page.keyboard.press(']'); await page.keyboard.press(']'); await page.waitForTimeout(900); const b = await st();
  const c = await page.evaluate(() => { const k = document.querySelector('canvas'); return [k.width, k.height, getComputedStyle(k).imageRendering, document.querySelectorAll('canvas').length]; });
  console.log(v, JSON.stringify({ a, b, c, tip: await page.textContent('#tip'), errors, warns: warns.length })); await browser.close();
}));
