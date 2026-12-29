// 그림 목록 페이지 확인: 개수, 꼭 필요함이 먼저인지, 체크가 새로고침 뒤에도 남는지, 복사가 프롬프트만 복사하는지
import { chromium } from 'playwright';
const U = 'file:///private/tmp/claude-501/s/604077061137/scratchpad/wt_cs/' + encodeURI('사건/그림_목록.html');
const b = await chromium.launch({channel:'chrome'}); const c = await b.newContext({ permissions: ['clipboard-read', 'clipboard-write'], viewport: { width: 1200, height: 900 } });
const pg = await c.newPage(); const errs = []; pg.on('pageerror', e => errs.push(String(e))); await pg.goto(U);
console.log('맨 위:', await pg.innerText('#top'));
console.log('카드 수:', await pg.locator('section.card').count(), '/ 깨진 그림:', await pg.evaluate(() => [...document.images].filter(i => !i.naturalWidth).length));
console.log('순서:', (await pg.evaluate(() => [...document.querySelectorAll('section.card')].map(s => s.querySelector('h3 span').textContent))).join(' | '));
await pg.locator('input[type=checkbox]').nth(0).check(); await pg.locator('input[type=checkbox]').nth(3).check();
console.log('체크 뒤:', await pg.innerText('#top')); await pg.reload(); console.log('새로고침 뒤:', await pg.innerText('#top'));
await pg.locator('button').nth(0).click(); const clip = await pg.evaluate(() => navigator.clipboard.readText());
console.log('복사한 글이 프롬프트와 같은가:', clip === await pg.evaluate(() => document.querySelector('pre').textContent), clip.length + '자');
await pg.evaluate(() => localStorage.clear()); await pg.reload(); console.log('오류:', errs.length);
await pg.screenshot({ path: '/private/tmp/claude-501/s/604077061137/scratchpad/pic_list.png' }); await b.close();
