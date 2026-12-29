import { launch, toOffice } from './drive.mjs';
const O='/Users/yubin/whiteout/design/art_v2/scenes/예시/상장전야_장소/'; const U='http://127.0.0.1:8742/';
const one = async (n, go) => { const { browser, page } = await launch({ width: 1920, height: 1080 }); try { await toOffice(page, U); await page.addStyleTag({ content: '#hud,#prompt,#keys,#toast,#dialog,#hand,#panel{visibility:hidden!important}' }); await page.waitForTimeout(1200); await go(page); await page.screenshot({ path: O + n + '.png' }); console.log('저장', n); } catch (e) { console.log('실패', n, e.message.split('\n')[0]); } await browser.close(); };
await Promise.all([
  one('지금_사무실', async () => {}),
  one('지금_이사실쪽', async (p) => { await p.keyboard.down('ArrowRight'); await p.waitForTimeout(1500); await p.keyboard.up('ArrowRight'); await p.keyboard.down('ArrowUp'); await p.waitForTimeout(900); await p.keyboard.up('ArrowUp'); await p.waitForTimeout(900); }),
  one('지금_심문실', async (p) => { await p.evaluate(async () => { const s = await import('/js/stage.js'); await s.enterInterro('sua'); }); await p.waitForTimeout(1800); }),
]);
