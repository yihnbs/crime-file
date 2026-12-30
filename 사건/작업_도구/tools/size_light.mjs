import { launch, toOffice } from './drive.mjs';
const { browser, page, errors } = await launch(); await toOffice(page, 'http://127.0.0.1:8743/'); await page.waitForTimeout(400);
const V = JSON.parse(process.argv[2]); let i = 0;
for (const v of V) {
  await page.evaluate(async (v) => { const o = (await import('/js/stage.js')).view(); const s = o.set; const L = s.lights; const k = s.look; o.world.me.x = 222; o.world.me.y = 152;
    L.leds.forEach((l, i) => { l.intensity = v.leds[i]; }); L.top.intensity = v.top; L.room.intensity = v.room; s.pipe.mCompose.uniforms.uPal.value = !!v.pal; o.dirty = true; }, v);
  await page.waitForTimeout(400); await page.screenshot({ path: `size/shots/빛_${i++}.png`, clip: { x: 640, y: 90, width: 640, height: 480 } });
}
console.log(errors.length); await browser.close();
