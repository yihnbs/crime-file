// 시안 AB를 진짜 키 입력으로 걸어 보고 화면이 실제로 달라지는지, 콘솔 에러가 없는지 본다
import { launch } from './drive.mjs';
const { browser, page, errors } = await launch();
try {
  await page.goto('http://127.0.0.1:8741/proto3d/index.html?v=ab');
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${process.argv[2]}/ab_start.png` });
  await page.keyboard.down('ArrowLeft'); await page.waitForTimeout(1600); await page.keyboard.up('ArrowLeft'); await page.waitForTimeout(700);
  await page.screenshot({ path: `${process.argv[2]}/ab_left.png` });
  await page.keyboard.down('ArrowRight'); await page.waitForTimeout(3600); await page.keyboard.up('ArrowRight'); await page.waitForTimeout(700);
  await page.screenshot({ path: `${process.argv[2]}/ab_right.png` });
  console.log('errors', errors.length, errors.slice(0, 3));
} finally { await browser.close(); }
