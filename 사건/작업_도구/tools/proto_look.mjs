// 한 자리에 세우고 전체 화면 저장. 인자: 이름 x y 방향 [너비 높이 dpr] [대표를 복도로(1)]
import { begin, put, shot, sleep, peek } from './proto_game.mjs';
const [name, x, y, row, w = 1280, h = 720, dpr = 1, near = 0] = process.argv.slice(2);
const { browser, page, errors, warns } = await begin({ map: process.env.MAP || '3d', width: +w, height: +h, dpr: +dpr }); await sleep(3400);
if (+near) await page.evaluate(async () => { const s = (await import('/js/stage.js')).view().world; Object.assign(s.who('boss'), { x: 140, y: 147, flip: false }); s.patrol = { to: 'home', wait: 99 }; });
await put(page, +x, +y, row === 'left' || row === 'right' ? 'side' : row, row === 'left', 1300); await shot(page, name); console.log(JSON.stringify(await peek(page)), errors.length, warns.length); await browser.close();
