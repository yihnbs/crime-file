// 한 판 끝까지 (진짜 키). 인자: map(3d|2d), variant(full: 모순으로 부검 / lobby: 로비에서 행동력이 다 떨어져 부검)
import { begin, goTo, peek, menu, shot, sleep, flush, state, engines, closed, dialogOpen } from './proto_game.mjs';
const map = process.argv[2] || '3d'; const variant = process.argv[3] || 'full'; const tag = `play_${map}_${variant}`; const T0 = Date.now();
const log = (...a) => console.log(`[${((Date.now() - T0) / 1000).toFixed(1)}s]`, ...a); let bad = 0; const check = (ok, what) => { if (!ok) bad++; log(ok ? '  통과' : '  *** 실패', what); };
const { browser, page, errors, warns } = await begin({ map });
const S = (id) => `spot:${id}`; const N = (id) => `npc:${id}`;
async function look(id, clue) {
  const r = await goTo(page, S(id)); if (!r.ok) { check(false, `${id} 까지 걷기 ${JSON.stringify(r)}`); return; }
  const label = await page.locator('#prompt').textContent(); const vis = await page.locator('#prompt').isVisible();
  await page.keyboard.press('Space'); await page.waitForFunction(() => !document.getElementById('dialog').classList.contains('hidden'), null, { timeout: 4000 }); const name = await page.locator('#dialog .name').textContent();
  await flush(page); const s = await state(page); check(vis && (!clue || s.clues.includes(clue)), `조사 ${id} "${label}" → ${name}${clue ? ` · ${clue}` : ''} (행동력 ${s.ap}) @${r.x.toFixed(0)},${r.y.toFixed(0)}`);
}
async function meet(id) { const r = await goTo(page, id, { tries: 12 }); if (!r.ok) { check(false, `${id} 까지 걷기 ${JSON.stringify(r)}`); return false; } await page.keyboard.press('Space'); await menu(page); return true; }
const waitMenu = async () => { for (let i = 0; i < 80; i++) { if (await page.evaluate(() => { const d = document.getElementById('dialog'); return !d.querySelector('.talk').classList.contains('hidden') && !d.classList.contains('thinking'); })) return; await page.keyboard.press('Space'); await sleep(110); } };
async function ask(id, topic) { if (!(await meet(N(id)))) return; const f = await page.evaluate(async () => { const w = (await import('/js/stage.js')).view().world; return [w.me.row, w.me.flip, ...w.cast.map((c) => `${c.id}:${c.row}${c.flip ? '←' : ''}`)].join(' '); }); await page.click('#dialog .ask-open'); const b = topic ? page.locator('#dialog .choices button', { hasText: topic }) : page.locator('#dialog .choices button'); await b.first().click(); await sleep(250); await waitMenu(); const s = await state(page); check(true, `대화 ${id} (행동력 ${s.ap}, 증언 ${s.said}) 보는 쪽 ${f}`); }
async function travel(to, name) { const from = (await peek(page)).place; const r = await goTo(page, `exit:${to}`); if (!r.ok) { check(false, `${to} 출구까지 ${JSON.stringify(r)}`); return; } await page.keyboard.press('Space'); await page.waitForFunction(async (to) => (await import('/js/stage.js')).view()?.world?.id === to, to, { timeout: 5000, polling: 40 }); await sleep(420); const p = await peek(page); const e = await engines(page); const want = to === 'office' && map === '3d' ? '3D' : 'phaser:office'; check(e.화면 === want && (want === '3D' ? e.phaser그림 === 0 && e.phaser캔버스 === 'hidden' : e.three그림 === 0 && (map === '2d' || e.three캔버스 === 'hidden')), `${from} → ${to}: 시작 (${p.x},${p.y}) ${JSON.stringify(e)}`); await shot(page, `${tag}_${name}`); }
try {
  const e0 = await engines(page); check(e0.화면 === (map === '3d' ? '3D' : 'phaser:office'), `첫 화면 ${JSON.stringify(e0)}`);
  if (variant === 'full') {
    for (const [id, c] of [['server_door'], ['cabinet'], ['trophy', 'W1'], ['phone'], ['diary', 'T4'], ['body'], ['balloons'], ['clock'], ['whiteboard'], ['sua_desk']]) await look(id, c);
    await travel('lobby', '로비'); await look('l_cctv'); { const r = await goTo(page, 'extra:guard'); await page.keyboard.press('Space'); await sleep(300); await waitMenu(); const n = await page.locator('#dialog .name').textContent(); await page.click('#dialog .bye'); await closed(page); check(r.ok, `조연과 대화: ${n}`); }
    await travel('gukbap', '국밥집'); await look('g_menu'); await travel('lobby', '로비2'); await travel('office', '복귀');
    await ask('sua'); await page.click('#dialog .bye'); await closed(page); await ask('sunja'); await page.click('#dialog .bye'); await closed(page);
    await page.keyboard.press('l'); await page.waitForSelector('#laptop:not(.hidden)'); const b0 = await peek(page); await page.keyboard.down('ArrowRight'); await sleep(300); await page.keyboard.up('ArrowRight'); const b1 = await peek(page); check(b0.x === b1.x, '노트북을 연 동안 안 걷는다');
    await page.fill('#laptop .searchbar input', '주차'); await page.keyboard.press('Enter'); await page.locator('#laptop .result', { hasText: '주차 기록' }).first().click(); await sleep(400); await page.keyboard.press('Escape'); check((await state(page)).clues.includes('P1'), '노트북에서 주차 기록 → P1');
    await ask('boss', '행적'); await page.click('#dialog .present'); await page.waitForSelector('#notebook:not(.hidden)'); await page.locator('#notebook .testimonies li.pick', { hasText: '집에서' }).first().click(); await page.locator('#notebook .clues li.pick', { hasText: '주차' }).first().click();
    await page.waitForSelector('#bang:not(.hidden)', { timeout: 9000 }); check(true, '모순 발견'); await shot(page, `${tag}_모순`); await waitMenu(); await page.click('#dialog .bye');
  } else {
    for (const [id, c] of [['trophy', 'W1'], ['phone'], ['diary', 'T4']]) await look(id, c);
    await ask('sua'); await page.click('#dialog .bye'); await closed(page); await ask('sunja'); await page.click('#dialog .bye'); await closed(page); await ask('boss'); await page.click('#dialog .bye'); await closed(page); await travel('lobby', '로비');
    const r = await goTo(page, S('l_trash')); check(r.ok, '휴지통까지'); await page.keyboard.press('Space'); await sleep(300); await flush(page, 6000);
  }
  // 부검 전화
  await page.waitForFunction(() => !document.getElementById('black').classList.contains('hidden'), null, { timeout: 9000 }); await sleep(700); const e1 = await engines(page); check(e1.phaser그림 === 0 && e1.three그림 === 0, `부검 전화(까만 화면) 동안 둘 다 쉼 ${JSON.stringify(e1)}`);
  const t1 = Date.now(); while (Date.now() - t1 < 40000 && !(await page.locator('.interro-pick').count())) { await page.keyboard.press('Space'); await sleep(90); }
  await sleep(300); await shot(page, `${tag}_고르기`); await page.click(`.interro-pick [data-id="${variant === 'full' ? 'boss' : 'sua'}"]`);
  await page.waitForFunction(async () => (await import('/js/stage.js')).view()?.setEmotion, null, { timeout: 8000, polling: 50 }); for (let i = 0; i < 120; i++) { if (await page.evaluate(() => { const d = document.getElementById('dialog'); return d.classList.contains('interro') && !d.querySelector('.talk').classList.contains('hidden'); })) break; await page.keyboard.press('Space'); await sleep(110); }
  await sleep(300); const e2 = await engines(page); check(e2.화면 === 'phaser:interro' && e2.three그림 === 0, `심문실 ${JSON.stringify(e2)}`); await shot(page, `${tag}_심문실`);
  await page.click('#dialog .ask-open'); await page.locator('#dialog .choices button').first().click(); await sleep(300); await waitMenu(); check(true, '심문 질문 1번'); await page.click('#dialog .bye');
  await page.waitForSelector('.end', { timeout: 9000 }); await sleep(1800); const e3 = await engines(page); check(e3.phaser그림 === 0 && e3.three그림 === 0, `1일차 종료 ${JSON.stringify(e3)} "${(await page.locator('.end p').first().textContent())}"`); await shot(page, `${tag}_끝`);
  // 다음 날이 생겼을 때를 대비: 덮개를 걷으면 사무실이 그 자리 그대로 있나
  const back = await page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); return { 씬: v?.set ? '3D' : v?.scene?.key, 장소: v?.world?.id, 자리: [v.world.me.x.toFixed(0), v.world.me.y.toFixed(0)] }; }); log('  심문 뒤 낮 씬', JSON.stringify(back)); check(back.장소 === (variant === 'full' ? 'office' : 'lobby'), '심문 뒤 낮 장소로 돌아와 있다');
} catch (e) { bad++; log('*** 멈춤', e.message.split('\n')[0]); await shot(page, `${tag}_멈춤`); }
log(`끝 · 실패 ${bad} · 콘솔 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 5))} · 경고 ${warns.length} ${JSON.stringify(warns.slice(0, 4))}`); await browser.close();
