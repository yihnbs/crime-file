// 원래 대본 그대로 시작 화면 → 전화 → 타이틀 → 도착 → 사무실, 그리고 WASD 로 걸어 조사 하나
import { begin, goTo, engines, state, flush, sleep, peek } from './proto_game.mjs';
await Promise.all(['3d', '2d'].map(async (map) => {
  const t = Date.now(); const { browser, page, errors, warns } = await begin({ map, full: true }); const t1 = Date.now() - t; const e = await engines(page); const r = await goTo(page, 'spot:server_door', { wasd: true }); await page.keyboard.press('Space'); await sleep(400); const name = await page.locator('#dialog .name').textContent(); await flush(page);
  await page.keyboard.down('KeyA'); await page.keyboard.down('KeyS'); await sleep(500); await page.keyboard.up('KeyA'); await page.keyboard.up('KeyS'); const p = await peek(page);
  console.log(map, `사무실까지 ${(t1 / 1000).toFixed(1)}초`, JSON.stringify(e), r.ok, name, JSON.stringify(p), JSON.stringify(await state(page)), '오류', errors.length, '경고', warns.length); await browser.close();
}));
