// 본구현 전후 비교 한 장: 줄 = 상황, 왼쪽 = 전(Phaser 2D), 오른쪽 = 후(Three.js 3D)
import fs from 'node:fs';
import { launch } from './drive.mjs';
const G = '../proto_work/g'; const OUT = '/Users/yubin/whiteout/design/3d_시안/본구현_전후.png';
const uri = (n) => `data:image/png;base64,${fs.readFileSync(`${G}/${n}.png`).toString('base64')}`;
const rows = [['office', '사무실에 막 들어왔을 때'], ['talk', '백수아와 대화'], ['bang', '강태오의 모순을 잡은 순간']];
const { browser, page } = await launch({ width: 2624, height: 2500 }); await page.goto('http://127.0.0.1:8742/proto3d/index.html?v=a');
await page.setContent(`<style>@font-face{font-family:G;src:url(http://127.0.0.1:8742/assets/fonts/Galmuri11.woff2)}@font-face{font-family:G;font-weight:bold;src:url(http://127.0.0.1:8742/assets/fonts/Galmuri11-Bold.woff2)}
body{margin:0;background:#15161d;color:#e8ebf4;font:24px G;padding:24px;width:2576px;box-sizing:content-box}
.g{display:grid;grid-template-columns:1280px 1280px;gap:14px 16px}h2{margin:0;font:bold 36px G}p{margin:14px 0 2px;grid-column:1/3;color:#aab3c8;font-size:24px}img{display:block;width:1280px;height:720px;image-rendering:pixelated}</style>
<div class="g"><h2>전 · Phaser 2D</h2><h2>후 · Three.js 3D</h2>${rows.map(([k, t]) => `<p>${t}</p><img src="${uri(`before_${k}`)}"><img src="${uri(`after_${k}`)}">`).join('')}</div>`);
await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(500);
const box = await page.locator('body').boundingBox(); await page.screenshot({ path: OUT, clip: { x: 0, y: 0, width: 2624, height: Math.ceil(box.height) } }); console.log(OUT, Math.ceil(box.height)); await browser.close();
