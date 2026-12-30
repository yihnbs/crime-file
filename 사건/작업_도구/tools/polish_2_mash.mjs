// 2 조사: Space 를 마구 눌러도 꼬이지 않나. 인자: 3d|2d, 물건
import { boot, go, goTo, sleep, settle, state, hold, peek } from './polish_lib.mjs';
const [map = '3d', id = 'trophy'] = process.argv.slice(2); const { browser, page, errors, warns } = await boot({ map }); await sleep(700); let bad = 0; const check = (ok, what) => { if (!ok) bad++; console.log(ok ? '통과' : '*** 실패', what); };
if (id.startsWith('l_')) await go(page, 'lobby');
const lens = () => page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); const l = v.lens || v.cam.lens; const h = l.home(); return { t: l.t, home: l.now.every((n, i) => Math.abs(n - h[i]) < 0.01), z: l.now[0] }; });
await goTo(page, `spot:${id}`); const ap0 = (await state(page)).ap;
for (let i = 0; i < 60; i++) { await page.keyboard.press('Space'); await sleep(18 + (i * 7) % 30); }
check(await settle(page), '마구 눌러도 대화창이 닫힌다'); let l = await lens(); check(l.t === 1 && l.home, `카메라가 제자리 ${JSON.stringify(l)}`); const s = await state(page); check(!s.busy && ap0 - s.ap === 1, `행동력은 한 번만 쓴다 (${ap0} → ${s.ap})`);
// 다가가는 도중에 넘기고, 돌아오는 도중에 또 누르고, 돌아오는 도중에 걷기
await page.keyboard.press('Space'); await sleep(90); await page.keyboard.press('Space'); await sleep(260); await settle(page); await page.keyboard.press('Space'); await sleep(500); l = await lens(); check(l.z > 1.4 && !l.home, `돌아오다 다시 다가간다 ${JSON.stringify(l)}`); await page.keyboard.press('Space'); await sleep(40); while (await page.evaluate(() => !document.getElementById('dialog').classList.contains('hidden'))) { await page.keyboard.press('Space'); await sleep(50); }
const a = await peek(page); await hold(page, 'ArrowDown', 200); const b = await peek(page); check(b.y > a.y + 3, '돌아오는 동안에도 걸을 수 있다'); await sleep(500); l = await lens(); check(l.home, '걸은 뒤 제자리');
// 서버가 거절할 때 (행동력 없음)
await goTo(page, `spot:${id}`); await page.route('**/api/investigate', (r) => r.fulfill({ status: 409, json: { detail: { error: 'no_ap', message: '오늘은 더 움직일 힘이 없다.' } } })); await page.keyboard.press('Space'); await sleep(900); l = await lens(); check(l.home && !(await state(page)).busy, '거절당하면 카메라가 돌아온다'); const n = errors.filter((e) => !/409/.test(e)); check(!n.length && !warns.length, `에러 ${JSON.stringify(n)} 경고 ${JSON.stringify(warns)}`);
console.log('실패', bad); await browser.close();
