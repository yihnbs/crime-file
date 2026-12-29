// 5 추리 보드 화면 보기. 인자: 1|10|all|old, 지도. 1 = 시작 직후, 10 = 진짜 키로 돌아다닌 뒤, all = 새 이야기의 증거·증언 전부를 상태에 넣어서
import { readFileSync } from 'node:fs';
import { boot, goTo, go, sleep, state, settle, SHOTS } from './polish_lib.mjs';
const [what = '1', map = '2d'] = process.argv.slice(2); const url = what === 'old' ? 'http://127.0.0.1:8772/' : 'http://127.0.0.1:8771/';
const { browser, page, errors, warns } = await boot({ url, map }); await page.waitForSelector('#keys'); await page.addStyleTag({ content: '#toast{display:none}' }); const shot = (n) => page.screenshot({ path: `${SHOTS}/5_${what}_${n}.png` });
const ready = () => page.evaluate(() => { const t = document.querySelector('#dialog .talk'); return !t.classList.contains('hidden') && [...t.querySelectorAll('button')].some((b) => !b.disabled); }); const lines = async () => { for (let i = 0; i < 200 && !(await ready()); i++) { await page.keyboard.press('Space'); await sleep(40); } };
const ask = async (n) => { if (await page.isVisible('#dialog .ask-open')) await page.click('#dialog .ask-open'); await page.click(`#dialog .choices button >> nth=${n}`); await sleep(120); await lines(); };
const look = async (id) => { await goTo(page, `spot:${id}`); await page.keyboard.press('Space'); await sleep(250); await settle(page); };
if (what === '10' || what === 'old') {
  await page.keyboard.press('KeyL'); for (const q of ['주차', '출입']) { await page.fill('#laptop .searchbar input', q); await page.keyboard.press('Enter'); await sleep(250); const n = Math.min(3, await page.locator('#laptop .result:not(.locked)').count()); for (let i = 0; i < n; i++) { await page.locator('#laptop .result:not(.locked)').nth(i).click({ timeout: 800 }).catch(() => {}); await sleep(150); await page.fill('#laptop .searchbar input', q); await page.keyboard.press('Enter'); await sleep(200); } } await page.keyboard.press('Escape'); await sleep(200);
  for (const id of ['diary', 'trophy']) await look(id); await goTo(page, 'npc:boss', { tries: 12 }); await page.keyboard.press('Space'); await sleep(200); await lines(); await ask(0); await ask(1); await page.click('#dialog .bye'); await sleep(500);
}
if (what === 'all' || what === 'mid') { const mid = what === 'mid';
  const D = '../polish_board/backend/content'; const read = (f) => JSON.parse(readFileSync(`${D}/${f}.json`)); const ch = read('characters'); const said = Object.entries(ch).flatMap(([npc, c]) => [...c.lies.map((l) => ({ id: l.id, npc, text: l.statement, lie_id: l.id })), ...c.facts.filter((f) => f.testimony).map((f) => ({ id: f.id, npc, text: f.text, lie_id: null }))]); const objs = read('objects');
  await page.evaluate(async ([clues, said, spots]) => { const { store, setState } = await import('/js/api.js'); const { notebook } = await import('/js/ui/notebook.js'); for (const [c, o] of spots) notebook.snap(c, o); const s = structuredClone(store.state); s.clues = clues; s.testimonies = said; s.npc.boss.contradicted = said.filter((t) => t.npc === 'boss' && t.lie_id).map((t) => t.lie_id); setState(s); }, [Object.entries(read('clues')).map(([id, c]) => ({ id, name: c.name, text: c.text })).slice(0, mid ? 9 : 99), mid ? said.filter((_, i) => i % 5 === 0) : said, Object.entries(objs).filter(([, o]) => o.clue).map(([id, o]) => [o.clue, id])]);
}
console.log(what, JSON.stringify(await state(page))); await page.keyboard.press('KeyN'); await sleep(what === 'old' ? 400 : 500); await shot('a'); await sleep(1700); await shot('b');
if (what !== 'old') {
  await page.keyboard.press('KeyZ'); await sleep(300); await shot('far'); await page.keyboard.press('KeyZ'); await sleep(200); await page.keyboard.press('Space'); await sleep(350); await shot('read'); await page.keyboard.press('Escape'); await sleep(200);
  for (const k of ['ArrowLeft', 'ArrowUp']) { await page.keyboard.press(k); await sleep(300); } await shot('sel'); console.log(await page.evaluate(() => [...document.querySelectorAll('#notebook .card')].map((c) => `${c.className.replace('card ', '')}:${c.querySelector('b').textContent}`).join(' | ')));
}
console.log('에러', JSON.stringify(errors.slice(0, 4)), '경고', JSON.stringify(warns.slice(0, 3))); await browser.close();
