// 사건 고르기: 두 층 화살표, 글자 겹침. node case_rows.mjs <저장폴더>
import { launch } from './drive.mjs';
const out = process.argv[2]; const U = process.env.GAME; let bad = 0;
async function run(tag, w, h, size, flow) {
  const { browser, page, errors } = await launch({ width: w, height: h });
  const ck = (ok, m) => { if (!ok) bad++; console.log(`[${tag}]`, ok ? '통과' : '*** 실패', m); };
  const K = async (k) => { await page.keyboard.press(k); await page.waitForTimeout(120); };
  const st = () => page.evaluate(() => { const q = (s) => document.querySelector('#cases ' + s); return { name: q('.case.on b').textContent, up: document.querySelector('#cases').classList.contains('up'), on: q('.acts .on')?.textContent ?? '', keys: q('.keys').textContent, again: q('.again').textContent }; });
  const over = () => page.evaluate(() => {      // 보이는 글끼리, 화면 밖
    const box = [...document.querySelectorAll('#cases h2, #cases .back, #cases .keys, #cases .plot, #cases dd, #cases dt, #cases .acts button:not(.hidden), #cases .case.on b, #cases .case.on small')].map((e) => { const r = document.createRange(); r.selectNodeContents(e); const b = r.getBoundingClientRect(); return { n: e.className || e.tagName + e.textContent.slice(0, 5), l: b.left, r: b.right, t: b.top, b: b.bottom }; });
    const s = document.getElementById('cases').getBoundingClientRect(); const hit = [];
    box.forEach((a, i) => { if (a.r > s.right + 1 || a.b > s.bottom + 1 || a.l < s.left - 1) hit.push(a.n + ' 화면 밖'); box.slice(i + 1).forEach((c) => { if (Math.min(a.r, c.r) - Math.max(a.l, c.l) > 1 && Math.min(a.b, c.b) - Math.max(a.t, c.t) > 3) hit.push(`${a.n} × ${c.n}`); }); }); return hit; });
  try {
    await page.addInitScript((v) => { if (v) window.__size = v; }, size);
    await page.goto(U); await page.waitForFunction(() => document.getElementById('home').classList.contains('on') && document.querySelectorAll('#home .start').length === 4); await page.waitForTimeout(900);
    if (size) await page.evaluate((v) => document.getElementById('stage').classList.toggle('big', v === 'big'), size);
    await page.locator('#home .start', { hasText: '새로 시작' }).click(); await page.waitForFunction(() => document.getElementById('cases').classList.contains('on')); await page.waitForTimeout(700);
    let s = await st(); ck(s.name.includes('목격자') && s.up && !s.on, `하던 사건이 골라진 채 위층 · ${s.keys}`); await page.screenshot({ path: `${out}/${tag}_1위층.png` });
    for (let i = 0; i < 3; i++) { const o = await over(); ck(!o.length, `${(await st()).name} 겹침 없음 ${o.join(', ')}`); await K('ArrowRight'); await page.waitForTimeout(400); }
    if (!flow) { await K('ArrowDown'); await K('ArrowRight'); await K('Space'); const o = await over(); ck((await st()).on.includes('한 번 더') && !o.length, `묻는 글 겹침 없음 ${o.join(', ')}`); await page.screenshot({ path: `${out}/${tag}_5묻기.png` }); }
    if (flow) {
      await K('ArrowDown'); s = await st(); ck(!s.up && s.on === '이어서 하기', `↓ 이어서 하기 · ${s.keys}`); await page.screenshot({ path: `${out}/${tag}_2아래층.png` });
      await K('ArrowRight'); s = await st(); ck(s.on === '처음부터 다시' && s.name.includes('목격자'), '→ 처음부터 다시, 사건은 그대로');
      await K('Space'); s = await st(); ck(s.on.includes('한 번 더'), '처음부터는 한 번 더 묻는다'); const o = await over(); ck(!o.length, `묻는 글 겹침 없음 ${o.join(', ')}`); await page.screenshot({ path: `${out}/${tag}_5묻기.png` });
      await K('ArrowLeft'); s = await st(); ck(s.on === '이어서 하기' && s.again === '처음부터 다시', '← 이어서 하기, 물음 취소');
      await K('ArrowUp'); s = await st(); ck(s.up && !s.on, '↑ 위층'); await K('ArrowLeft'); s = await st(); ck(s.name === '상장 전야' && s.up, `← 다른 사건 · ${s.keys}`); await page.screenshot({ path: `${out}/${tag}_3새사건.png` });
      await K('ArrowDown'); s = await st(); ck(s.on === '이 사건 맡기', '하던 판이 없으면 ↓ 이 사건 맡기'); await K('ArrowRight'); s = await st(); ck(s.name.includes('목격자') && s.up, '단추가 하나면 ← → 로 바로 다른 사건');
      await K('ArrowRight'); await K('ArrowDown'); await K('Space'); s = await st(); ck(s.name === '수상한 마을' && s.up, `만드는 중은 안 내려가고 안 시작된다 · ${s.keys}`);
      await K('ArrowLeft'); await K('Space'); s = await st(); ck(!s.up && s.on === '이어서 하기', 'Space 로도 내려간다'); await K('Escape'); s = await st(); ck(s.up, 'Esc 는 위층으로');
      await K('Tab'); await K('Tab'); s = await st(); ck(s.on === '처음부터 다시', 'Tab 으로 차례대로');
      await K('ArrowUp'); await K('Escape'); await page.waitForTimeout(500); ck(await page.evaluate(() => document.getElementById('home').classList.contains('on')), '위층 Esc 는 메인 화면');
      await page.waitForTimeout(700); await page.locator('#home .start', { hasText: '새로 시작' }).click(); await page.waitForFunction(() => document.getElementById('cases').classList.contains('on')); await page.waitForTimeout(500);
      await page.locator('#cases .go').hover(); await K('Space'); await page.waitForFunction(() => document.getElementById('cases').classList.contains('hidden'), null, { timeout: 15000 }); await page.waitForTimeout(3000); ck(true, '이어서 하기로 게임이 열린다'); await page.screenshot({ path: `${out}/${tag}_4이어하기.png` });
    }
  } catch (e) { bad++; console.log(`[${tag}] *** 멈춤`, e.message.split('\n')[0]); await page.screenshot({ path: `${out}/${tag}_멈춤.png` }); }
  if (errors.length) { bad++; console.log(`[${tag}] 에러`, errors.slice(0, 3)); } await browser.close();
}
await Promise.all([run('1280', 1280, 720, '', true), run('넓은창', 1584, 900, 'mid', false), run('작은창', 960, 540, 'big', false)]);
console.log('끝 · 실패', bad);
