// 여러 장면을 찍는다. node size_look.mjs <주소> <저장폴더>
import { launch, toOffice, fps } from './drive.mjs'; import { mkdirSync } from 'fs';
const [url, out] = process.argv.slice(2); mkdirSync(out, { recursive: true });
const { browser, page, errors } = await launch(); page.on('console', (m) => { if (m.type() === 'warning') errors.push('경고 ' + m.text().slice(0, 300)); });
await toOffice(page, url); await page.waitForTimeout(3600);
const put = async (x, y, name, act) => { await page.evaluate(async ([x, y]) => { const v = (await import('/js/stage.js')).view(); v.world.me.x = x; v.world.me.y = y; }, [x, y]); await page.waitForTimeout(350); if (act) { await page.evaluate(act); await page.waitForTimeout(500); } await page.screenshot({ path: `${out}/${name}.png` }); };
await put(222, 152, '1_기본');
await put(262, 90, '2_유리벽안');
await put(240, 98, '3_트로피빛');
await put(78, 131, '4_수아자리빛');
await put(190, 90, '5_풍선뒤');
await put(118, 157, '6_수아대화', async () => { const v = (await import('/js/stage.js')).view(); v.face('sua'); v.focus('sua', 'talk'); });
await page.evaluate(async () => { (await import('/js/stage.js')).view().release(0); }); 
await put(78, 131, '7_수아자리다가감', async () => { const v = (await import('/js/stage.js')).view(); v.face('sua_desk'); v.focus('sua_desk', 'look'); });
await page.evaluate(async () => { (await import('/js/stage.js')).view().release(0); }); await page.waitForTimeout(300);
await page.keyboard.down('ArrowRight'); const f = await fps(page); await page.keyboard.up('ArrowRight');
console.log('fps', f, '문제', errors.length, errors.slice(0, 4)); await browser.close();
