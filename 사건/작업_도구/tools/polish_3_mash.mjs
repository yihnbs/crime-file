// 3 대화: 말 걸기부터 질문·대답까지 Space 를 마구 누르며 지나가고, 거절당할 때도 본다. 인자: 3d|2d
import { boot, goTo, go, sleep, settle, state } from './polish_lib.mjs';
const map = process.argv[2] || '3d'; const { browser, page, errors, warns } = await boot({ map }); await sleep(700); let bad = 0; const check = (ok, what) => { if (!ok) bad++; console.log(ok ? '통과' : '*** 실패', what); };
const lens = () => page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); const l = v.lens || v.cam.lens; const h = l.home(); return { t: l.t, home: l.now.every((n, i) => Math.abs(n - h[i]) < 0.6), z: +l.now[0].toFixed(2) }; });
const ready = () => page.evaluate(() => { const d = document.querySelector('#dialog'); const t = d.querySelector('.talk'); return !d.classList.contains('hidden') && !t.classList.contains('hidden') && [...t.querySelectorAll('button')].some((b) => !b.disabled); });
const mash = async (ms) => { const t0 = Date.now(); while (Date.now() - t0 < ms && !(await ready())) { await page.keyboard.press('Space'); await sleep(12 + Math.random() * 25); } return ready(); };
const ask = async (n) => { if (await page.isVisible('#dialog .ask-open')) await page.click('#dialog .ask-open'); await page.click(`#dialog .choices button >> nth=${n}`); };
await goTo(page, 'npc:sua'); await page.keyboard.press('Space'); check(await mash(4000), '말 걸고 연타 → 메뉴'); await sleep(400); check((await lens()).z > 1.4, `카메라가 가까이 ${JSON.stringify(await lens())}`);
await ask(0); let t0 = Date.now(); check(await mash(6000), `질문하고 연타 → 메뉴 (${Date.now() - t0}ms)`); await ask(1); check(await mash(6000), '또 질문하고 연타');
await page.route('**/api/talk', (r) => r.fulfill({ status: 409, json: { detail: { error: 'too_many', message: '잠깐 뒤에 다시' } } })); const before = await page.textContent('#dialog .text'); await ask(0); await sleep(700);
check(await ready() && (await page.textContent('#dialog .text')) === before && (await page.textContent('#dialog .name')) === '백수아', '거절당하면 아까 화면으로'); await page.unroute('**/api/talk');
// 느린 답 (진짜 AI 는 몇 초 걸린다)
await page.route('**/api/talk', async (r) => { await sleep(1500); await r.continue(); }); await ask(0); await sleep(1100); check(await page.evaluate(() => document.querySelector('#dialog').classList.contains('thinking')), '답을 기다리는 동안 ⋯'); check(await mash(6000), '느린 답도 온다'); await page.unroute('**/api/talk');
await page.click('#dialog .bye'); await sleep(500); check((await lens()).home && !(await state(page)).busy, `끝내면 제자리 ${JSON.stringify(await lens())}`);
if (map === '2d') { await go(page, 'lobby'); await goTo(page, 'extra:guard'); await page.keyboard.press('Space'); check(await mash(6000), '경비원 연타 → 메뉴'); await ask(0); check(await mash(8000), '경비원 질문 연타'); await page.click('#dialog .bye'); await sleep(500); check((await lens()).home, '경비원 끝'); }
const e = errors.filter((x) => !/409/.test(x)); check(!e.length && !warns.length, `에러 ${JSON.stringify(e)} 경고 ${JSON.stringify(warns)}`); console.log(map, '실패', bad); await browser.close();
