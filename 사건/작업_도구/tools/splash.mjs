import { launch } from './drive.mjs'; import { chromium } from 'playwright'; import fs from 'node:fs';
const out = process.argv[2]; const U = process.env.GAME; let bad = 0; const ck = (ok, m) => { if (!ok) bad++; console.log(ok ? '통과' : '*** 실패', m); };
const ready = (page) => page.waitForFunction(() => document.getElementById('home').classList.contains('on') && document.querySelectorAll('#home .start').length === 4);
const spy = () => { window.__n = 0; const N = window.AudioBufferSourceNode; window.AudioBufferSourceNode = class extends N { constructor(...a) { super(...a); window.__n++; } }; window.__f = []; let l = 0; const f = (n) => { if (l && document.getElementById('home')?.classList.contains('intro')) window.__f.push(n - l); l = n; requestAnimationFrame(f); }; requestAnimationFrame(f); };
async function film() {
  const { browser, page, errors } = await launch(); const ev = (f, a) => page.evaluate(f, a); const z = (n) => page.waitForTimeout(n); await page.addInitScript(spy);
  const intro = () => page.waitForFunction(() => document.getElementById('home').classList.contains('intro'));
  const go = async () => { await page.waitForSelector('#home .gate'); await z(300); await page.keyboard.press('Enter'); }; await page.goto(U); await go(); const t0 = Date.now(); const grab = []; while (Date.now() - t0 < 1000) { const t = Date.now() - t0; grab.push([t, await ev(() => document.querySelector('#home canvas').toDataURL())]); await z(45); }
  grab.forEach(([t, u], i) => fs.writeFileSync(`${out}/f${String(i).padStart(2, '0')}_${t}.png`, Buffer.from(u.split(',')[1], 'base64')));
  await ready(page); await z(700); await page.screenshot({ path: `${out}/끝.png` }); const f = await ev(() => window.__f); console.log('프레임', f.length, '가장 긴 멈춤', Math.round(Math.max(...f)), 'ms · 길이', Math.round(f.reduce((a, b) => a + b, 0)), 'ms');
  await page.locator('#home .start', { hasText: '새로 시작' }).click(); await page.waitForFunction(() => document.getElementById('cases').classList.contains('on')); await z(400); await page.keyboard.press('Escape'); const t1 = Date.now(); await ready(page); ck(Date.now() - t1 < 1200, `돌아올 때는 안 나온다 (${Date.now() - t1}ms)`);
  for (const how of ['Space', '클릭']) { await page.reload(); await go(); await z(600); const t = Date.now(); how === 'Space' ? await page.keyboard.press('Space') : await page.mouse.click(300, 480); await ready(page); await z(300); ck(Date.now() - t < 1000 && await ev(() => document.getElementById('cases').classList.contains('hidden') && document.getElementById('home').classList.contains('on')), `${how} 로 건너뛰고 메뉴는 안 눌린다`); }
  await page.emulateMedia({ reducedMotion: 'reduce' }); await page.reload(); await go(); await z(1300); await page.screenshot({ path: `${out}/줄이기.png` }); await ready(page); ck(true, '움직임 줄이기');
  await page.route('**/assets/home/**', (r) => r.abort()); await page.reload(); await ready(page); ck(true, '그림이 없어도 메뉴는 뜬다'); const e = errors.filter((x) => !/ERR_FAILED/.test(x)); ck(!e.length, '에러 없음 ' + e.slice(0, 2)); await browser.close();
}
async function gate() {      // 소리를 막는 보통 브라우저
  const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--mute-audio', '--autoplay-policy=document-user-activation-required'], ignoreDefaultArgs: ['--autoplay-policy=no-user-gesture-required'] }); const page = await b.newPage({ viewport: { width: 1280, height: 720 } }); await page.addInitScript(spy); await page.goto(U);
  const seen = await page.waitForSelector('#home .gate', { timeout: 8000 }).then(() => true, () => false); ck(seen, '시작하려면 엔터를 누르세요'); if (seen) { await page.waitForTimeout(500); await page.screenshot({ path: `${out}/문.png` }); await page.keyboard.press('Enter'); await page.waitForTimeout(1000); const n1 = await page.evaluate(() => window.__n); await page.waitForTimeout(900); const n2 = await page.evaluate(() => window.__n); ck(n1 > 0, `누른 뒤 소리가 난다 (${n1}, ${n2})`); await ready(page); ck(true, '메뉴까지'); }
  await b.close();
}
await Promise.all([film(), gate()]); console.log('끝 · 실패', bad);
