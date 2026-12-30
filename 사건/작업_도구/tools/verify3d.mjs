// 내 점검: 에이전트 도구를 안 쓰고 진짜 키만 눌러서 3D 사무실을 본다. 인자: 주소, 저장 폴더
import { launch, toOffice, fps } from './drive.mjs';
const [,, URL_, OUT] = process.argv;
const { browser, page, errors } = await launch();
const warns = []; page.on('console', (m) => { if (m.type() === 'warning') warns.push(m.text()); });
const shot = (n) => page.screenshot({ path: `${OUT}/${n}.png` });
const me = () => page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); const w = v.world; return { x: +w.me.x.toFixed(1), y: +w.me.y.toFixed(1), t: w.target && `${w.target.kind}:${w.target.id}`, place: w.id, is3d: !!v.set, boss: +w.who('boss')?.x.toFixed(0), sweat: w.sweat }; });
const hold = async (keys, ms) => { for (const k of [].concat(keys)) await page.keyboard.down(k); await page.waitForTimeout(ms); for (const k of [].concat(keys)) await page.keyboard.up(k); await page.waitForTimeout(160); };
await toOffice(page, URL_); await page.waitForTimeout(600);
const a = await me(); console.log('시작', JSON.stringify(a)); await shot('v1_시작');
// 걷는 동안 fps
await page.keyboard.down('ArrowLeft'); const f1 = await fps(page); await page.keyboard.up('ArrowLeft'); const b = await me(); await page.waitForTimeout(500); await shot('v2_왼쪽');
console.log('왼쪽 1초', JSON.stringify(b), 'fps', f1);
await page.keyboard.down('ArrowRight'); const f2 = await fps(page); await page.waitForTimeout(900); await page.keyboard.up('ArrowRight'); const c = await me(); await page.waitForTimeout(600); await shot('v3_오른쪽');
console.log('오른쪽 1.9초', JSON.stringify(c), 'fps', f2);
// 한글 입력 상태의 단축키 (ㅜ=N, ㅣ=L, ㅔ=P)
for (const [k, code, id] of [['ㅜ', 'KeyN', 'notebook'], ['ㅣ', 'KeyL', 'laptop'], ['ㅔ', 'KeyP', 'panel']]) {
  await page.evaluate(([key, cd]) => document.dispatchEvent(new KeyboardEvent('keydown', { key, code: cd, bubbles: true })), [k, code]); await page.waitForTimeout(120);
  const open = await page.evaluate((i) => !document.getElementById(i).classList.contains('hidden'), id); console.log(`한글 상태 ${code}: ${open ? '열림' : '안 열림'}`);
  if (open) { await page.keyboard.press('Escape'); await page.evaluate((i) => document.getElementById(i).classList.add('hidden'), id); }
}
// 수첩을 영어 상태로
await page.keyboard.press('n'); await page.waitForTimeout(250); await shot('v4_수첩'); await page.keyboard.press('Escape');
console.log('에러', errors.length, JSON.stringify(errors.slice(0, 5)), '경고', warns.length, JSON.stringify(warns.slice(0, 3)));
await browser.close();
