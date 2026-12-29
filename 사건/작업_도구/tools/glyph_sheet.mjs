import { launch } from './drive.mjs';
const { browser, page } = await launch({ width: 1500, height: 900 }); await page.goto('http://127.0.0.1:8742/bgm.html');
await page.evaluate(async () => { const F = [['Galmuri9', 10, ''], ['Galmuri11', 12, ''], ['Galmuri11', 12, 'bold '], ['Galmuri14', 15, '']];
  for (const n of ['Galmuri9', 'Galmuri14']) { const f = new FontFace(n, `url(/assets/fonts/${n}.woff2)`); await f.load(); document.fonts.add(f); } for (const [n, s, b] of F) await document.fonts.load(`${b}${s}px ${n}`, '가');
  document.body.innerHTML = ''; document.body.style.cssText = 'display:block;background:#efe4c8;margin:0'; const c = document.createElement('canvas'); c.width = 300; c.height = 180; c.style.cssText = 'width:1500px;height:900px;image-rendering:pixelated;display:block'; document.body.append(c);
  const x = c.getContext('2d'); x.textBaseline = 'top'; x.fillStyle = '#2a2024'; let y = 4; for (const [n, s, b] of F) { x.font = `${b}${s}px ${n}`; x.fillText('24시 한우국밥 화장실 수육 11,000', 4, y); x.fillText('외상 사절. 경찰도. 간호사실 우편함', 4, y + s + 4); y += (s + 4) * 2 + 6; }
  const d = x.getImageData(0, 0, 300, 180); for (let i = 0; i < d.data.length; i += 4) d.data[i + 3] = d.data[i + 3] > 127 ? 255 : 0; x.putImageData(d, 0, 0); });
await page.screenshot({ path: 'font/glyphs.png' }); await browser.close();
