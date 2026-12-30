// 지금 화면 + 시안 3개를 이름표와 함께 한 장으로
import fs from 'node:fs';
import { open } from './proto_lib.mjs';
const D = '/Users/yubin/whiteout/design/3d_시안'; const b64 = (f) => `data:image/png;base64,${fs.readFileSync(`${D}/${f}.png`).toString('base64')}`;
const cells = [['전_phaser', '지금 화면', 'Phaser 2D 맵'], ['시안_A', '시안 A · 정면 무대', '정면 0° · 내려다보기 38° · 창으로 든 달빛, 중간 대비'], ['시안_B', '시안 B · 모서리 디오라마', '왼쪽으로 30° · 내려다보기 32° · 옆에서 새는 센 빛, 강한 대비'], ['시안_C', '시안 C · 높은 부감', '오른쪽으로 18° · 내려다보기 55° · 넓고 부드러운 빛, 약한 대비']];
const { browser, page, errors } = await open('a');
try {
  const url = await page.evaluate(async (cells) => {
    const [cw, ch, bar, gap] = [1280, 720, 64, 16]; const c = Object.assign(document.createElement('canvas'), { width: cw * 2 + gap * 3, height: (ch + bar) * 2 + gap * 3 }); const g = c.getContext('2d'); g.fillStyle = '#1a1d27'; g.fillRect(0, 0, c.width, c.height); g.imageSmoothingEnabled = false; g.textBaseline = 'middle'; const size = [];
    for (const [i, [src, name, sub]] of cells.entries()) {
      const im = new Image(); im.src = src; await im.decode(); size.push([im.width, im.height]); const x = gap + (i & 1) * (cw + gap); const y = gap + (i >> 1) * (ch + bar + gap);
      g.fillStyle = '#2a2f40'; g.fillRect(x, y, cw, bar); g.fillStyle = '#ffffff'; g.font = 'bold 36px Galmuri11'; g.fillText(name, x + 18, y + bar / 2); const w = g.measureText(name).width; g.fillStyle = '#aab4cc'; g.font = '24px Galmuri11'; g.fillText(sub, x + 18 + w + 24, y + bar / 2 + 3);
      const k = Math.min(cw / im.width, ch / im.height); g.fillStyle = '#000'; g.fillRect(x, y + bar, cw, ch); g.drawImage(im, x + (cw - im.width * k) / 2, y + bar + (ch - im.height * k) / 2, im.width * k, im.height * k);
    }
    return [c.toDataURL('image/png'), size, [c.width, c.height]];
  }, cells.map(([f, n, s]) => [b64(f), n, s]));
  fs.writeFileSync(`${D}/비교.png`, Buffer.from(url[0].split(',')[1], 'base64')); console.log('원본 크기', JSON.stringify(url[1]), '비교.png', url[2], '오류', errors.length);
} finally { await browser.close(); }
