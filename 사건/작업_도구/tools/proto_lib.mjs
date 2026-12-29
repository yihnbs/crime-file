// 3D 시안 검사용 도우미 (3D 담당 전용)
import fs from 'node:fs';
import { launch } from './drive.mjs';
export const URL0 = 'http://127.0.0.1:8741/proto3d/index.html';
export async function open(v, extra = '') {
  const { browser, page, errors } = await launch();
  const warns = []; page.on('console', (m) => { if (m.type() === 'warning') warns.push(m.text().slice(0, 300)); });
  await page.goto(`${URL0}?v=${v}${extra}`);
  try { await page.waitForFunction(() => window.proto?.ready, null, { timeout: 25000 }); } catch (e) { console.log(`[${v}] 준비 안 됨`, JSON.stringify({ errors, warns }, null, 1)); await browser.close(); throw new Error(`${v} 실패`); }
  await page.evaluate(() => window.proto.pause(true));
  return { browser, page, errors, warns };
}
/** 640×360 그림을 k배 최근접으로 키워 PNG 저장. crop: [x,y,w,h] (내부 픽셀) */
export async function save(page, file, { k = 2, crop = null, view = 0 } = {}) {
  const url = await page.evaluate(({ k, crop, view }) => {
    const { stage } = window.proto; stage.pipe.mCompose.uniforms.uView.value = view; stage.render(); const px = stage.pipe.read(); stage.pipe.mCompose.uniforms.uView.value = 0;
    const a = Object.assign(document.createElement('canvas'), { width: 640, height: 360 }); a.getContext('2d').putImageData(new ImageData(px, 640, 360), 0, 0);
    const [x, y, w, h] = crop || [0, 0, 640, 360]; const b = Object.assign(document.createElement('canvas'), { width: w * k, height: h * k }); const c = b.getContext('2d'); c.imageSmoothingEnabled = false; c.drawImage(a, x, y, w, h, 0, 0, w * k, h * k);
    return b.toDataURL('image/png');
  }, { k, crop, view });
  fs.writeFileSync(file, Buffer.from(url.split(',')[1], 'base64'));
}
