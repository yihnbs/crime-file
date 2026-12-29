// 헤드리스 크롬으로 게임을 켜서 사무실까지 빠르게 넘어가는 도우미.
// import { launch, toOffice, fps } from '<tools>/drive.mjs'
import { chromium } from 'playwright';

export async function launch({ width = 1280, height = 720 } = {}) {
  const browser = await chromium.launch({
    channel: 'chrome', headless: true,
    args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--mute-audio'],
  });
  const page = await browser.newPage({ viewport: { width, height } });
  if (!process.env.GATE) await page.addInitScript(() => { const id = setInterval(() => { if (document.querySelector('#home .gate')) { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', bubbles: true })); } else if (document.getElementById('home')?.classList.contains('on')) clearInterval(id); }, 100); });
  if (process.env.LANG_ID) await page.addInitScript((l) => { const k = 'whiteout.settings'; const s = JSON.parse(localStorage.getItem(k) ?? '{}'); if (!s.lang) localStorage.setItem(k, JSON.stringify({ ...s, lang: l })); }, process.env.LANG_ID);
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('response', (r) => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  return { browser, page, errors };
}

/** 조작 가능한 사무실까지. 기본은 오프닝·도착 대사를 한 줄로 줄여서 빨리 간다 (full: true 면 원래 대본 그대로) */
export async function toOffice(page, url, { full = false } = {}) {
  if (!full) {
    for (const n of ['opening', 'arrival']) {
      await page.route(`**/api/scene/${n}`, (r) => r.fulfill({ json: { lines: [{ who: '나', text: '…' }, { who: '나', text: '…' }] } }));
    }
  }
  await page.goto(url);
  const t0 = Date.now();
  while (Date.now() - t0 < 60000) {
    const ready = await page.evaluate(() => !!window.game && !document.getElementById('hud').classList.contains('hidden')
      && document.getElementById('dialog').classList.contains('hidden') && document.getElementById('lids').className === '');
    if (ready) return;
    // 저장이 있으면 '새로 시작' → '처음부터 다시' 를 고른다
    if (await page.evaluate(() => document.getElementById('slots')?.classList.contains('hidden') === false)) { await page.keyboard.press('Escape'); await page.waitForTimeout(500); continue; }
    const at = await page.evaluate(() => { const h = document.getElementById('home').classList.contains('on'); const c = document.getElementById('cases').classList.contains('on'); if (h) { const b = [...document.querySelectorAll('#home .start')].find((x) => /새로|New game/.test(x.textContent)); if (b && !b.classList.contains('on')) { b.click(); return 'home'; } } if (c) { const f = document.querySelector('#cases .case'); if (!f.classList.contains('on')) { f.click(); return 'pick'; } const b = document.querySelector('#cases .again:not(.hidden)'); if (b && b.getClientRects().length) { b.click(); return 'cases'; } } return ''; });
    if (at) { await page.waitForTimeout(300); continue; }
    await page.keyboard.press('Space');
    await page.waitForTimeout(60);
  }
  await page.screenshot({ path: '/tmp/drive_stuck.png' });
  throw new Error('사무실까지 못 갔다');
}

/** 1초 동안의 requestAnimationFrame 횟수 */
export const fps = (page) => page.evaluate(() => new Promise((r) => {
  let n = 0; const t0 = performance.now();
  (function f() { n++; const d = performance.now() - t0; if (d > 1000) r(Math.round((n * 1000) / d)); else requestAnimationFrame(f); })();
}));
