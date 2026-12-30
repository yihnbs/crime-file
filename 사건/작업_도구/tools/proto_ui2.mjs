// AI 패널을 겹친 채 대화하는 화면과, 그 상태에서 걷는 화면
import { begin, goTo, menu, shot, sleep, peek } from './proto_game.mjs';
const { browser, page, errors, warns } = await begin({ map: '3d' }); await sleep(2500);
await page.keyboard.press('p'); await sleep(300); await shot(page, 'u2_panel_walk');
const r = await goTo(page, 'npc:sua'); await sleep(300); await shot(page, 'u2_panel_near'); await page.keyboard.press('Space'); await menu(page); await sleep(300); await shot(page, 'u2_panel_talk');
const info = await page.evaluate(() => { const q = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return [s, Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom), e.className]; }; return [q('#panel'), q('#game'), q('#dialog'), q('#hud'), q('#stage')]; });
console.log(JSON.stringify({ ok: r.ok, p: await peek(page), info, errors, warns })); await browser.close();
