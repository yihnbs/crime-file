// 손맛 확인용 공통 도우미. 걷기·상태 읽기는 proto_game.mjs 것을 그대로 쓰고, 여기에는 화면 녹화와 소리 엿듣기만 있다.
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { launch, toOffice } from './drive.mjs';
export * from './proto_game.mjs';
import { sleep } from './proto_game.mjs';
export const NEW = 'http://127.0.0.1:8751/';     // 지금 파일
export const OLD = 'http://127.0.0.1:8752/';     // 손맛 작업 전 (.backup/3D_사무실_완성)
export const SP = '/private/tmp/claude-501/s/604077061137/scratchpad';
export const SHOTS = `${SP}/polish_shots`;
export const FRAMES = `${SP}/polish_frames`;

/** 게임을 켠다. listen: 스피커로 나가는 소리를 엿듣는다 (window.__ear) */
export async function boot({ url = NEW, map = '', width = 1280, height = 720, settings = null, listen = true, full = false } = {}) {
  const { browser, page, errors } = await launch({ width, height });
  const warns = []; page.on('console', (m) => { if (m.type() === 'warning') warns.push(m.text().slice(0, 300)); });
  if (listen) await page.addInitScript(() => {
    const real = AudioNode.prototype.connect;
    AudioNode.prototype.connect = function (to, ...a) {
      if (to instanceof AudioDestinationNode && !(this instanceof AnalyserNode)) {
        const an = to.context.createAnalyser(); an.fftSize = 2048; real.call(an, to); real.call(this, an); if (!window.__ear) { window.__ear = an; window.__ctx = to.context; } return to;   // 처음 만든 것이 게임 소리다 (Phaser 도 나중에 제 것을 하나 만든다)
      }
      return real.call(this, to, ...a);
    };
  });
  if (settings) await page.addInitScript((s) => localStorage.setItem('whiteout.settings', JSON.stringify(s)), settings);
  await toOffice(page, url + (map ? `?map=${map}` : ''), { full });
  return { browser, page, errors, warns };
}

/** act 가 도는 동안의 화면을 전부 그림으로 남긴다. 돌려주는 값: 프레임 수와 걸린 시간 */
export async function record(page, name, act, { tail = 0 } = {}) {
  const dir = `${FRAMES}/${name}`; rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
  const c = await page.context().newCDPSession(page); const got = [];
  c.on('Page.screencastFrame', (f) => { got.push([f.metadata.timestamp, f.data]); c.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); });
  await c.send('Page.startScreencast', { format: 'png', everyNthFrame: 1 });
  const t0 = Date.now(); const r = await act(); if (tail) await sleep(tail);
  await c.send('Page.stopScreencast'); await c.detach();
  got.forEach(([, d], i) => writeFileSync(`${dir}/${String(i).padStart(4, '0')}.png`, Buffer.from(d, 'base64')));
  const t = got.map(([s]) => s); writeFileSync(`${dir}/times.json`, JSON.stringify(t.map((s) => +(s - t[0]).toFixed(4))));
  console.log(`녹화 ${name}: ${got.length}장 / ${((Date.now() - t0) / 1000).toFixed(1)}초`); return r;
}
export const hold = async (page, key, ms) => { await page.keyboard.down(key); await sleep(ms); await page.keyboard.up(key); };
/** 페이지 안의 (async 도 되는) 조건이 참이 될 때까지 */
export async function until(page, fn, arg = null, ms = 8000) { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (await page.evaluate(fn, arg)) return true; await sleep(30); } throw new Error(`기다리다 지침: ${String(fn).slice(0, 90)}`); }
import { goTo } from './proto_game.mjs';
/** 다른 장소로 (진짜 키로 출구까지 걸어가 Space) */
export async function go(page, to) {
  await goTo(page, `exit:${to}`);
  for (let i = 0; i < 20; i++) { await page.keyboard.press('Space'); await sleep(120); if (await page.evaluate(async (to) => { const v = (await import('/js/stage.js')).view(); return !v || v.world.leaving || v.world.id === to; }, to)) break; }
  await until(page, async (to) => (await import('/js/stage.js')).view()?.world?.id === to, to); await sleep(650);
}
/** 녹화할 때만 붙이는 표시: 왼쪽 아래에 '전/후', 가운데 아래에 방금 난 소리 (GIF 는 소리가 없으니까). 게임에는 없다 */
export async function stamp(page, label, sounds = false) {
  await page.evaluate(async ({ label, sounds }) => {
    const put = (css) => { const d = document.createElement('div'); d.style.cssText = `position:absolute;z-index:99;bottom:1.2cqw;font-size:2cqw;font-weight:bold;pointer-events:none;${css}`; document.getElementById('stage').appendChild(d); return d; };
    if (label) put('left:1.4cqw;color:#fff').textContent = label;
    if (!sounds) return;
    const me = put('left:26cqw;color:#8fc7ff'); const boss = put('left:56cqw;color:#ff9a8a');
    const { sfx } = await import('/js/audio.js'); const NAME = { carpet: '툭', marble: '또각', vinyl: '톡' };
    const flash = (el, text) => { el.textContent = text; clearTimeout(el.t); el.t = setTimeout(() => { el.textContent = ''; }, 110); };
    for (const k of ['step', 'heel', 'sole']) { const real = sfx[k]; if (real) sfx[k] = function (...a) { if (k === 'step') flash(me, `형사 ${NAME[a[0]] ?? '틱'}`); if (k === 'heel') flash(boss, '대표 딱!'); return real.apply(sfx, a); }; }
  }, { label, sounds });
}

/** 대화창을 다 넘기고, 다시 열리지 않을 만큼 조용해질 때까지 (연타하면 닫히자마자 한 번 더 조사할 수 있다) */
export async function settle(page, ms = 9000) {
  const t0 = Date.now(); let quiet = 0;
  while (Date.now() - t0 < ms) {
    const s = await page.evaluate(async () => { const { store } = await import('/js/api.js'); return { open: !document.getElementById('dialog').classList.contains('hidden'), busy: store.busy }; });
    if (s.open) { await page.keyboard.press('Space'); quiet = 0; } else quiet = s.busy ? 0 : quiet + 1;
    if (quiet >= 7) return true; await sleep(60);
  }
  return false;
}
