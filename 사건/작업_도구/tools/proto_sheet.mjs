// JSON([{id, png}]) 을 한 장으로. 인자: 입력 출력 열수 칸너비 칸높이
import fs from 'node:fs';
import { launch } from './drive.mjs';
const [inp, out, cols = 5, w = 380, h = 300] = process.argv.slice(2); const L = JSON.parse(fs.readFileSync(inp)); const { browser, page } = await launch({ width: cols * (+w + 6), height: Math.ceil(L.length / cols) * (+h + 6) });
await page.setContent(`<body style="margin:0;background:#333;display:grid;grid-template-columns:repeat(${cols},${w}px);gap:6px">${L.map((s) => `<div style="position:relative;height:${h}px"><img src="data:image/png;base64,${s.png}" style="width:${w}px;height:${h}px;image-rendering:pixelated"><b style="position:absolute;left:4px;bottom:4px;font:14px monospace;color:#fff;background:#000">${s.id}</b></div>`).join('')}</body>`); await page.waitForTimeout(250); await page.screenshot({ path: out }); await browser.close();
