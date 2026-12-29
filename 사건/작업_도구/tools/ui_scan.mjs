// 화면별로 한 장씩: 지금 UI가 어떤 모양인지 보려고
import { launch, toOffice } from './drive.mjs';
const out = process.argv[2]; const { browser, page, errors } = await launch(); const U = process.env.GAME || 'http://127.0.0.1:8742/';
await page.goto(U); await page.waitForTimeout(900); await page.screenshot({ path: `${out}/1_시작.png` });
await toOffice(page, U); await page.waitForTimeout(800); await page.screenshot({ path: `${out}/2_사무실.png` });
await page.keyboard.press('l'); await page.waitForTimeout(700); await page.screenshot({ path: `${out}/3_노트북.png` }); await page.keyboard.press('Escape'); await page.waitForTimeout(300);
await page.keyboard.press('p'); await page.waitForTimeout(500); await page.screenshot({ path: `${out}/4_AI.png` });
console.log('에러', errors.length); await browser.close();
