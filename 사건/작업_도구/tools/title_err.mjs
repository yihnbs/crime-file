import { launch } from './drive.mjs';
const { browser, page } = await launch();
page.on('pageerror', (e) => console.log(e.stack.split('\n').slice(0, 4).join('\n')));
await page.route('**/api/**', (r) => r.fulfill({ json: { lines: [] } }));
await page.goto('http://127.0.0.1:8741/'); await page.waitForTimeout(1500); await browser.close();
