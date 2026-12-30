// 원래 대본 그대로 사무실까지. 콘솔 에러와 404를 본다
import { launch, toOffice } from './drive.mjs';
const { browser, page, errors } = await launch(); const t = Date.now();
const fails = []; page.on('requestfailed', (r) => fails.push(r.url()));
await toOffice(page, process.argv[2], { full: true }); await page.waitForTimeout(800); await page.screenshot({ path: `${process.argv[3]}/v0_원래대본.png` });
console.log('원래 대본으로 사무실 도착', ((Date.now() - t) / 1000).toFixed(1) + '초 · 에러', errors.length, JSON.stringify(errors.slice(0, 6)), '· 실패한 요청', fails.length);
await browser.close();
