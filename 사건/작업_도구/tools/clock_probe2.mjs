import { launch, toOffice } from './drive.mjs'; import { goTo, sleep } from './proto_game.mjs';
const { browser, page } = await launch(); await toOffice(page, process.env.GAME); await sleep(500);
for (const id of ['clock', 'whiteboard', 'balloons', 'clock']) { const r = await goTo(page, 'spot:' + id, { tries: 1 }); console.log(id, JSON.stringify(r)); }
await browser.close();
