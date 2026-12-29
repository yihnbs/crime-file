// 지난 대화, 서버가 끊겼을 때. node extras_flow.mjs <ipo|wit> <저장폴더>
import { launch, toOffice } from './drive.mjs';
const [part, out] = process.argv.slice(2); const U = process.env.GAME; const { browser, page, errors } = await launch(); let bad = 0;
const ck = (ok, w) => { if (!ok) bad++; console.log(`[${part}]`, ok ? '통과' : '*** 실패', w); };
const ev = (f, a) => page.evaluate(f, a); const z = (n) => page.waitForTimeout(n); const K = (k) => page.keyboard.press(k); const shot = (n) => page.screenshot({ path: `${out}/${n}.png` });
const vis = (s) => ev((s) => { const e = document.querySelector(s); return !!e && !e.classList.contains('hidden'); }, s);
const toast = () => page.locator('#toast').textContent(); const busy = () => ev(async () => (await import('/js/api.js')).store.busy);
const me = () => ev(async () => { const w = (await import('/js/stage.js')).view().world; return `${Math.round(w.me.x)},${Math.round(w.me.y)}`; });
const walks = async () => { const a = await me(); for (const k of ['ArrowLeft', 'ArrowRight', 'ArrowDown']) { await page.keyboard.down(k); await z(350); await page.keyboard.up(k); if (a !== await me()) return true; } return false; };
const cut = () => page.route('**/api/**', (r) => r.abort()); const mend = () => page.unroute('**/api/**');
const openLog = async () => { await K('Escape'); await z(400); await page.click('#pause [data-do=log]'); await z(300); };
try {
  if (part === 'ipo') {
    await toOffice(page, U); await z(1200);
    await openLog(); ck(await vis('#log'), '지난 대화가 열린다'); const n0 = await page.locator('#log .line').count(); ck(n0 >= 2, `오프닝 대사가 남아 있다 (${n0}줄)`); await K('Escape'); await z(200); ck(!(await vis('#log')) && await vis('#pause'), 'Esc 로 메뉴로'); await K('Escape'); await z(300);
    await ev(async () => { (await import('/js/ui/dialog.js')).say(Array.from({ length: 30 }, (_, i) => ({ who: i % 2 ? '윤수아' : '나', text: `${i + 1}번째 줄. 실수로 넘긴 대사를 다시 볼 수 있어야 한다. 길면 다음 줄로 넘어가서 이름 옆에 가지런히 놓인다.` }))); });
    for (let i = 0; i < 80; i++) { await K('Space'); await z(370); if (!(await vis('#dialog'))) break; } ck(!(await vis('#dialog')), '대사 30줄을 넘김');
    await openLog(); const rows = await page.locator('#log .line').allTextContents(); ck(rows.length === n0 + 30 && rows.at(-1).includes('30번째'), `30줄이 더 남았다 (${rows.length})`);
    ck((await page.locator('#log .cur').textContent()).includes('30번째') && await ev(() => { const v = document.querySelector('#log .rows'); return v.scrollTop + v.clientHeight >= v.scrollHeight - 2; }), '가장 최근 줄이 골라져 있고 맨 아래다'); await shot('1_지난대화');
    const a = await me(); for (let i = 0; i < 12; i++) { await K('ArrowUp'); await z(40); } await z(200); const seen = await ev(() => { const v = document.querySelector('#log .rows').getBoundingClientRect(); const c = document.querySelector('#log .cur').getBoundingClientRect(); return c.top >= v.top - 1 && c.bottom <= v.bottom + 1; });
    ck((await page.locator('#log .cur').textContent()).includes('18번째') && seen && a === await me(), `위로 훑는다 (${(await page.locator('#log .cur').textContent()).slice(0, 12)})`); await shot('2_위로');
    const over = await ev(() => [...document.querySelectorAll('#log .line span')].filter((e) => e.scrollWidth > e.clientWidth + 1).length); ck(!over, '넘치는 글 없음');
    for (let i = 0; i < 40; i++) await K('ArrowDown'); await z(100); ck((await page.locator('#log .cur').textContent()).startsWith('닫기'), '맨 아래는 닫기'); await K('Space'); await z(600); ck(!(await vis('#log')) && await vis('#pause'), '닫기'); await K('Escape'); await z(300);
    await ev(async () => { const d = await import('/js/ui/dialog.js'); for (let i = 0; i < 130; i++) (await import('/js/ui/log.js')).note('나', `줄 ${i}`); }); await openLog(); ck(await page.locator('#log .line').count() === 100, '100줄까지만 남긴다'); await K('Escape'); await z(300); await K('Escape'); await z(300);
    // 서버가 끊겼을 때
    await cut(); const { goTo } = await import('./proto_game.mjs'); await goTo(page, 'spot:trophy'); await K('Space'); await z(900); const t = await toast(); ck(t.includes('서버와 연결이 끊겼다') && !/fetch/i.test(t), `조사: ${t}`); ck(!(await busy()) && !(await vis('#dialog')) && await walks(), '조사 실패 뒤에도 걷는다'); await shot('3_끊김');
    await ev(async () => { (await import('/js/ui/dialog.js')).talk('sua'); }); await page.waitForFunction(() => !document.querySelector('#dialog .talk').classList.contains('hidden')); await z(300); await page.locator('#dialog .choices button').first().click(); await z(2500);
    ck((await toast()).includes('서버와 연결이 끊겼다') && await ev(() => !document.querySelector('#dialog .talk').classList.contains('hidden')), '대화: 알리고 질문 고르기로 돌아온다'); await page.click('#dialog .bye'); await z(400); ck(!(await vis('#dialog')) && !(await busy()), '대화를 끝낼 수 있다');
    await K('l'); await z(500); await page.fill('#laptop .field', '주차'); await K('Enter'); await z(700); const lt = (await toast()) + (await page.locator('#laptop .results').textContent()); ck(lt.includes('서버와 연결이 끊겼다') && !/Failed to fetch/i.test(lt), `검색: ${lt.slice(0, 60)}`); await K('Escape'); await z(300);
    await K('Control+s'); await page.waitForSelector('#slots:not(.hidden)'); await z(500); await K('Space'); await z(500); ck((await toast()).includes('저장하지 못했다'), '저장: 알린다'); await z(300); if (await vis('#slots')) await K('Escape');
    const got = ev(async () => (await (await import('/js/api.js')).api.scene('autopsy')).length); await z(1500); ck((await toast()).includes('다시 이어지면 계속된다'), '꼭 되어야 하는 부름은 기다린다고 알린다');
    await mend(); await z(300); await goTo(page, 'spot:trophy'); ck(await got > 0, '이어지면 그 부름이 끝난다'); await K('Space'); await z(900); ck(await vis('#dialog'), '다시 이어지면 조사가 된다');
  } else {
    await page.goto(U); await ev(async () => { const p = async (u, b) => (await fetch('/api/w/' + u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) })).json(); const { sid } = await p('new', {}); await fetch('/api/slots/0', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ sid, spot: null, seen: [] }) }); });
    await page.reload(); await page.waitForFunction(() => document.getElementById('home').classList.contains('on')); await z(900); await K('Space');
    await page.waitForFunction(() => !document.getElementById('whud').classList.contains('hidden') && document.getElementById('lids').className === '', null, { timeout: 30000 }); await z(600);
    const free = () => ev(async () => (await import('/js/witness/main.js')).free());
    await ev(async () => { (await import('/js/ui/dialog.js')).say([{ who: '서도윤', text: '어젯밤 일은 기억나요?' }, { who: '나', text: '…아니요.' }]); }); for (let i = 0; i < 12 && await vis('#dialog'); i++) { await K('Space'); await z(350); }
    await openLog(); const rows = await page.locator('#log .line').allTextContents(); ck(await vis('#log') && rows.some((r) => r.includes('어젯밤 일은')) && rows.at(-1).includes('아니요'), `목격자 사건에서도 지난 대화 (${rows.length}줄)`); await shot('4_목격자'); await K('Escape'); await z(300); await K('Escape'); await z(300); ck(await free(), '닫으면 다시 움직일 수 있다');
    await cut(); await K('r'); await z(600); await page.fill('#recall .field', '비'); await K('Enter'); await z(1500); const t = await toast(); ck(t.includes('서버와 연결이 끊겼다') && !/fetch/i.test(t), `떠올리기: ${t}`); await K('Escape'); await z(600); if (await vis('#recall')) { await K('Escape'); await z(600); } ck(await free(), '떠올리기를 닫고 움직일 수 있다');
    const { goTo } = await import('./proto_game.mjs'); const r = await goTo(page, 'spot:w_hand').catch((e) => ({ ok: false, e: e.message })); if (r?.ok !== false) { await K('Space'); await z(900); const t2 = await toast(); ck(t2.includes('서버와 연결이 끊겼다') && await free(), `살펴보기: ${t2.slice(0, 40)}`); } else console.log('  (w_hand 까지 못 가서 살펴보기는 건너뜀)', JSON.stringify(r));
    await mend();
  }
} catch (e) { bad++; console.log(`[${part}] *** 멈춤`, e.message.split('\n')[0]); await shot(`멈춤_${part}`); }
console.log(`[${part}] 끝 · 실패 ${bad} · 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 4))}`); await browser.close();
