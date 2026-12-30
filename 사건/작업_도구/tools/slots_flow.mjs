// 저장 칸: 두 사건을 다른 칸에 저장하고, 덮어쓰기를 묻고, 불러와도 칸이 그대로인가. node slots_flow.mjs <저장폴더>
import { launch, toOffice } from './drive.mjs';
const out = process.argv[2]; const U = process.env.GAME; let { browser, page, errors } = await launch(); let bad = 0;
const ck = (ok, w) => { if (!ok) bad++; console.log('[칸]', ok ? '통과' : '*** 실패', w); };
const ev = (f, a) => page.evaluate(f, a); const z = (n) => page.waitForTimeout(n); const K = (k) => page.keyboard.press(k); const shot = (n) => page.screenshot({ path: `${out}/${n}.png` });
const menuOn = async () => { await page.waitForFunction(() => document.getElementById('home').classList.contains('on') && document.querySelectorAll('#home .start').length === 4); await z(700); };
const list = async () => { await page.waitForSelector('#slots:not(.hidden)'); await z(600); }; const rows = () => page.locator('#slots .slot').allTextContents();
const srv = () => ev(async () => (await (await fetch('/api/slots')).json()).slots.map((s) => ({ n: s.n, case: s.case, clues: s.state.clues.length, sid: s.sid, kept: s.kept, time: s.time })));
const st = () => ev(async () => { const { store } = await import('/js/api.js'); const w = (await import('/js/stage.js')).view()?.world; return { sid: store.sid, case: store.state.case ?? 'ipo', clues: store.state.clues.length, seen: [...store.seen], place: w?.id, x: Math.round(w?.me.x), y: Math.round(w?.me.y) }; });
const same = (a, b) => JSON.stringify({ ...a, sid: 0 }) === JSON.stringify({ ...b, sid: 0 });
const inGame = (hud) => page.waitForFunction((h) => !document.getElementById(h).classList.contains('hidden') && document.getElementById('lids').className === '', hud, { timeout: 30000 });
try {
  await toOffice(page, U); await z(1500);
  await ev(async () => { const { api } = await import('/js/api.js'); await api.investigate('trophy'); }); await z(300);
  await K('Control+s'); await list(); ck((await rows()).length === 5, '저장할 때는 1~5번'); await shot('1_빈칸'); await K('ArrowDown'); await K('Space'); await z(700); const A = await st(); await shot('2_저장함');
  ck((await srv()).some((s) => s.n === 2 && s.clues === A.clues), '2번 칸에 들어감');
  await ev(async () => { const { api } = await import('/js/api.js'); await api.investigate('diary'); }); await z(300); const B = await st();
  await K('Control+s'); await list(); ck(await ev(() => document.querySelector('.slot.cur').dataset.n) === '2', '저번에 쓴 칸이 먼저'); await K('Space'); await z(300); ck((await rows())[1].includes('덮어쓴다'), '덮어쓰기는 묻는다'); await shot('3_덮어쓰기');
  await K('ArrowDown'); await z(200); ck(!(await rows())[1].includes('덮어쓴다'), '옮기면 취소'); await K('Space'); await z(700); let s = await srv(); ck(s.find((x) => x.n === 2).clues === A.clues && s.find((x) => x.n === 3).clues === B.clues, '2번은 그대로, 3번에 새로');
  await page.reload(); await menuOn(); await K('Space'); await list(); await shot('4_불러오기'); ck((await rows()).length === 6 && (await rows())[0].startsWith('자동'), '불러올 때는 자동 + 1~5번'); await K('Escape'); await menuOn(); ck(true, 'Esc 로 첫 화면');
  await K('Space'); await list(); await page.click('.slot[data-n="2"]'); await inGame('hud'); await z(700); const C = await st(); ck(same(A, C) && C.sid !== A.sid, `2번으로 돌아감 ${JSON.stringify(A)} ${JSON.stringify(C)}`);
  await ev(async () => { const { api } = await import('/js/api.js'); await api.investigate('cabinet').catch(() => {}); await api.investigate('body').catch(() => {}); }); await z(300); ck((await srv()).find((x) => x.n === 2).clues === A.clues, '불러와서 더 해도 칸은 그대로');
  // 다른 브라우저에서도 보인다 + 다른 사건을 4번에
  await browser.close(); ({ browser, page, errors } = await launch()); await page.goto(U); await menuOn(); ck((await ev(() => document.querySelector('#home .start').textContent)).includes('상장 전야'), '다른 브라우저에서도 이어하기가 보인다');
  await ev(async () => { const j = { method: 'POST', headers: { 'Content-Type': 'application/json' } }; const { sid } = await (await fetch('/api/w/new', { ...j, body: '{}' })).json(); await fetch('/api/w/look', { ...j, body: JSON.stringify({ sid, spot: 'w_hand' }) }); await fetch('/api/slots/4', { ...j, method: 'PUT', body: JSON.stringify({ sid, spot: null, seen: ['w_hand'] }) }); });
  await page.reload(); await menuOn(); await K('Space'); await list(); await shot('5_두사건'); await page.click('.slot[data-n="4"]'); await inGame('whud'); await z(800); let w = await st(); ck(w.case === 'witness' && w.place === 'ward', `목격자 판으로 ${JSON.stringify(w)}`);
  await K('Escape'); await z(500); await page.click('#pause [data-do=save]'); await list(); await shot('6_목격자저장'); await page.click('.slot[data-n="5"]'); await z(700); ck(await ev(() => !document.getElementById('pause').classList.contains('hidden')), '저장하고 메뉴로'); await K('Escape'); await z(300);
  s = await srv(); ck(s.length === 6 && s.find((x) => x.n === 5).case === 'witness' && s.find((x) => x.n === -2).case === 'witness' && s.find((x) => x.n === -1).case === 'ipo', `칸들 ${JSON.stringify(s.map((x) => [x.n, x.case, x.clues]))}`);
  // 서버가 꺼졌을 때
  await page.route('**/api/slots/**', (r) => r.abort()); await K('Control+s'); await page.waitForSelector('#slots:not(.hidden)'); await z(500); await page.click('.slot[data-n="1"]'); await z(400); ck((await page.locator('#toast').textContent()).includes('저장하지 못했다'), '못 하면 말해 준다');
} catch (e) { bad++; console.log('*** 멈춤', e.message.split('\n')[0]); await shot('멈춤'); }
console.log(`[칸] 끝 · 실패 ${bad} · 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 4))}`); await browser.close();
