// 장소 전환을 연속 촬영. 인자: map 저장이름
import fs from 'node:fs';
import { begin, goTo, sleep, OUT, peek } from './proto_game.mjs';
const map = process.argv[2] || '3d'; const name = process.argv[3] || 'trans'; const { browser, page, errors } = await begin({ map }); await sleep(800);
const cdp = await page.context().newCDPSession(page); let frames = []; cdp.on('Page.screencastFrame', (f) => { frames.push({ t: f.metadata.timestamp, d: f.data }); cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); });
const rec = async (label, act, ms) => { frames = []; await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 70, maxWidth: 400, maxHeight: 225, everyNthFrame: 1 }); await sleep(120); const t0 = Date.now() / 1000; await act(); await sleep(ms); await cdp.send('Page.stopScreencast'); return { label, frames: frames.map((f) => ({ t: +(f.t - t0).toFixed(3), d: f.d })) }; };
const out = [];
await goTo(page, 'exit:lobby'); out.push(await rec('사무실→로비', () => page.keyboard.press('Space'), 900)); await sleep(500); console.log(JSON.stringify(await peek(page)));
await goTo(page, 'exit:office'); out.push(await rec('로비→사무실', () => page.keyboard.press('Space'), 900)); console.log(JSON.stringify(await peek(page)));
fs.writeFileSync(`${OUT}/${name}.json`, JSON.stringify(out)); console.log(out.map((o) => `${o.label} ${o.frames.length}장`), errors.length); await browser.close();
