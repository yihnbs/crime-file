import { launch } from './drive.mjs';
const { browser, page } = await launch({ width: 1590, height: 895 });
await page.addInitScript(() => { if (!localStorage.getItem('whiteout.settings')) localStorage.setItem('whiteout.settings', '{"textSize":"auto"}'); });
await page.goto(process.env.GAME); await page.waitForFunction(() => document.querySelectorAll('#home .start').length > 2); await page.waitForTimeout(900);
await page.locator('#home .start', { hasText: '환경설정' }).click(); await page.waitForTimeout(400); const r = page.locator('#options .opt', { hasText: '글자 크기' }); const o = [];
const see = async () => o.push(await r.locator('.val').textContent() + '=' + await page.evaluate(() => document.getElementById('stage').className + ' ' + getComputedStyle(document.querySelector('#options .opt .name')).fontSize));
await see(); await r.click(); await see(); await page.keyboard.press('ArrowLeft'); await page.keyboard.press('ArrowLeft'); await see(); console.log('예전 값에서 시작 →', o.join(' | ')); await browser.close();
