import { boot, sleep } from './ux_lib.mjs';
const out = process.argv[2]; const b = await boot(process.env.GAME); const { page } = b;
for (const [n, s] of [['ward', { place: 'ward', x: 120, y: 130, row: 'down', flip: false }], ['hall', { place: 'hall', x: 90, y: 110, row: 'down', flip: false }]]) {
  await Promise.race([b.wit(s, 1).catch((e) => console.log(n, e.message.slice(0, 200))), sleep(16000)]); await page.screenshot({ path: `${out}/${n}.png` });
}
await b.browser.close(); process.exit(0);
