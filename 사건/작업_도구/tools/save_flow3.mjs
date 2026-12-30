// 저장·이어하기·새로 시작. node save_flow.mjs <day|night> <저장폴더>
import { launch } from './drive.mjs';
import { goTo, sleep, flush, state } from './proto_game.mjs';
const [part, out] = process.argv.slice(2); const U = process.env.GAME; const { browser, page, errors } = await launch(); let bad = 0;
const check = (ok, what) => { if (!ok) bad++; console.log(`[${part}]`, ok ? '통과' : '*** 실패', what); };
await page.route('**/api/scene/{opening,arrival,autopsy}', (r) => r.fulfill({ json: { lines: [{ who: '나', text: '…' }, { who: '나', text: '…' }] } }));
const ev = (f, a) => page.evaluate(f, a);
const until = async (f, what, press, ms = 25000) => { const t = Date.now(); while (!(await ev(f))) { if (Date.now() - t > ms) throw new Error('시간 초과: ' + what); if (press) await page.keyboard.press('Space'); await sleep(90); } };
const playing = () => !!window.game && !document.getElementById('hud').classList.contains('hidden') && document.getElementById('dialog').classList.contains('hidden') && document.getElementById('lids').className === '';
const menu = () => document.getElementById('home').classList.contains('on');
const cases = () => document.getElementById('cases').classList.contains('on');
const rows = () => ev(() => [...document.querySelectorAll('#home .start')].map((b) => b.textContent + (b.classList.contains('on') ? ' ◀' : '')));
const where = () => ev(async () => { const w = (await import('/js/stage.js')).view()?.world; const { store } = await import('/js/api.js'); return { place: w?.id, x: Math.round(w?.me.x), y: Math.round(w?.me.y), sid: store.sid, ap: store.state?.ap, seen: [...store.seen], clues: store.state?.clues.map((c) => c.id) }; });
const again = async () => { await page.reload(); await until(menu, '메뉴'); await sleep(500); };
try {
  await page.goto(U); await until(playing, '첫 사무실', true); await sleep(300);
  if (part === 'day') {
    const r = await goTo(page, 'spot:trophy'); check(r.ok, '트로피까지'); await page.keyboard.press('Space'); await sleep(500); await flush(page);
    await goTo(page, 'exit:lobby'); await page.keyboard.press('Space'); await page.waitForFunction(async () => (await import('/js/stage.js')).view()?.world?.id === 'lobby', null, { timeout: 6000 }); await sleep(600);
    await page.keyboard.down('ArrowLeft'); await sleep(500); await page.keyboard.up('ArrowLeft'); await sleep(200);
    await page.keyboard.press('Control+s'); await page.waitForSelector('#slots:not(.hidden)'); await sleep(600); await page.keyboard.press('Space'); await sleep(500); const a = await where(); check((await page.locator('#toast').textContent()).includes('저장했다'), '저장 버튼 알림'); await page.screenshot({ path: `${out}/1_저장.png` });
    await again(); console.log('  메뉴', JSON.stringify(await rows())); await page.screenshot({ path: `${out}/2_메뉴.png` }); check((await rows()).length === 4 && (await rows())[0].includes('◀'), '이어하기가 먼저 골라져 있다');
    await page.keyboard.press('Space'); await page.waitForSelector('#slots:not(.hidden)'); await sleep(600); await page.keyboard.press('Space'); await until(playing, '이어하기'); await sleep(400); const b = await where(); check(JSON.stringify(a) === JSON.stringify(b), `그대로 이어짐 ${JSON.stringify(b)}`); await page.screenshot({ path: `${out}/3_이어하기.png` });
    await sleep(1800); await page.keyboard.press('Control+s'); await page.waitForSelector('#slots:not(.hidden)'); await sleep(500); check(true, '단축키로 저장 칸'); await page.keyboard.press('Escape'); await sleep(200); await page.evaluate(async () => { const { api } = await import('/js/api.js'); await api.investigate('diary'); }); await sleep(400);
    await again(); await page.keyboard.press('ArrowDown'); await page.keyboard.press('Space'); await until(cases, '사건 고르기'); await sleep(200); const ask = () => page.locator('#cases .go').textContent(); await page.keyboard.press('Space'); await sleep(200); check((await ask()).includes('한 번 더') && await ev(cases), `새로 시작은 한 번 더 묻는다 ${await ask()}`); await page.screenshot({ path: `${out}/4_새로시작.png` });
    await page.keyboard.press('ArrowRight'); await page.keyboard.press('ArrowLeft'); check(!(await ask()).includes('한 번 더'), '옮기면 취소'); await page.keyboard.press('Escape'); await until(menu, '뒤로'); check((await rows()).length === 4 && (await rows())[1].includes('◀'), '뒤로 가면 새로 시작이 골라져 있다'); await page.keyboard.press('Space'); await until(cases, '다시 사건 고르기'); await sleep(200); await page.keyboard.press('Space'); await page.keyboard.press('Space');
    await until(playing, '새 판', true); await sleep(300); const d = await where(); check(d.sid !== a.sid && d.ap === 6 && d.place === 'office' && !d.seen.length, `새 판 ${JSON.stringify(d)}`);
  } else {
    await ev(async () => { const { api, store } = await import('/js/api.js'); for (const o of Object.values(['trophy', 'diary', 'l_trash', 'g_pos', 'cabinet', 'body'])) await api.investigate(o).catch(() => {}); for (const n of ['sua', 'boss', 'sunja']) if (store.state.phase === 'day') await api.talk(n).catch(() => {}); });
    const p = await ev(async () => (await import('/js/api.js')).store.state.phase); check(p === 'evening', `저녁이 됨 (${p})`);
    await again(); console.log('  메뉴', JSON.stringify(await rows())); await page.keyboard.press('Space'); await until(() => !!document.querySelector('.interro-pick'), '심문 상대 고르기', true); check(true, '밤: 부검 전화부터 이어짐');
    await page.click('.interro-pick [data-id="sunja"]'); const asking = () => { const d = document.getElementById('dialog'); return d.classList.contains('interro') && !d.classList.contains('hidden') && !d.querySelector('.talk').classList.contains('hidden') && !d.classList.contains('thinking'); };
    await until(asking, '심문 시작', true); if (await page.locator('#dialog .ask-open').isVisible()) await page.click('#dialog .ask-open'); await page.locator('#dialog .choices button').first().click(); await sleep(400); await until(asking, '대답', true); const left = await ev(async () => (await import('/js/api.js')).store.state.interro);
    await again(); console.log('  메뉴', JSON.stringify(await rows())); await page.keyboard.press('Space'); await until(asking, '심문 이어하기', true); const now = await ev(async () => (await import('/js/api.js')).store.state.interro); check(JSON.stringify(left) === JSON.stringify(now), `심문 이어짐 ${JSON.stringify(now)}`); await sleep(500); await page.screenshot({ path: `${out}/5_심문.png` });
    await page.click('#dialog .bye'); await until(() => !!document.querySelector('.end'), '하루 끝'); check(true, '1일차 종료'); await sleep(900);
    await again(); console.log('  메뉴', JSON.stringify(await rows())); await page.keyboard.press('Space'); await until(() => !!document.querySelector('.end'), '하루 끝 이어하기'); check(true, '끝난 판도 이어짐');
  }
} catch (e) { bad++; console.log(`[${part}] *** 멈춤`, e.message.split('\n')[0]); await page.screenshot({ path: `${out}/멈춤_${part}.png` }); }
console.log(`[${part}] 끝 · 실패 ${bad} · 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 4))}`); await browser.close();
