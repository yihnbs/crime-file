// main.js 를 아직 안 고쳤을 때 버티는지: 위쪽 표시와 옛 심문 고르기 모양
import { launch, toOffice } from './drive.mjs'; import { sleep, SHOTS } from './polish_lib.mjs';
const U = process.env.GAME || 'http://127.0.0.1:8771/'; const { browser, page, errors } = await launch(); await toOffice(page, `${U}?map=2d`); await sleep(500); await page.screenshot({ path: `${SHOTS}/6_raw_1.png` });
await page.evaluate(() => { const id = 'sua'; const m = document.createElement('div'); m.className = 'modal interro-pick'; m.innerHTML = `<div class="sheet"><h2>밤 · 심문실</h2><p>누구를 데려갈까?</p><div class="cards"><button data-id="${id}"><span class="face" style="background-image:url(assets/bust_${id}.png);aspect-ratio:130/150"></span><b>이름</b><small>역할</small></button></div><button class="skip">오늘은 그냥 둔다</button></div>`; document.querySelector('#stage').append(m); });
await sleep(200); await page.screenshot({ path: `${SHOTS}/6_raw_2.png` }); console.log(JSON.stringify(errors)); await browser.close();
