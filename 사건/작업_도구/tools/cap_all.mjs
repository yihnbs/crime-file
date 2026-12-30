// 두 사건의 장소를 전부 찍는다: node cap_all.mjs <저장폴더> [hud]
import { launch, toOffice } from './drive.mjs';
const [out, hud] = process.argv.slice(2); const U = process.env.GAME || 'http://127.0.0.1:8742/';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const hide = (page) => (hud ? null : page.addStyleTag({ content: '#hud,#whud,#prompt,#keys,#toast,#dialog,#hand,#panel{visibility:hidden!important}' }));
const go = (page, to) => page.evaluate(async (to) => { const s = await import('/js/stage.js'); await s.view().travel(to); }, to);
const ipo = async () => { const { browser, page, errors } = await launch(); try {
  await toOffice(page, U); await hide(page); await sleep(1200); await page.screenshot({ path: `${out}/office.png` });
  await go(page, 'lobby'); await sleep(1200); await page.screenshot({ path: `${out}/lobby.png` });
  await go(page, 'gukbap'); await sleep(1200); await page.screenshot({ path: `${out}/gukbap.png` });
  await page.evaluate(async () => { const s = await import('/js/stage.js'); await s.enterInterro('sua'); }); await sleep(1800); await page.screenshot({ path: `${out}/interro.png` });
} catch (e) { console.log('실패 ipo', e.message.split('\n')[0]); } console.log('ipo 에러', JSON.stringify(errors.slice(0, 5))); await browser.close(); };
const wit = async () => { const { browser, page, errors } = await launch(); try {
  await page.goto(U); await page.evaluate(async () => { const p = async (u, b) => (await fetch('/api/w/' + u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) })).json(); const { sid } = await p('new', {}); for (const [u, b] of [['look', { spot: 'w_hand' }], ['recall', { text: '비' }]]) await p(u, { sid, ...b }); addEventListener('pagehide', () => localStorage.setItem('whiteout.save', JSON.stringify({ sid, case: 'witness', spot: null, seen: [], time: Date.now() }))); });
  await page.reload(); await page.waitForFunction(() => document.querySelector('#home').classList.contains('on')); await sleep(400); await page.keyboard.press('Space'); await page.waitForFunction(() => !document.querySelector('#whud').classList.contains('hidden') && !document.querySelector('#lids').className, null, { timeout: 20000 }); await hide(page); await sleep(900);
  await page.screenshot({ path: `${out}/ward.png` }); await go(page, 'hall'); await sleep(1200); await page.screenshot({ path: `${out}/hall.png` });
} catch (e) { console.log('실패 wit', e.message.split('\n')[0]); } console.log('wit 에러', JSON.stringify(errors.slice(0, 5))); await browser.close(); };
await Promise.all([ipo(), wit()]);
