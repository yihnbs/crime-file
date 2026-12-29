// 1번과 같이 고친 작은 것들: 한글 상태의 N·L·P, 도착 대사의 초상화, 부검 뒤 증거 알림, 파비콘, 설정 음량
import { launch, toOffice } from './drive.mjs';
import { boot, goTo, sleep, until, state, flush, NEW, SHOTS } from './polish_lib.mjs';
let bad = 0; const check = (ok, what) => { if (!ok) bad++; console.log(ok ? '통과' : '*** 실패', what); };
{ // 도착 대사에 portrait 가 적혀 있으면 그 얼굴
  const { browser, page, errors } = await launch(); const asked = []; page.on('request', (r) => { if (/favicon|icon\.png/.test(r.url())) asked.push(r.url()); });
  await page.route('**/api/scene/opening', (r) => r.fulfill({ json: { lines: [{ who: '나', text: '…' }, { who: '나', text: '…' }] } }));
  await page.route('**/api/scene/arrival', (r) => r.fulfill({ json: { lines: [{ who: '오순자', text: '시험 하나', portrait: 'sunja_worried' }, { who: '나', text: '시험 둘' }, { who: '나', text: '시험 셋', portrait: 'det_sharp' }, { who: '???', text: '시험 넷' }] } }));
  await page.goto(NEW); const seen = {}; const t0 = Date.now();
  while (Date.now() - t0 < 25000 && !seen['시험 넷']) { const s = await page.evaluate(() => { const p = document.querySelector('#dialog .portrait'); return { t: document.querySelector('#dialog .text').textContent, who: p.classList.contains('hidden') ? null : p.dataset.who, x: p.style.backgroundPositionX }; }); if (/^시험 (하나|둘|셋|넷)$/.test(s.t) && !seen[s.t]) seen[s.t] = s; if (!/^시험/.test(s.t) || seen[s.t]) await page.keyboard.press('Space'); await sleep(40); }
  console.log(JSON.stringify(seen)); check(seen['시험 하나']?.who === 'sunja' && seen['시험 둘']?.who === 'det' && seen['시험 셋']?.x === '100%' && seen['시험 넷']?.who === null, '도착 대사의 초상화');
  check(!errors.length, `켜는 동안 에러 ${JSON.stringify(errors)}`); console.log('아이콘 요청', asked); await browser.close();
}
const { browser, page, errors } = await boot({ map: '2d' }); await sleep(900); const cdp = await page.context().newCDPSession(page);
const hangul = async (code, ch, vk) => { await cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', code, key: ch, text: ch, windowsVirtualKeyCode: vk }); await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', code, key: ch, windowsVirtualKeyCode: vk }); await sleep(120); };
const open = (id) => page.evaluate((id) => !document.getElementById(id).classList.contains('hidden'), id);
await hangul('KeyN', 'ㅜ', 78); check(await open('notebook'), "한글 상태에서 N(ㅜ) → 수첩"); await hangul('KeyN', 'ㅜ', 78); check(!(await open('notebook')), '다시 누르면 닫힘');
await hangul('KeyP', 'ㅔ', 80); check(await open('panel'), '한글 상태에서 P(ㅔ) → AI 패널'); await hangul('KeyP', 'ㅔ', 80);
await hangul('KeyL', 'ㅣ', 76); check(await open('laptop'), '한글 상태에서 L(ㅣ) → 노트북'); console.log('  검색창에 묻은 글자:', JSON.stringify(await page.inputValue('#laptop .searchbar input'))); await page.keyboard.press('Escape'); await sleep(150);
await page.keyboard.press('l'); await sleep(120); check(await open('laptop'), '영어 상태에서 L → 노트북'); console.log('  검색창에 묻은 글자:', JSON.stringify(await page.inputValue('#laptop .searchbar input'))); await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
// 설정 음량
console.log('소리 상태', await page.evaluate(async () => { const a = [__ctx.state, __ctx.currentTime, __ear.context === __ctx]; await new Promise((r) => setTimeout(r, 300)); return [...a, __ctx.currentTime]; }));
const vol = await page.evaluate(async () => { const { settings } = await import('/js/settings.js'); const { sfx } = await import('/js/audio.js'); const a = window.__ear; const buf = new Float32Array(a.fftSize); const peak = async (ms) => { let m = 0; const t = performance.now(); while (performance.now() - t < ms) { a.getFloatTimeDomainData(buf); for (const v of buf) m = Math.max(m, Math.abs(v)); await new Promise((r) => setTimeout(r, 15)); } return +m.toFixed(4); }; const wait = (ms) => new Promise((r) => setTimeout(r, ms)); const o = {};
  o.둘다 = await peak(900); settings.set('sfx', 0); settings.set('bgm', 0); await wait(200); const p = peak(500); sfx.bang(); o.둘다0인데쾅 = await p; await wait(700); settings.set('sfx', 1); await wait(150); const q = peak(400); sfx.bang(); o.효과음만1 = await q; settings.set('bgm', 1); return o; });
check(vol.둘다 > 0.005 && vol.둘다0인데쾅 < 0.0005 && vol.효과음만1 > 0.05, `설정 음량 ${JSON.stringify(vol)}`);
// 부검에서 증거가 둘 들어오는 경우 (응답을 고쳐서 흉내 낸다)
await goTo(page, 'spot:trophy'); await page.evaluate(() => { window.TT = []; new MutationObserver((l) => l.forEach((m) => m.addedNodes.forEach((n) => TT.push(n.textContent)))).observe(document.getElementById('toast'), { childList: true }); });
await page.route('**/api/investigate', async (route) => { const r = await route.fetch(); const j = await r.json(); j.event = { type: 'autopsy' }; j.state.clues.push({ id: 'K2', name: '부검 소견', text: '' }, { id: 'K9', name: '둘째 증거', text: '' }); j.state.can_interrogate = false; await route.fulfill({ json: j }); });
await page.route('**/api/scene/autopsy', (r) => r.fulfill({ json: { lines: [{ who: '', text: '…' }, { who: '나', text: '…' }] } }));
await page.keyboard.press('Space'); await sleep(200); for (let i = 0; i < 90 && !(await page.locator('.end').count()); i++) { await page.keyboard.press('Space'); await sleep(110); }
const tt = await page.evaluate(() => TT); console.log('알림:', JSON.stringify(tt)); check(tt.filter((t) => /증거 획득/.test(t)).length === 3 && tt.some((t) => /부검 소견/.test(t)) && tt.some((t) => /둘째 증거/.test(t)), '트로피 하나 + 부검에서 둘, 겹침 없음');
check(!errors.length, `에러 ${JSON.stringify(errors)}`); console.log('실패', bad); await browser.close();
