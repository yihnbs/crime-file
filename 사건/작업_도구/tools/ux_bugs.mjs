// 보고서가 말한 문제가 진짜 나는지. node ux_bugs.mjs <url>
import { boot, goTo, put, sleep } from './ux_lib.mjs';
const b = await boot(process.argv[2]); const { page, ev } = b; const K = (k) => page.keyboard.press(k); const say = (...a) => console.log(...a);
const sent = []; page.on('request', (r) => { if (r.url().endsWith('/api/w/talk') || r.url().endsWith('/api/talk')) sent.push(r.postDataJSON()); });
await b.wit({ place: 'ward', x: 101, y: 80, row: 'up', flip: false });
const tgt = () => ev(async () => (await import('/js/stage.js')).view().target && (await import('/js/stage.js')).view().target.id); const pr = () => ev(() => document.getElementById('prompt').textContent);
let n = 0; let det = 0; for (let x = 92; x <= 112; x += 4) for (let y = 66; y <= 90; y += 4) { const id = await ev(async ([x, y]) => { const w = (await import('/js/stage.js')).view().world; if (w.hit(x, y)) return null; Object.assign(w.me, { x, y, row: 'up' }); w.pick(); return w.target?.id ?? '-'; }, [x, y]); if (id) { n++; if (id === 'det') det++; } }
say(`1. 거울 앞에서 거울(위)을 보고 선 ${n}자리 가운데 형사가 잡히는 자리 ${det}`); say('2. 안내 글', await pr());
await goTo(page, 'npc:det'); await K('Space'); await b.menuUp(); await page.locator('#dialog .free input').click(); await page.keyboard.type('그날 밤 무슨 소리를 들으셨어요?'); const c = await page.locator('#dialog .choices button').first().boundingBox(); await page.mouse.move(c.x + 20, c.y + 5); await page.mouse.move(c.x + 30, c.y + 8); await sleep(120); sent.length = 0; await K('Enter'); await sleep(500); say('3. 글을 치고 마우스가 선택지에 스친 뒤 Enter →', JSON.stringify(sent.map((s) => s.text ?? `선택지(${s.topic})`)));
await b.mash(); await page.locator('#dialog .free input').fill(''); await page.keyboard.type('다인이는 어땠어요'); await K('ArrowUp'); sent.length = 0; await K('Enter'); await sleep(500); say('4. 글을 치고 ↑ 를 누른 뒤 Enter →', JSON.stringify(sent.map((s) => s.text ?? `선택지(${s.topic})`)));
await b.mash();
// 한글 조립 중 Enter: 크롬은 keydown(229, isComposing) → compositionend → keydown(13)? 자판에 따라 다르다. CDP 로 조립 흉내
const cdp = await page.context().newCDPSession(page); await page.locator('#dialog .free input').fill(''); await page.locator('#dialog .free input').click(); sent.length = 0;
await cdp.send('Input.imeSetComposition', { text: '누구세요', selectionStart: 4, selectionEnd: 4 }); await cdp.send('Input.dispatchKeyEvent', { type: 'rawKeyDown', windowsVirtualKeyCode: 229, code: 'Enter', key: 'Enter' }); await cdp.send('Input.insertText', { text: '누구세요' }); await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', windowsVirtualKeyCode: 13, code: 'Enter', key: 'Enter' }); await sleep(600);
say('5. 조립 중 Enter 한 번 →', JSON.stringify(sent.map((s) => s.text ?? s.topic)), '칸에 남은 글:', JSON.stringify(await page.locator('#dialog .free input').inputValue()));
await b.browser.close();
