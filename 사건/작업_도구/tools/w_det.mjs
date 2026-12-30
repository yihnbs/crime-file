// 형사가 혼자 수사하고 따지러 오는지. node w_det.mjs <저장폴더>
import { launch } from './drive.mjs';
import { goTo, sleep } from './proto_game.mjs';
const out = process.argv[2]; const U = process.env.GAME; const { browser, page, errors } = await launch(); let bad = 0;
const check = (ok, w) => { if (!ok) bad++; console.log(ok ? '통과' : '*** 실패', w); }; const shot = (n) => page.screenshot({ path: `${out}/${n}.png` });
const ev = (f, a) => page.evaluate(f, a);
const ui = () => ev(async () => { const v = (s) => { const e = document.querySelector(s); return !!e && !e.classList.contains('hidden'); }; const { store } = await import('/js/api.js'); return { free: (await import('/js/witness/main.js')).free(), dialog: v('#dialog'), menu: v('#dialog') && v('#dialog .talk'), film: v('#film'), text: document.querySelector('#dialog .text').textContent, home: document.getElementById('home').classList.contains('on'), cases: document.getElementById('cases').classList.contains('on'), d: store.state?.detective, ch: store.state?.chapter, said: store.state?.people?.det?.greeting }; });
const until = async (f, w, press = true, ms = 20000) => { const t = Date.now(); for (;;) { const u = await ui(); if (f(u)) return u; if (Date.now() - t > ms) { await shot('멈춤'); throw new Error(`시간 초과 ${w} ${JSON.stringify(u)}`); } if (press && (u.dialog || u.film) && !u.menu) await page.keyboard.press('Space'); await sleep(90); } };
const type = async (t) => { await page.locator('#dialog .free input').click(); await page.keyboard.type(t, { delay: 10 }); await page.keyboard.press('Enter'); await sleep(400); await until((u) => u.menu || !u.dialog, '대답'); };
const talk = async (id, words) => { const r = await goTo(page, `npc:${id}`); if (!r.ok) throw new Error(`못 감 ${id}`); await page.keyboard.press('Space'); await until((u) => u.menu, id); for (const w of words) await type(w); if ((await ui()).menu) await page.click('#dialog .bye'); };
const recall = async (w) => { await page.keyboard.press('r'); await sleep(300); await page.locator('#recall input').fill(w); await page.keyboard.press('Enter'); await until((u) => u.film, w, false); await until((u) => !u.film, '끝'); };
try {
  await page.goto(U); await until((u) => u.home, '메뉴', false); await sleep(1300); await ev(async () => { const m = await import('/js/witness/api.js'); window.__w = m.witness; });
  // 메뉴를 거쳐 목격자로 들어간다 (w_play3.mjs 와 같은 길)
  await page.keyboard.press('ArrowDown'); for (let i = 0; i < 3 && !(await ui()).cases; i++) { const on = await ev(() => document.querySelector('#home .start.on')?.textContent); if (/새로/.test(on)) await page.keyboard.press('Space'); else await page.keyboard.press('ArrowUp'); await sleep(900); }
  await until((u) => u.cases, '사건', false); for (let i = 0; i < 3; i++) { if (/목격자/.test(await page.locator('#cases .case.on').textContent())) break; await page.keyboard.press('ArrowRight'); await sleep(300); } await sleep(500); await page.keyboard.press('Space');
  await page.waitForFunction(() => document.querySelector('#wtitle').classList.contains('on')); await sleep(5200); await page.keyboard.press('Space'); await until((u) => u.dialog, '오프닝', false); await until((u) => u.free, '1장'); await sleep(300);
  await goTo(page, 'spot:w_hand'); await page.keyboard.press('Space'); await sleep(400); await until((u) => u.free, '거울'); await recall('비'); await until((u) => u.free && u.ch === 2, '2장');
  await goTo(page, 'exit:hall'); await page.keyboard.press('Space'); await sleep(1800); await until((u) => u.free, '복도');
  await talk('det', ['저는 옥상에 안 갔어요']); 
  let u = await until((x) => x.d?.ask && x.menu && /옥상에 안 갔다고/.test(x.text), '따지러 옴'); check(u.d.belief < 40, `의심 ${u.d.belief}`); await sleep(500); await shot('1_따짐');
  await page.keyboard.press('Escape'); await sleep(300); await until((x) => x.free, '피함'); u = await ui(); check(u.d.ask === null && u.d.belief === 32, `대답을 피함 → ${u.d.belief}`); check(/확인할 게/.test(u.said), `인사가 차가워짐: ${u.said}`);
  await page.keyboard.press('p'); await sleep(400); await shot('2_AI모니터'); await page.keyboard.press('p');
  await goTo(page, 'exit:ward'); await page.keyboard.press('Space'); await sleep(1800); await until((x) => x.free, '병실');
  await talk('sunja', ['사실 다인이랑 싸웠어요', '저 무서워요']); await sleep(2500); u = await ui(); check(!!u.d.ask && u.free, '형사가 없는 방에서는 안 튀어나온다');
  await goTo(page, 'exit:hall'); await page.keyboard.press('Space'); u = await until((x) => x.menu && /어르신한테는/.test(x.text), '들어가자 따짐'); check(true, u.text); await sleep(400); await shot('3_할머니에게_들음');
  await page.locator('#dialog .choices button', { hasText: '잘못 말했어요' }).first().click(); await until((x) => x.free, '고침'); u = await ui(); check(!u.d.ask, `고쳐 말함 → ${u.d.belief}`);
} catch (e) { bad++; console.log('*** 멈춤', e.message); }
console.log(`끝 · 실패 ${bad} · 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 5))}`); await browser.close();
