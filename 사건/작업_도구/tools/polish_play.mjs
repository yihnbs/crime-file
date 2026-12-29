// 한 판을 1분 안에 끝나게 두 토막으로. 인자: 3d|2d, walk(조사 10곳 + 로비·국밥집 왕복) | story(모순 → 부검 → 심문 → 1일차 끝) | lobby(경비원 모순)
import { boot, goTo, go, sleep, settle, state, engines, until, SHOTS } from './polish_lib.mjs';
const [map = '3d', part = 'walk'] = process.argv.slice(2); const url = process.env.GAME || undefined; const T0 = Date.now(); const log = (...a) => console.log(`[${map} ${part} ${((Date.now() - T0) / 1000).toFixed(1)}]`, ...a);
let bad = 0; const check = (ok, what) => { if (!ok) bad++; log(ok ? '통과' : '*** 실패', what); }; const { browser, page, errors, warns } = await boot({ map, listen: false, ...(url && { url }) }); await sleep(700);
const ready = () => page.evaluate(() => { const d = document.querySelector('#dialog'); const t = d.querySelector('.talk'); return !d.classList.contains('hidden') && !t.classList.contains('hidden') && [...t.querySelectorAll('button')].some((b) => !b.disabled); });
const lines = async (ms = 15000) => { const t = Date.now(); while (Date.now() - t < ms) { if (await ready()) return true; await page.keyboard.press('Space'); await sleep(60); } return false; };
const ask = async (n) => { if (await page.isVisible('#dialog .ask-open')) await page.click('#dialog .ask-open'); await page.click(`#dialog .choices button >> nth=${n}`, { timeout: 3000 }); await sleep(150); return lines(); };
const meet = async (who) => { const r = await goTo(page, who, { tries: 12 }); await page.keyboard.press('Space'); await sleep(200); return r.ok && lines(); }; const bye = async () => { await page.click('#dialog .bye'); await sleep(450); };
const look = async (id) => { const r = await goTo(page, `spot:${id}`, { tries: 8 }); if (!r.ok) { check(false, `${id} 까지 걷기 ${JSON.stringify(r)}`); return; } await page.keyboard.press('Space'); await sleep(320); const z = await page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); return (v.lens || v.cam.lens).now[0]; }); const done = await settle(page); await sleep(60); check(done && z > 1.2, `조사 ${id} (배율 ${z.toFixed(1)})`); };
const present = async (i = 0) => { await page.click('#dialog .present'); await page.waitForSelector('#notebook:not(.hidden)'); return i; };
try {
  if (part === 'walk') {
    for (const id of ['server_door', 'trophy', 'phone', 'diary', 'body', 'balloons', 'clock', 'whiteboard', 'sua_desk']) await look(id);
    await go(page, 'lobby'); await look('l_cctv'); await go(page, 'gukbap'); await look('g_menu'); await go(page, 'lobby'); await go(page, 'office'); check((await engines(page)).화면 === (map === '3d' ? '3D' : 'phaser:office'), '사무실로 복귀');
  } else if (part === 'lobby') {
    await go(page, 'lobby'); await look('l_trash'); check(await meet('extra:guard'), '경비원과 대화'); check(await ask(0), '근무를 묻는다'); await present(); await page.locator('#notebook .testimonies li.pick').first().click(); await page.locator('#notebook .clues li.pick').last().click();
    await page.waitForSelector('#bang:not(.hidden)', { timeout: 6000 }); check(true, '경비원 거짓말 → 모순'); check(await lines(), '모순 뒤 메뉴'); await bye(); check(!(await state(page)).busy, '대화 끝');
  } else {
    check(await meet('npc:sua') && await ask(0), '수아'); await bye(); check(await meet('npc:sunja') && await ask(0), '순자'); await bye();
    await page.keyboard.press('KeyL'); await page.waitForSelector('#laptop:not(.hidden)'); await sleep(80); await page.fill('#laptop .searchbar input', '주차'); await page.keyboard.press('Enter'); await page.locator('#laptop .result', { hasText: '주차 기록' }).first().click(); await sleep(300); await page.keyboard.press('Escape'); check((await state(page)).clues.includes('P1'), '노트북 → P1');
    check(await meet('npc:boss') && await ask(0), '대표'); await present(); await page.locator('#notebook .testimonies li.pick', { hasText: '집에서' }).first().click(); await page.locator('#notebook .clues li.pick', { hasText: '주차' }).first().click(); await page.waitForSelector('#bang:not(.hidden)', { timeout: 9000 }); check(true, '대표 모순'); check(await lines(), '모순 뒤 메뉴'); await page.click('#dialog .bye');
    await page.waitForFunction(() => !document.getElementById('black').classList.contains('hidden'), null, { timeout: 9000 }); await sleep(600); const e = await engines(page, 300); check(!e.phaser그림 && !e.three그림, '부검 전화 동안 그리기 쉼');
    for (const t = Date.now(); Date.now() - t < 30000 && !(await page.locator('.interro-pick').count());) { await page.keyboard.press('Space'); await sleep(50); } await page.click('.interro-pick [data-id="sua"]'); await until(page, async () => !!(await import('/js/stage.js')).view()?.setEmotion); await sleep(500); check(await lines(), '심문 시작'); await page.screenshot({ path: `${SHOTS}/play_${map}_심문.png` });
    check(await ask(0), '심문 질문'); let z = 0; for (let i = 0; i < 25 && z !== 3; i++) { await sleep(60); z = await page.evaluate(async () => (await import('/js/stage.js')).view().cam.lens.now[0]); } check(z === 3, `대답하는 얼굴로 다가가 있다 (${z})`); await page.click('#dialog .bye'); await page.waitForSelector('.end', { timeout: 9000 }); check(true, '1일차 종료');
  }
} catch (e) { bad++; log('*** 멈춤', e.message.split('\n')[0]); await page.screenshot({ path: `${SHOTS}/play_${map}_${part}_멈춤.png` }); }
log(`끝 · 실패 ${bad} · 콘솔 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 4))} · 경고 ${warns.length} ${JSON.stringify(warns.slice(0, 3))}`); await browser.close();
