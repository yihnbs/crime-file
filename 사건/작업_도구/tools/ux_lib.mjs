// UI/UX 작업용 도우미: 판을 API 로 앞당겨 만들어 1번 칸에 넣고, 화면에서 이어하기로 들어간다
import { launch } from './drive.mjs';
import { goTo, put, peek, sleep } from './proto_game.mjs';
export { goTo, put, peek, sleep };
export async function boot(U, w = 1280, h = 720) {
  const b = await launch({ width: w, height: h }); const { page } = b; const ev = (f, a) => page.evaluate(f, a); await page.goto(U);
  const post = (path, body = {}, method = 'POST') => ev(async ([path, body, method]) => { const r = await fetch(path, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); const j = await r.json(); if (!r.ok) throw new Error(path + JSON.stringify(j)); return j; }, [path, body, method]);
  const home = () => page.waitForFunction(() => document.getElementById('home').classList.contains('on') && document.querySelectorAll('#home .start').length > 2);
  const load = async (sid, spot, seen = []) => {
    await post(`/api/slots/${process.env.SLOT || 1}`, { sid, spot, seen }, 'PUT'); await page.reload(); await home(); await sleep(300);
    await ev(() => { const i = [...document.querySelectorAll('#home .start')].find((x) => x.textContent.includes('이어하기')); i.click(); }); await page.waitForFunction(() => { const x = document.getElementById('slots'); return x && !x.classList.contains('hidden'); }, null, { timeout: 15000 }); await sleep(300);
    await page.click(`.slot[data-n="${process.env.SLOT || 1}"]`);
    await page.waitForFunction(() => ['hud', 'whud'].some((h) => !document.getElementById(h).classList.contains('hidden')) && document.getElementById('lids').className === '' && document.getElementById('black').classList.contains('hidden'), null, { timeout: 40000 }); await sleep(900);
  };
  const ipo = async (spot = { place: 'office', x: 157, y: 150, row: 'up', flip: false }) => {
    const { sid } = await post('/api/new'); for (const object of ['trophy', 'diary', 'clock']) await post('/api/investigate', { sid, object });
    const st = (await post('/api/talk', { sid, npc: 'sua', choice: (await ev(async (s) => (await (await fetch('/api/state?sid=' + s)).json()), sid)).suspects?.sua?.topics?.[0]?.id })).state; await load(sid, spot, ['trophy', 'diary', 'clock']); return { sid, st };
  };
  const wit = async (spot = { place: 'ward', x: 99, y: 72, row: 'up', flip: false }, ch = 1) => {
    const { sid } = await post('/api/w/new'); await post('/api/w/look', { sid, spot: 'w_hand' });
    if (ch > 1) { await post('/api/w/talk', { sid, npc: 'det', topic: (await post('/api/w/look', { sid, spot: 'w_window' })).state.people.det.topics[0].id }); await post('/api/w/recall', { sid, text: '비' }); }
    await load(sid, spot, ['w_hand']); return { sid };
  };
  const menuUp = (ms = 12000) => page.waitForFunction(() => { const d = document.getElementById('dialog'); const t = d.querySelector('.talk'); return !d.classList.contains('hidden') && !t.classList.contains('hidden') && !d.classList.contains('thinking') && !d.classList.contains('asked'); }, null, { timeout: ms });
  const mash = async (ms = 20000) => { const t = Date.now(); while (Date.now() - t < ms) { const r = await ev(() => { const d = document.getElementById('dialog'); const t = d.querySelector('.talk'); return d.classList.contains('hidden') ? 'closed' : !t.classList.contains('hidden') && !d.classList.contains('asked') ? 'menu' : ''; }); if (r) return r; await page.keyboard.press('Space'); await sleep(80); } throw new Error('대사가 안 끝난다'); };
  return { ...b, ev, post, home, load, ipo, wit, menuUp, mash };
}
