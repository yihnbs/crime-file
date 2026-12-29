// 진짜 화면으로 대결을 끝까지. node duel_play.mjs <port> <ko|en> <폭>
import { chromium } from 'playwright';
const [port, lang, w] = [process.argv[2], process.argv[3] ?? 'ko', +(process.argv[4] ?? 1280)]; const S = '/private/tmp/claude-501/s/604077061137/scratchpad/shots_duel/';
const b = await chromium.launch({ channel: 'chrome' }); const p = await b.newPage({ viewport: { width: w, height: Math.round(w * 9 / 16) } });
p.setDefaultTimeout(6000); const bad = []; p.on('pageerror', (e) => bad.push('ERR ' + e.message)); p.on('response', (r) => { if (r.status() >= 400) bad.push(r.status() + ' ' + r.url()); }); p.on('console', (m) => { if (m.type() === 'error') bad.push('CON ' + m.text()); });
await p.addInitScript((l) => localStorage.setItem('whiteout.settings', JSON.stringify({ lang: l, textSpeed: 99, volume: 0 })), lang);
const shot = (n) => p.screenshot({ path: `${S}${lang}_${w}_${n}.png` });
const ready = () => p.waitForFunction(() => { const d = document.querySelector('#duel'); const v = (s) => { const e = d.querySelector(s); return e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden'; }; return (document.querySelector('#dialog').classList.contains('hidden') && (v('.say') || v('.why')) && !d.classList.contains('busy') && !document.querySelector('#lids').className) || document.querySelector('.end'); }, null, { timeout: 1500 });
/** 대사를 넘겨 다음에 고를 수 있을 때까지 */
async function run(name) { let n = 0; for (let i = 0; i < 90; i++) { if (await p.locator('#dialog:not(.hidden) .next:not(.hidden)').count()) { if (name && n++ === 0) await shot(name); await p.keyboard.press('Enter'); await p.waitForTimeout(40); } else { try { await ready(); await p.waitForTimeout(120); if (!(await p.locator('#dialog:not(.hidden)').count())) return; } catch { /* 연출 중 */ } } } throw new Error('stuck'); }
const words = () => p.locator('#duel .words').innerText(); const pips = () => p.locator('#duel .pips .on').count();
async function to(i) { for (let k = 0; k < 9; k++) { const c = await p.locator('#duel .count').innerText(); if (c.startsWith(`${i + 1} /`)) return; await p.keyboard.press('ArrowRight'); await p.waitForTimeout(60); } throw new Error('no line ' + i); }
async function show(i, id, said, name) { await to(i); await p.keyboard.press('KeyE'); await p.waitForSelector('#wbook:not(.hidden)'); await p.click(`#wbook [data-tab=${said ? 'said' : 'clue'}]`); await p.click(`#wbook [data-id=${id}]`); await p.waitForTimeout(150); if (name) await shot(name); await p.click('#wbook .use'); await run(); }
const log = (...a) => console.log(...a);
try {
await p.goto(`http://127.0.0.1:${port}/?duel=mansu`); await p.waitForSelector('.duel-start .btn'); await p.waitForTimeout(400); await shot('0start'); await p.click('.duel-start .btn');
await run('1intro'); await shot('2say'); log(await words());
await to(1); await p.keyboard.press('KeyQ'); await run('3press'); log('goto', await words()); await shot('4new');
await show(0, 'GATE', false); log('wrong pips', await pips()); await show(0, 'GATE', false); log('same pips', await pips()); await shot('5wrong');
await p.keyboard.press('KeyH'); await p.waitForSelector('#duel .paper:not(.hidden)'); await p.waitForTimeout(250); await shot('6hint'); await p.keyboard.press('Enter'); await run();
const four = ['SCREW', 'CLOTHES', 'KEY', 'MSG', 'FOUND', 'SLEEVE', 'BUTTON']; 
for (const l of [0, 1, 2, 3, 4]) { if ((await pips()) === 0) break; if (await p.locator('.end').count()) break; await show(l, 'GATE', false); log('pips', await pips(), await p.locator('#duel .round').innerText()); }
log('after full pips', await pips()); await shot('7again');
await show(0, 'T_ROOM', true, '8pick'); log(await p.locator('#duel .round').innerText()); await shot('9round2');
await show(2, 'RESTORE', false); log(await p.locator('#duel .round').innerText());
await to(1); await p.keyboard.press('KeyQ'); await run(); await show(3, 'T_NWA', true); log('turn', await words());
await show(2, 'BRUISE', false, '10bruise'); await shot('11why');
if (await p.locator('#duel .why form.hidden').count() === 0) { await p.keyboard.type('hello'); log('typed', await p.inputValue('#duel .why .field')); await p.keyboard.press('Enter'); await run(); await shot('12cards'); }
await p.click('#duel [data-card=food]'); await run(); log('card wrong', await pips()); await p.keyboard.press('Escape'); await ready(); await p.waitForTimeout(200); log('back', await words()); await show(2, 'FOOT', false);
await p.click('#duel [data-card=sole]'); await p.waitForTimeout(100); await run('13last'); await p.waitForSelector('.end'); await p.waitForTimeout(900); await shot('14end'); log(await p.locator('.end').innerText());
} catch (e) { log('FAIL', e.message); await shot('fail'); } log('bad', bad); await b.close();
