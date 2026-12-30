import { launch } from './drive.mjs';
const out = process.argv[2]; const { browser, page, errors } = await launch(); await page.goto(process.env.GAME); await page.waitForTimeout(2500); await page.addStyleTag({ content: '#home{display:none!important}' });
for (const [id, n] of [['bruise', 1]]) {
  await page.evaluate(async ([id, n]) => { const f = await import('/js/witness/film.js'); f.film(id, id === 'bruise' ? ['멍은 보라색으로 익어 가고 있었다. 나란히, 굵은 줄 세 개.'] : ['옥상 문이 열려 있다. 누가 서 있다.', '도와주세요.', '신발이 다가온다. 멈춘다.', '내 손 위에서.']); }, [id, n]);
  for (let i = 0; i < n; i++) { await page.waitForFunction(() => document.querySelector('#film').classList.contains('ready'), null, { timeout: 9000 }); if (i < n - 1) await page.keyboard.press('Space'); await page.waitForTimeout(150); }
  await page.waitForTimeout(700); await page.screenshot({ path: `${out}/${id}.png` }); await page.keyboard.press('Space'); await page.waitForTimeout(500);
}
console.log('에러', errors.length, errors.slice(0, 3)); await browser.close();
