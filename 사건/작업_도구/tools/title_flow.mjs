// 켜자마자 메인 화면 → 새로 시작 → 사건 고르기 → 전화 → 사무실. node title_flow.mjs <full|broken> <저장폴더>
import { launch, fps } from './drive.mjs';
const [mode, out] = process.argv.slice(2); const URL = process.env.GAME || 'http://127.0.0.1:8755/'; let bad = 0;
const check = (ok, what) => { if (!ok) bad++; console.log(`[${mode}]`, ok ? '통과' : '*** 실패', what); };
const { browser, page, errors } = await launch();
await page.route('**/api/scene/{opening,arrival}', (r) => r.fulfill({ json: { lines: [{ who: '나', text: '…' }, { who: '나', text: '…' }] } }));
if (mode === 'broken') await page.route('**/assets/{title,cases,home}/**', (r) => r.abort());
await page.addInitScript(() => { window.__gap = []; let l = 0; const f = (n) => { if (l && n - l > 40) window.__gap.push([Math.round(n), Math.round(n - l)]); l = n; requestAnimationFrame(f); }; requestAnimationFrame(f); });
const ev = (f, a) => page.evaluate(f, a); const sleep = (ms) => page.waitForTimeout(ms);
const until = async (f, what, ms = 20000, press) => { const t0 = Date.now(); while (!(await ev(f))) { if (Date.now() - t0 > ms) throw new Error('시간 초과: ' + what); if (press) await page.keyboard.press('Space'); await sleep(40); } return Date.now() - t0; };
const title = () => { const t = document.getElementById('title'); return !t.classList.contains('hidden') && getComputedStyle(t.querySelector('.menu')).opacity > 0.9; };
const home = () => document.getElementById('home').classList.contains('on') && document.querySelectorAll('#home .start').length === 3;
const cases = () => { const t = document.getElementById('cases'); return !t.classList.contains('hidden') && t.classList.contains('on'); };
const shot = (n) => page.screenshot({ path: `${out}/${mode}_${n}.png` });
try {
  const t0 = Date.now(); await page.goto(URL); await until(home, '메인 화면'); check(true, `메인 화면까지 ${Date.now() - t0}ms, 누른 것 없음`); await sleep(700); await shot('1_메인');
  if (mode === 'full') { await sleep(3300); console.log('  메인 fps', await fps(page)); await shot('2_메인_경찰차'); console.log('  멈칫한 프레임(ms)', JSON.stringify(await ev(() => window.__gap))); }
  check(await ev(() => document.getElementById('dialog').classList.contains('hidden')), '전화는 아직 안 왔다');
  await page.keyboard.press('Space'); await until(cases, '사건 고르기'); await sleep(900); await shot('3_사건_상장전야'); console.log('  사건 고르기 fps', await fps(page));
  await page.keyboard.press('ArrowRight'); await sleep(2300); await shot('4_사건_목격자'); console.log('  fps', await fps(page));
  await page.keyboard.press('ArrowRight'); await sleep(300); await page.keyboard.press('Space'); await sleep(400); check(await ev(cases), '만드는 중인 사건은 시작되지 않는다');
  await page.locator('#cases .case').nth(2).click(); await sleep(900); await shot('5_사건_마을'); console.log('  fps', await fps(page));
  await page.keyboard.press('Escape'); await until(home, '뒤로'); check(await ev(() => document.getElementById('cases').classList.contains('hidden')), 'Esc 로 메인 화면');
  await page.keyboard.press('Space'); await until(cases, '다시 사건 고르기'); await sleep(200); await page.locator('#cases .go').click(); await until(title, '상장 전야 첫 화면'); check(true, '사건을 맡으면 상장 전야 첫 화면'); await sleep(600); await page.keyboard.press('Escape'); await until(cases, '다른 사건 고르기'); check(true, 'Esc 로 다른 사건 고르기'); await sleep(200); await page.keyboard.press('Space'); await until(title, '다시 첫 화면'); if (mode === 'full') { await sleep(4200); console.log('  상장 전야 fps', await fps(page)); } await shot('5b_상장전야'); await page.keyboard.press('Space');
  await until(() => !document.getElementById('dialog').classList.contains('hidden'), '전화'); check(true, '사건을 맡으면 전화가 온다'); await shot('6_전화');
  await until(() => !document.getElementById('hud').classList.contains('hidden') && document.getElementById('title').classList.contains('hidden') && document.getElementById('cases').classList.contains('hidden') && document.getElementById('lids').className === '', '사무실', 40000, true); check(true, '사무실');
} catch (e) { bad++; console.log(`[${mode}] *** 멈춤`, e.message.split('\n')[0]); await shot('멈춤'); }
const errs = mode === 'broken' ? errors.filter((e) => !/ERR_FAILED/.test(e)) : errors;
console.log(`[${mode}] 끝 · 실패 ${bad} · 에러 ${errs.length} ${JSON.stringify(errs.slice(0, 3))}`); await browser.close();
