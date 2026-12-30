import { launch, toOffice, fps } from './drive_guest.mjs';
const { browser, page, errors } = await launch(); const t = Date.now();
try { await page.goto(process.argv[2]); await page.waitForFunction(() => document.getElementById('home').classList.contains('on'), null, { timeout: 45000 }); console.log('첫 화면', Date.now() - t, 'ms'); await toOffice(page, process.argv[2]); console.log('사무실까지', Date.now() - t, 'ms fps', await fps(page)); await page.screenshot({ path: process.argv[3] }); } catch (e) { console.log('멈춤', e.message.split('\n')[0]); }
console.log('에러', errors.length, errors.slice(0, 3)); await browser.close();
