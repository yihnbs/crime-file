// 안내 글씨 위치 모음: 조사 10곳 + 출구 + 인물 셋. 인자: 저장 이름
import fs from 'node:fs';
import { begin, put, sleep, OUT, peek } from './proto_game.mjs';
const { browser, page, errors } = await begin({ map: process.argv[3] || '3d' }); await sleep(3500);
const L = [['body', 240, 77], ['phone', 272, 77], ['trophy', 258, 86], ['diary', 285, 77], ['cabinet', 227, 140], ['sua_desk', 78, 128], ['whiteboard', 160, 59], ['clock', 185, 58.5], ['balloons', 197, 88], ['server_door', 297, 146], ['lobby', 157, 156], ['sua', 122, 156], ['boss', 244, 150], ['sunja', 48, 138]];
const out = [];
for (const [id, x, y] of L) {
  await put(page, x, y); const p = await peek(page); const b = await page.locator('#prompt').boundingBox(); if (!b) { console.log(id, '안내 없음', JSON.stringify(p)); continue; }
  if (!p.target.endsWith(id)) console.log(id, '다른 것', p.target);
  const clip = { x: Math.max(0, Math.min(1280 - 380, b.x + b.width / 2 - 190)), y: Math.max(0, Math.min(720 - 300, b.y + b.height / 2 - 130)), width: 380, height: 300 };
  out.push({ id, png: (await page.screenshot({ clip })).toString('base64') });
}
fs.writeFileSync(`${OUT}/${process.argv[2] || 'prompts'}.json`, JSON.stringify(out)); console.log(out.length, errors.length); await browser.close();
