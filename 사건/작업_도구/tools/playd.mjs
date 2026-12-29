// 플레이어용 화면 조종기. 진짜 크롬에 키보드와 마우스만 보낸다
import http from 'http'; import fs from 'fs'; import { launch } from './drive.mjs';
const P = process.argv[2]; const { page, errors } = await launch(); await page.goto('http://127.0.0.1:8893/'); let n = 0; const T0 = Date.now(); const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const K = { up: 'ArrowUp', down: 'ArrowDown', left: 'ArrowLeft', right: 'ArrowRight', space: 'Space', enter: 'Enter', esc: 'Escape', tab: 'Tab', backspace: 'Backspace' }; const key = (k) => K[k.toLowerCase()] ?? k;
const seen = () => page.evaluate(() => { const o = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); while (w.nextNode()) { const t = w.currentNode; const s = t.textContent.trim(); const e = t.parentElement; if (!s || ['SCRIPT', 'STYLE'].includes(e.tagName) || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue; const r = document.createRange(); r.selectNodeContents(t); const b = r.getBoundingClientRect(); if (b.width && b.bottom > 0 && b.top < innerHeight && b.right > 0 && b.left < innerWidth) o.push(`${s}  @${Math.round(b.x + b.width / 2)},${Math.round(b.y + b.height / 2)}`); } return o; });
async function run(line) {
  for (const c of line.split(';').map((s) => s.trim()).filter(Boolean)) {
    const [op, ...a] = c.split(/\s+/); const rest = c.slice(op.length).trim();
    if (op === 'key') for (const k of a) { await page.keyboard.press(key(k)); await sleep(160); }
    else if (op === 'hold') { const ks = a.slice(0, -1).map(key); const ms = Math.min(6000, +a.at(-1)); for (const k of ks) await page.keyboard.down(k); await sleep(ms); for (const k of ks) await page.keyboard.up(k); await sleep(150); }
    else if (op === 'type') await page.keyboard.type(rest, { delay: 25 });
    else if (op === 'click') { await page.mouse.click(+a[0], +a[1]); await sleep(200); }
    else if (op === 'move') { await page.mouse.move(+a[0], +a[1]); await sleep(150); }
    else if (op === 'wait') await sleep(Math.min(20000, +a[0]));
    else if (op !== 'look') throw new Error(`모르는 명령 ${op}`);
  }
}
http.createServer(async (q, r) => { let b = ''; for await (const x of q) b += x; let err = ''; const e0 = errors.length; try { await run(b); } catch (e) { err = e.message; } await sleep(250); const f = `${P}/shots/${String(++n).padStart(3, '0')}.png`; let t = []; try { await page.screenshot({ path: f }); t = await seen(); } catch (e) { err += e.message; }
  const m = ((Date.now() - T0) / 60000).toFixed(1); const out = [`[${m}분, ${n}번째] AI 대답 ${fs.readFileSync(`${P}/ai_count.txt`, 'utf8')}`, err && `조종기 오류: ${err}`, errors.length > e0 && `게임 오류: ${errors.slice(e0).join(' | ')}`, '화면 글자:', ...t, `사진: ${f}`].filter(Boolean).join('\n');
  fs.appendFileSync(`${P}/history.txt`, `> ${b}\n${out}\n\n`); r.end(out); }).listen(8894, '127.0.0.1', () => console.log('준비'));
