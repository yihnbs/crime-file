// 카드가 꽂히는 도중에 Space·N·Esc를 마구 눌러도 꼬이지 않는지. 인자: 지도
import { readFileSync } from 'node:fs';
import { boot, sleep } from './polish_lib.mjs';
const map = process.argv[2] ?? '2d'; const { browser, page, errors } = await boot({ url: 'http://127.0.0.1:8771/', map }); await page.waitForSelector('#keys'); let bad = 0; const ok = (n, v) => { if (!v) bad++; console.log(v ? '  됨' : '***안됨', n); };
const all = Object.entries(JSON.parse(readFileSync('../polish_board/backend/content/clues.json'))).map(([id, c]) => ({ id, name: c.name, text: c.text }));
const put = (n) => page.evaluate(async (cs) => { const { store, setState } = await import('/js/api.js'); const s = structuredClone(store.state); s.clues = cs; setState(s); }, all.slice(0, n));
const board = () => page.evaluate(async () => { const { notebook } = await import('/js/ui/notebook.js'); return { open: notebook.isOpen(), n: document.querySelectorAll('#notebook .card').length, hid: [...document.querySelectorAll('#notebook .card')].filter((c) => getComputedStyle(c).visibility === 'hidden' || +getComputedStyle(c).opacity < 1).length }; });
await put(8); await page.keyboard.press('KeyN'); for (let i = 0; i < 25; i++) { await page.keyboard.press('Space'); await sleep(35); }
await sleep(1800); let b = await board(); ok(`꽂히는 중 Space 25번 → 열려 있고 카드가 다 보임 ${JSON.stringify(b)}`, b.open && b.n >= 13 && b.hid === 0);
for (let i = 0; i < 3 && (await board()).open; i++) { await page.keyboard.press('Escape'); await sleep(300); } ok('Esc로 닫힘', !(await board()).open);
await put(12); for (let i = 0; i < 9; i++) { await page.keyboard.press('KeyN'); await sleep(60); } await sleep(1800); b = await board(); ok(`N 9번 → 열린 채로 멀쩡 ${JSON.stringify(b)}`, b.open && b.hid === 0);
for (let i = 0; i < 12; i++) { await page.keyboard.press(['KeyT', 'ArrowRight', 'Space', 'KeyZ'][i % 4]); await sleep(40); } await sleep(700); for (let i = 0; i < 4 && (await board()).open; i++) { await page.keyboard.press('Escape'); await sleep(300); } ok('마구 누른 뒤에도 Esc로 닫힘', !(await board()).open);
const x = () => page.evaluate(() => window.__game?.x ?? null); await page.keyboard.press('KeyN'); await sleep(500); b = await board(); ok('다시 열림', b.open);
console.log('실패', bad, '에러', JSON.stringify(errors.slice(0, 4))); await browser.close();
