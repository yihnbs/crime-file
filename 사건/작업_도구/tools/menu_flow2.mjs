// 메인 메뉴의 끝내기, 게임 중 메뉴. node menu_flow.mjs <저장폴더>
import { launch, toOffice } from './drive.mjs';
const out = process.argv[2]; const U = process.env.GAME; const { browser, page, errors } = await launch(); let bad = 0;
const ck = (ok, w) => { if (!ok) bad++; console.log('[메뉴]', ok ? '통과' : '*** 실패', w); };
const ev = (f, a) => page.evaluate(f, a); const z = (n) => page.waitForTimeout(n); const K = (k) => page.keyboard.press(k); const shot = (n) => page.screenshot({ path: `${out}/${n}.png` });
const menuOn = () => page.waitForFunction(() => document.getElementById('home').classList.contains('on') && document.querySelectorAll('#home .start').length === 4);
const cur = () => ev(() => document.querySelector('#home .start.on')?.textContent); const open = () => ev(() => !document.getElementById('pause').classList.contains('hidden'));
const me = () => ev(async () => { const w = (await import('/js/stage.js')).view().world; return [Math.round(w.me.x), Math.round(w.me.y)]; });
try {
  await page.goto(U); await menuOn(); await z(1200); ck((await cur()).includes('새로 시작'), '저장이 없으면 새로 시작부터'); await shot('a_저장없음');
  await K('ArrowUp'); ck((await cur()).includes('끝내기'), '흐린 이어하기는 건너뛴다'); await page.locator('#home .start').first().click(); await z(200); ck(await ev(() => document.getElementById('home').classList.contains('on')), '흐린 이어하기는 안 눌린다');
  await K('Space'); await z(200); ck((await cur()).includes('한 번 더'), '끝내기는 한 번 더 묻는다'); await shot('b_끝내기확인');
  await ev(() => { window.close = () => { window.__closed = 1; }; }); await K('Space'); await page.waitForSelector('.off-screen'); await z(700); ck(await ev(() => window.__closed === 1), '창 닫기를 시도한다'); await shot('c_꺼진화면');
  await K('Space'); await z(500); await menuOn(); ck(true, '아무 키나 누르면 다시 켜진다');
  await toOffice(page, U); await page.waitForSelector('#keys, .keys', { timeout: 5000 }).catch(() => {}); await z(1500); await K('Escape'); await z(300); ck(await open(), 'Esc 로 메뉴'); await shot('d_게임중메뉴');
  const a = await me(); await page.keyboard.down('ArrowLeft'); await z(500); await page.keyboard.up('ArrowLeft'); ck(String(a) === String(await me()), '멈춘 동안 안 걷는다');
  await K('n'); await z(200); ck(await ev(() => document.getElementById('notebook').classList.contains('hidden')), '멈춘 동안 수첩이 안 열린다');
  await K('Escape'); await z(200); ck(!(await open()), 'Esc 로 닫힘'); await z(300); ck(!(await open()), '닫히고 다시 안 열린다');
  await page.keyboard.down('ArrowLeft'); await z(600); await page.keyboard.up('ArrowLeft'); ck(String(a) !== String(await me()), '닫으면 다시 걷는다');
  await K('n'); await z(400); await K('Escape'); await z(300); ck(!(await open()), '수첩을 닫는 Esc 는 메뉴를 안 연다');
  await page.click('[data-menu]'); await z(300); ck(await open(), '메뉴 단추'); await page.click('#pause [data-do=save]'); await page.waitForSelector('#slots:not(.hidden)'); await z(600); await shot('d2_저장칸'); await K('Space'); await z(500); ck(await open(), '저장하면 메뉴로 돌아온다'); ck((await page.locator('#toast').textContent()).includes('저장했다'), '저장하기');
  await page.click('#pause [data-do=back]'); await z(200); ck(!(await open()), '계속하기');
  await ev(async () => { const m = await import('/js/ui/dialog.js'); m.talk('sua'); }); await page.waitForFunction(() => !document.querySelector('#dialog').classList.contains('hidden')); await z(600); await K('Escape'); await z(300); ck(await open(), '대화 중에도 메뉴'); await shot('e_대화중메뉴'); await K('Escape'); await z(300); ck(!(await open()) && await ev(() => !document.getElementById('dialog').classList.contains('hidden')), '닫으면 대화가 그대로');
  const b = await me(); await K('Escape'); await z(500); for (let i = 0; i < 9 && (await ev(() => document.querySelector('#pause .cur')?.dataset.do)) !== 'home'; i++) await K('ArrowDown'); console.log('고른 것', await ev(() => document.querySelector('#pause .cur')?.textContent)); await K('Space'); await z(900); await menuOn(); await z(900); ck((await cur()).includes('이어하기'), `메인 화면으로 → ${await cur()}`); await shot('f_저장있음');
  await K('Space'); await page.waitForSelector('#slots:not(.hidden)'); await z(600); await shot('g_불러오기'); await K('Space'); await page.waitForFunction(() => !document.getElementById('hud').classList.contains('hidden') && document.getElementById('lids').className === '', null, { timeout: 25000 }); ck(String(b) === String(await me()), '이어하기로 같은 자리');
} catch (e) { bad++; console.log('*** 멈춤', e.message.split('\n')[0]); await shot('멈춤'); }
console.log(`[메뉴] 끝 · 실패 ${bad} · 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 3))}`); await browser.close();
