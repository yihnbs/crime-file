// 1 이동: 3D 사무실을 걷고, 대표가 순찰하며 지나가는 장면 녹화. 인자: old|new
import { boot, stamp, record, hold, sleep, put, OLD, NEW } from './polish_lib.mjs';
const which = process.argv[2] || 'new'; const { browser, page, errors } = await boot({ url: which === 'old' ? OLD : NEW }); await sleep(3400);
await put(page, 96, 135, 'side', false, 900); await page.evaluate(async () => { const w = (await import('/js/stage.js')).view().world; w.patrol.wait = 0; }); await stamp(page, which === 'old' ? '전' : '후', true);
await record(page, `1_사무실_${which}`, async () => { await sleep(500); await hold(page, 'ArrowRight', 650); await sleep(1500); });
console.log(errors); await browser.close();
