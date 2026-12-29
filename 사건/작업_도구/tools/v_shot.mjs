// 마을 시안: node v_shot.mjs <저장파일> <village|village_night>. 게임 화면 그대로 1280×720
import { launch } from './drive.mjs'; import { sleep } from './proto_game.mjs';
const [out, id] = process.argv.slice(2); const { browser, page, errors } = await launch(); page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log('콘솔', m.text().slice(0, 500)); });
try { await page.goto(`${process.env.GAME}?map=3d`);
  await page.evaluate(async (id) => {
    const { PLACES } = await import('/js/places.js'); const { ROOMS } = await import('/js/office3d/rooms.js'); const v = await import('/js/office3d/village.js'); const s = await import('/js/stage.js'); const night = id === 'village_night';
    const at = (id, x, y, flip = false, row = 'down') => ({ id, x, y, row, flip });
    PLACES[id] = { name: '종점', bg: 'ward_bg', fgKey: 'ward_fg', tint: 0xffffff, me: 'sodam', floor: 'marble', fg: [], blocks: [[0, 0, 320, 80]], spots: [], exits: [], extras: [], spawn: { _: { x: 140, y: 140, facing: 'side' } }, npcs: night ? [at('boksun', 140, 100)] : [at('hyesuk', 108, 122, false, 'side'), at('boksun', 88, 114), at('owner', 62, 124), at('eunchan', 188, 126), at('guard', 280, 112), at('jeongsik', 30, 132), at('gapsu', 46, 150), at('suncheol', 78, 148), at('malsuk', 104, 152)] };
    ROOMS[id] = { id, look: night ? v.NIGHT : v.DUSK, build: v.buildVillage, cast: ['sodam', 'hyesuk', 'boksun', 'owner', 'eunchan', 'guard'], anchor: {} };
    const spot = { place: id, x: night ? 60 : 140, y: night ? 150 : 128, row: 'side', flip: !night }; if (window.game instanceof HTMLElement) await s.start(spot); else await s.reopen(id, spot);
  }, id);
  await page.addStyleTag({ content: 'body *:not(:has(canvas)):not(canvas){visibility:hidden!important} #home,#cases,#cover{display:none!important} #game{filter:none!important;opacity:1!important;visibility:visible!important} #game canvas:not(.off){visibility:visible!important}' });
  await sleep(600); await page.screenshot({ path: out });
} catch (e) { console.log('실패', String(e).slice(0, 900)); }
console.log(out.split('/').pop(), '에러', errors.length, errors.slice(0, 3)); await browser.close();
