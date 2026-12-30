import { launch, toOffice } from './drive.mjs'; import { sleep, put, walkTo, goTo } from './proto_game.mjs';
const { browser, page } = await launch(); await toOffice(page, process.env.GAME); await sleep(500);
await put(page, 181.5, 90); await page.screenshot({ path: '/tmp/gap1.png' }); await put(page, 187.5, 78); await page.screenshot({ path: '/tmp/gap2.png' }); await put(page, 184, 100);
const t = Date.now(); await page.keyboard.down('ArrowUp'); await sleep(1100); await page.keyboard.up('ArrowUp'); console.log('위로만', JSON.stringify(await walkTo(page, 160, 61)), Date.now() - t);
for (const id of ['clock', 'whiteboard']) console.log(id, JSON.stringify(await goTo(page, 'spot:' + id))); await page.screenshot({ path: '/tmp/gap3.png' }); await browser.close();
