// 환경설정. node options_flow.mjs <home|game> <저장폴더>
import { launch, toOffice } from './drive.mjs';
const [part, out] = process.argv.slice(2); const U = process.env.GAME; const { browser, page, errors } = await launch(); let bad = 0;
const ck = (ok, w) => { if (!ok) bad++; console.log(`[${part}]`, ok ? '통과' : '*** 실패', w); };
const ev = (f, a) => page.evaluate(f, a); const z = (n) => page.waitForTimeout(n); const K = (k) => page.keyboard.press(k); const shot = (n) => page.screenshot({ path: `${out}/${n}.png` });
await page.addInitScript(() => { const G = window.GainNode; window.__g = []; window.GainNode = class extends G { constructor(...a) { super(...a); window.__g.push(this); } }; const A = window.AudioContext; window.AudioContext = class extends A { constructor(...a) { super(...a); window.__ctx = this; } }; });
const set = (k) => ev(async (k) => (await import('/js/settings.js')).settings.get(k), k);
const kept = () => ev(() => JSON.parse(localStorage.getItem('whiteout.settings') || '{}'));
const optOn = () => ev(() => !document.getElementById('options').classList.contains('hidden'));
const cur = () => ev(() => document.querySelector('#options .cur')?.textContent ?? '');
const homeOn = async () => { await page.waitForFunction(() => document.getElementById('home').classList.contains('on') && document.querySelectorAll('#home .start').length === 4); await z(700); };
const homeCur = () => ev(() => document.querySelector('#home .start.on')?.textContent);
const to = async (name) => { for (const d of ['ArrowDown', 'ArrowUp']) for (let i = 0; i < 14 && !(await cur()).startsWith(name); i++) { if (name.startsWith('처음') && (await cur()).startsWith('조작법')) await K('ArrowRight'); else await K(d); await z(30); } return (await cur()).startsWith(name); };
const master = () => ev(() => Math.round(window.__g[0].gain.value * 1000) / 1000);
try {
  if (part === 'home') {
    await page.goto(U); await homeOn(); await K('ArrowDown'); ck((await homeCur()).includes('환경설정'), '첫 화면에 환경설정'); await shot('1_첫화면'); await K('Space'); await z(500); ck(await optOn(), '열림'); await shot('2_환경설정');
    ck((await cur()).startsWith('전체 음량'), `처음은 전체 음량 (${await cur()})`); await K('ArrowLeft'); await K('ArrowLeft'); await z(300); ck(await set('volume') === 0.8 && (await master()) === 0.4, `전체 음량 0.8 → 스피커 ${await master()}`);
    await to('배경음'); for (let i = 0; i < 3; i++) await K('ArrowLeft'); ck(await set('bgm') === 0.7 && (await kept()).bgm === 0.7, '배경음 7, 저장됨'); const bg = () => ev(() => window.__g.filter((g) => Math.abs(g.gain.value - 0.7) < 0.01).length);
    await z(300); ck(await bg() >= 1, '배경음 길의 크기가 바뀜'); await K('Space'); await z(100); ck(await set('bgm') === 0 && (await cur()).endsWith('끔'), `Space 로 끔 (${await cur()})`); await shot('3_배경음끔'); await K('Space'); ck(await set('bgm') === 0.7, '다시 누르면 그 음량으로');
    for (let i = 0; i < 9; i++) await K('ArrowLeft'); ck(await set('bgm') === 0, '0 밑으로 안 내려간다'); await K('ArrowRight'); ck(await set('bgm') === 0.1, '오른쪽으로 다시 켠다');
    await to('효과음'); await K('Space'); ck(await set('sfx') === 0, '효과음 끔'); await to('말소리'); await K('ArrowLeft'); ck(await set('voice') === 0.9, '말소리 9');
    await page.locator('#options .opt', { hasText: '말소리' }).locator('.bar i').nth(3).click(); ck(await set('voice') === 0.4, '막대를 눌러서 4');
    await to('다른 창'); await K('ArrowRight'); ck(await set('quiet') === false, '다른 창 볼 때 소리'); await K('ArrowRight'); ck(await set('quiet') === false, '끝에서는 멈춘다'); await K('ArrowLeft');
    await to('화면 흔들림'); await K('ArrowLeft'); ck(await set('shake') === 0.5, '흔들림 약하게'); await to('글자 속도'); await K('ArrowRight'); await K('ArrowRight'); ck(await set('textSpeed') === 99, '글자 한 번에'); await shot('4_바꿈');
    await to('전체 화면'); await K('Space'); await z(600); console.log('  전체 화면:', await ev(() => !!document.fullscreenElement), await cur()); if (await ev(() => !!document.fullscreenElement)) { await K('ArrowLeft'); await z(600); ck(!(await ev(() => !!document.fullscreenElement)), '전체 화면 끔'); }
    await to('조작법'); await K('Space'); await z(200); ck(await ev(() => !document.querySelector('#options .help').classList.contains('hidden')) && (await cur()).startsWith('뒤로'), '조작법'); await shot('5_조작법'); await K('Escape'); await z(200); ck(await optOn() && (await cur()).startsWith('조작법'), 'Esc 로 목록으로');
    await K('ArrowRight'); ck((await cur()).startsWith('처음 값'), '옆 단추로'); await K('Escape'); await z(300); ck(!(await optOn()) && (await homeCur()).includes('환경설정'), '닫으면 첫 화면, 환경설정이 골라져 있다');
    await page.reload(); await homeOn(); const k = await kept(); ck(k.volume === 0.8 && k.sfx === 0 && k.textSpeed === 99 && await set('shake') === 0.5, `새로 켜도 남는다 ${JSON.stringify(k)}`);
    await K('ArrowDown'); await K('Space'); await z(400); await to('처음 값'); await K('Space'); ck(await set('sfx') === 0 && (await cur()).includes('한 번 더'), '되돌리기는 한 번 더 묻는다'); await K('ArrowLeft'); await K('ArrowRight'); ck(!(await cur()).includes('한 번 더'), '옮기면 취소');
    await K('Space'); await K('Space'); await z(200); ck(await set('sfx') === 1 && await set('volume') === 1 && await set('textSpeed') === 1 && await set('map') === '3d', '전부 처음 값으로'); await shot('6_처음값');
    const boxes = await ev(() => [...document.querySelectorAll('#options .list *')].filter((e) => e.getClientRects().length && (e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > document.getElementById('stage').getBoundingClientRect().right)).map((e) => e.className)); ck(!boxes.length, `넘치는 글 없음 ${boxes}`);
  } else {
    await toOffice(page, U); await z(1200); const me = () => ev(async () => { const w = (await import('/js/stage.js')).view().world; return `${Math.round(w.me.x)},${Math.round(w.me.y)}`; });
    await K('Escape'); await z(300); await shot('1_메뉴'); await page.click('#pause [data-do=options]'); await z(300); ck(await optOn(), '게임 중 메뉴에서 열림'); await shot('2_게임중');
    const a = await me(); await page.keyboard.down('ArrowLeft'); await z(400); await page.keyboard.up('ArrowLeft'); ck(a === await me() && await set('volume') < 1, '설정 중에는 안 걷고 값이 바뀐다');
    await K('Control+s'); await z(300); ck(await ev(() => document.getElementById('slots').classList.contains('hidden')), '설정 중에는 저장 칸이 안 뜬다');
    await to('글자 속도'); await K('ArrowRight'); await K('ArrowRight'); await to('장소 그림'); await K('ArrowRight'); ck(await set('map') === '2d', '평면으로'); await K('Escape'); await z(300);
    ck(!(await optOn()) && await ev(() => !document.getElementById('pause').classList.contains('hidden')), 'Esc 로 메뉴로 돌아옴'); await K('Escape'); await z(1500); ck(await ev(() => !!window.game?.scene?.isActive?.('office')), '바로 평면 장소로'); await shot('3_평면');
    await K('Escape'); await z(300); await page.click('#pause [data-do=options]'); await z(300); await to('장소 그림'); await K('ArrowLeft'); await K('Escape'); await K('Escape'); await z(1500); ck(await set('map') === '3d' && await ev(async () => !!(await import('/js/stage.js')).view()?.world), '다시 입체로'); await shot('4_입체');
    await ev(async () => { (await import('/js/ui/dialog.js')).say([{ who: '나', text: '글자 속도를 한 번에로 두면 이 줄이 기다리지 않고 통째로 나온다.' }]); }); await z(120); const t1 = await page.locator('#dialog .text').textContent(); ck(t1.length > 30, `글이 한 번에 (${t1.length}자)`); await K('Space'); await z(300);
    await ev(() => { Object.defineProperty(document, 'hidden', { value: true, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }); await z(900); console.log('  소리', await ev(() => [window.__g[0].context.state, document.hidden]), await set('quiet')); ck(await ev(() => window.__g[0].context.state) === 'suspended', '다른 창을 보면 소리가 멎는다');
    await ev(() => { Object.defineProperty(document, 'hidden', { value: false, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }); await z(300); ck(await ev(() => window.__g[0].context.state) === 'running', '돌아오면 다시 난다');
    const n = () => ev(async () => (await (await fetch('/api/slots')).json()).slots.map((s) => s.n).join());
    await K('Control+s'); await page.waitForSelector('#slots:not(.hidden)'); await z(600); await K('Space'); await z(600); ck((await n()).split(',').includes('1'), `1번에 저장 (${await n()})`); await K('Control+s'); await page.waitForSelector('#slots:not(.hidden)'); await z(600);
    await K('Delete'); await z(200); ck((await page.locator('.slot.cur').textContent()).includes('지운다'), 'Delete 는 한 번 더 묻는다'); await shot('5_지우기'); await K('Space'); await z(300); ck((await page.locator('.slot[data-n="1"]').textContent()).includes('덮어쓴다') && (await n()).split(',').includes('1'), 'Space 는 지우지 않는다 (덮어쓰기를 묻는다)');
    await K('ArrowDown'); await K('ArrowUp'); await K('Delete'); await K('Delete'); await z(500); ck(!(await n()).split(',').includes('1') && (await page.locator('.slot[data-n="1"]').textContent()).includes('비어 있음'), `지워짐 (${await n()})`); await shot('6_지움'); await K('Escape');
  }
} catch (e) { bad++; console.log(`[${part}] *** 멈춤`, e.message.split('\n')[0]); await shot('멈춤'); }
console.log(`[${part}] 끝 · 실패 ${bad} · 에러 ${errors.length} ${JSON.stringify(errors.slice(0, 4))}`); await browser.close();
