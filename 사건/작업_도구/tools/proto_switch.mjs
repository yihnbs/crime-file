// 맵 전환 · 시야 세기 · 새로고침 유지 · 3D 실패 대체
import { begin, engines, peek, sleep, goTo, put, walkTo, menu, shot, closed, GAME } from './proto_game.mjs';
import { launch, toOffice } from './drive.mjs';
let bad = 0; const check = (ok, what) => { if (!ok) bad++; console.log(ok ? '통과' : '*** 실패', what); };
const set = (page, k, v) => page.evaluate(async ([k, v]) => { (await import('/js/settings.js')).settings.set(k, v); }, [k, v]);
const who = (page) => page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); return [v?.set ? '3D' : v?.scene?.key, v?.world?.id, Math.round(v?.world?.me.x), Math.round(v?.world?.me.y), v?.set ? +v.set.rig.turn.toFixed(2) : null]; });
{ const { browser, page, errors } = await begin(); await sleep(600);
  check((await who(page))[0] === '3D', `주소에 아무것도 없으면 3D ${await who(page)}`);
  await put(page, 200, 146, 'side'); await set(page, 'map', '2d'); await sleep(900); let w = await who(page); check(w[0] === 'office' && w[2] === 200 && w[3] === 146, `설정 2d → 그 자리 그대로 2D ${w}`); let e = await engines(page); check(e.three그림 === 0 && e.phaser그림 > 20, JSON.stringify(e)); await shot(page, 'sw_2d');
  await walkTo(page, 220, 146); await set(page, 'map', '3d'); await sleep(900); w = await who(page); check(w[0] === '3D' && Math.abs(w[2] - 220) < 6, `설정 3d → 이어서 3D ${w}`); e = await engines(page); check(e.phaser그림 === 0 && e.three그림 > 0, JSON.stringify(e));
  // 시야 세기
  await put(page, 310, 150, 'side'); const t1 = (await who(page))[4]; await set(page, 'sway', 2); await sleep(1500); const t2 = (await who(page))[4]; await set(page, 'sway', 0); await sleep(1500); const t0 = (await who(page))[4]; check(Math.abs(t1 - 12) < 0.1 && Math.abs(t2 - 24) < 0.1 && t0 === 0, `시야 100% ${t1}도 · 200% ${t2}도 · 0% ${t0}도`);
  await set(page, 'sway', 1.5);
  // 로비에서 바꾸면 다음에 사무실에 들어설 때
  await put(page, 157, 150); await page.keyboard.press('Space'); await sleep(900); await set(page, 'map', '2d'); await sleep(500); w = await who(page); check(w[1] === 'lobby', `로비에서 바꿔도 로비 그대로 ${w}`); await goTo(page, 'exit:office'); await page.keyboard.press('Space'); await sleep(900); w = await who(page); check(w[0] === 'office' && w[1] === 'office', `사무실에 들어서니 2D ${w}`);
  // 새로고침
  await toOffice(page, GAME); await sleep(300); const s = await page.evaluate(async () => { const { settings } = await import('/js/settings.js'); return [settings.get('map'), settings.get('sway')]; }); w = await who(page); check(w[0] === 'office' && s[0] === '2d' && s[1] === 1.5, `새로고침 뒤에도 ${s} ${w}`);
  await toOffice(page, `${GAME}?map=3d`); await sleep(300); w = await who(page); check(w[0] === '3D', `주소 ?map=3d 가 설정(2d)보다 먼저 ${w}`); await put(page, 310, 150, 'side'); w = await who(page); check(Math.abs(w[4] - 18) < 0.1, `저장된 시야 150% → ${w[4]}도`);
  console.log('오류', errors.length, errors.slice(0, 3)); await browser.close(); }
{ const { browser, page, errors, warns } = await (async () => { const o = await launch(); const warns = []; o.page.on('console', (m) => { if (m.type() === 'warning') warns.push(m.text().slice(0, 120)); }); await o.page.addInitScript(() => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, o) { if (t === 'webgl2' && !window.Phaser?.VERSION) return null; if (t === 'webgl2' && this.className === 'off') return null; return g.call(this, t, o); }; }); return { ...o, warns }; })();
  await toOffice(page, GAME); await sleep(500); const w = await who(page); check(w[0] === 'office', `3D 를 못 만들면 2D 로 연다 ${w} · 경고 "${warns[0]}"`); const n = await page.evaluate(() => document.querySelectorAll('#game canvas').length); check(n === 1, `남은 캔버스 ${n}개`); await walkTo(page, 122, 151); check((await peek(page)).target === 'npc:sua', '대체 2D 에서도 걷고 말 걸 수 있다'); console.log('오류', errors.length, errors.slice(0, 2)); await browser.close(); }
console.log('실패', bad);
