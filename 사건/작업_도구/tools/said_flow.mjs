// 노트북에서 들은 말 찾기. node said_flow.mjs <저장폴더>
import { launch, toOffice } from './drive.mjs';
const out = process.argv[2]; const { browser, page, errors } = await launch(); let bad = 0; const ck = (ok, w) => { if (!ok) bad++; console.log('[말]', ok ? '통과' : '*** 실패', w); }; const z = (n) => page.waitForTimeout(n); const ev = (f, a) => page.evaluate(f, a);
try {
  await toOffice(page, process.env.GAME); await z(1500);
  const find = async (q, n) => { await page.click('#laptop .searchbar input'); await page.keyboard.press('Meta+a'); await page.keyboard.press('Backspace'); await page.keyboard.type(q); await page.keyboard.press('Enter'); await page.waitForFunction((q) => document.querySelector('#laptop .trail b')?.textContent === q, q); await z(400); const r = await ev(() => ({ said: [...document.querySelectorAll('#laptop .said')].map((e) => e.textContent), docs: [...document.querySelectorAll('#laptop .result .t')].map((e) => e.textContent) })); console.log(`  「${q}」`, JSON.stringify(r.said), '| 문서', r.docs.slice(0, 3).join(' / ')); await page.screenshot({ path: `${out}/said_${n}.png` }); return r; };
  await page.keyboard.press('l'); await z(700); await page.screenshot({ path: `${out}/said_0.png` }); let r = await find('싸우는 소리', 1); ck(!r.said.length && r.docs.length, '들은 게 없으면 문서만');
  await ev(async () => { const { api, store } = await import('/js/api.js'); for (const [n, c] of [['boss', 'last_night'], ['sunja', 'last_night'], ['sunja', 'victim']]) await api.talk(n, { choice: c }).catch((e) => console.log(e.message)); for (const [n, t] of [['kim', 'boss'], ['kim', 'night'], ['guard', 'night']]) await api.extra(n, { topic: t }).catch((e) => console.log(n, e.message)); });
  console.log('  들은 말', await ev(async () => (await import('/js/api.js')).store.state.testimonies.map((t) => `${t.npc}:${t.text.slice(0, 40)}`)));
  r = await find('싸우는 소리', 2); ck(r.said.length >= 1 && r.docs.length >= 1, '뜻이 가까운 말과 문서가 같이'); r = await find('강태오 퇴근', 3); ck(r.said.some((t) => t.includes('8시 반')), '퇴근'); r = await find('강아지', 4); ck(!r.said.length, '상관없는 말은 안 나온다');
  await find('싸우는 소리', 5); const first = await ev(() => document.querySelector('#laptop .result.cur .t')?.textContent); ck(!!first, 'Enter 로 첫 문서를 열 수 있다'); await page.keyboard.press('Escape'); await z(300);
} catch (e) { bad++; console.log('*** 멈춤', e.message.split('\n')[0]); await page.screenshot({ path: `${out}/said_x.png` }); }
console.log(`[말] 끝 · 실패 ${bad} · 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 3))}`); await browser.close();
