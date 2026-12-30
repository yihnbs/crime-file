// 사무실 ↔ 로비를 12번 오가고, 2D ↔ 3D 를 8번 바꿔도 쌓이는 것이 없나
import { begin, sleep, engines } from './proto_game.mjs';
const { browser, page, errors, warns } = await begin({}); await sleep(1500);
const mem = () => page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); if (v?.set) window.__r = v; const i = window.__r.set.pipe.renderer.info; return { 캔버스: document.querySelectorAll('#game canvas').length, 텍스처: i.memory.textures, 도형: i.memory.geometries, 셰이더: i.programs.length, phaser물체: window.game.scene.getScene('office')?.children?.length ?? 0, 힙MB: +(performance.memory.usedJSHeapSize / 1048576).toFixed(1) }; });
console.log('처음  ', JSON.stringify(await mem()));
await page.evaluate(async () => { const m = await import('/js/stage.js'); const w = (ms) => new Promise((r) => { setTimeout(r, ms); }); for (let i = 0; i < 12; i++) { await m.view().travel('lobby'); await w(350); await m.view().travel('office'); await w(350); } });
console.log('왕복12', JSON.stringify(await mem()));
await page.evaluate(async () => { const { settings } = await import('/js/settings.js'); const w = (ms) => new Promise((r) => { setTimeout(r, ms); }); for (let i = 0; i < 8; i++) { settings.set('map', i % 2 ? '3d' : '2d'); await w(800); } });
console.log('전환8 ', JSON.stringify(await mem()), JSON.stringify(await engines(page)), '오류', errors.length, '경고', warns.length); await browser.close();
