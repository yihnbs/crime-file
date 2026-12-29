// AI 켜짐 · 끊김 · 되살아남: node ux_ai.mjs <url> <out> <ipo|wit>
import { boot, goTo, sleep } from './ux_lib.mjs';
const [U, out, part] = process.argv.slice(2); const b = await boot(U); const { page, ev, post } = b; const K = (k) => page.keyboard.press(k); const shot = (n) => page.screenshot({ path: `${out}/${part}_${n}.png` }); const say = (...a) => console.log(part, ...a);
const mode = (m) => post('/test/ai?mode=' + m); const ai = () => ev(() => { const a = document.querySelector('#dialog .ai'); return [a?.className, a?.textContent]; }); const box = () => ev(() => document.querySelector('#dialog .free input').value); const toast = () => ev(() => document.getElementById('toast')?.textContent);
const line = () => ev(() => document.querySelector('#dialog .text')?.textContent);
try {
  await mode('on'); await b.home(); await sleep(600); await shot('home');
  if (part === 'ipo') { await b.ipo(); await goTo(page, 'npc:sua'); } else { await b.wit({ place: 'ward', x: 101, y: 80, row: 'up', flip: false }, 1); await goTo(page, 'npc:sunja'); }
  await K('Space'); await b.menuUp(); say('시작', await ai());
  const ask = async (t) => { await page.locator('#dialog .free input').click(); await page.keyboard.type(t); await K('Enter'); };
  await ask('어젯밤에 비가 왔나요?'); await sleep(700); await shot('think'); say('생각 중 클래스', await ev(() => document.getElementById('dialog').className), await line()); await b.mash(); await sleep(300); say('on', await ai(), await line()); await shot('on');
  await mode('down'); await ask('그때 누구랑 있었어요?'); await sleep(3500); await b.mash(); await sleep(300); say('down', await ai(), '칸:', await box(), '| 알림:', await toast()); await shot('down');
  await mode('on'); await page.locator('#dialog .free input').click(); await K('Enter'); await sleep(1500); await b.mash(); await sleep(300); say('다시', await ai(), await line(), '칸:', JSON.stringify(await box())); await shot('back');
  await mode('down'); await ask('정말이에요?'); await sleep(3500); await b.mash(); await page.locator('#dialog .free input').fill(''); await page.click('#dialog .bye'); await sleep(700); await K('p'); await sleep(500); await shot('panel'); say('모니터', await ev(() => document.getElementById('panel').innerText.slice(0, 160).replace(/\n+/g, ' / '))); await K('p'); await sleep(200); await K('Escape'); await sleep(500); await shot('pause');
} catch (e) { say('***', e.message.split('\n')[0]); await shot('x'); }
await mode('off'); say('오류', b.errors.slice(0, 4)); await b.browser.close();
