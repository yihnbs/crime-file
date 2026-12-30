import { boot, go, put, peek, sleep, SHOTS } from './polish_lib.mjs';
const { browser, page, errors } = await boot({ url: process.env.GAME, map: '2d' }); await sleep(700); await go(page, 'lobby'); await go(page, 'gukbap'); await put(page, 236, 98, 'up', false, 300); console.log(JSON.stringify(await peek(page)));
for (const [x, y] of [[236, 98], [224, 84], [246, 98], [252, 98]]) { await put(page, x, y, 'up', false, 150); if ((await peek(page)).target === 'extra:owner') { console.log('사장 앞', x, y); break; } }
await page.keyboard.press('Space'); await sleep(900); await page.screenshot({ path: `${SHOTS}/3_2d_owner_a.png` }); console.log('에러', errors); await browser.close();
