// 6 UI 화면 보기: 모든 화면을 차례로 찍는다. 인자: 이름표 [지도] [가로x세로] [묶음 a|b|c]. 환경변수 GAME = 서버
import { mkdirSync } from 'node:fs';
import { launch, toOffice } from './drive.mjs';
import { goTo, go, sleep, settle, SHOTS } from './polish_lib.mjs';
const [tag = 'new', map = '3d', wh = '1280x720', part = 'abc'] = process.argv.slice(2); const [width, height] = wh.split('x').map(Number); const U = process.env.GAME || 'http://127.0.0.1:8771/'; const dir = `${SHOTS}/6_${tag}`; mkdirSync(dir, { recursive: true });
const { browser, page, errors } = await launch({ width, height }); const shot = async (n) => { await page.screenshot({ path: `${dir}/${n}.png` }); };
const ready = () => page.evaluate(() => { const d = document.getElementById('dialog'); const t = d.querySelector('.talk'); return !d.classList.contains('hidden') && !t.classList.contains('hidden') && !d.classList.contains('thinking') && [...t.querySelectorAll('.row button')].some((b) => !b.disabled); });
const lines = async () => { for (let i = 0; i < 200 && !(await ready()); i++) { await page.keyboard.press('Space'); await sleep(60); } await sleep(350); };
const asking = async () => { if (await page.isVisible('#dialog .ask-open')) await page.click('#dialog .ask-open'); await sleep(120); };
await page.goto(U); await sleep(900); if (part.includes('a')) await shot('01_시작');
await toOffice(page, `${U}?map=${map}`); await sleep(1100);
if (part.includes('a')) {
  await shot('02_사무실'); await page.keyboard.press('KeyL'); await sleep(350); await shot('03_노트북'); await sleep(3600);
  await page.fill('#laptop .searchbar input', '강태오'); await page.keyboard.press('Enter'); await sleep(700); await shot('04_검색');
  await page.locator('#laptop .result:not(.locked)').first().click(); await sleep(500); await shot('05_문서'); await page.keyboard.press('Escape'); await sleep(200);
  await page.keyboard.press('KeyP'); await goTo(page, 'npc:sua', { tries: 12 }); await sleep(300); await shot('06_말걸기'); await page.keyboard.press('Space'); await sleep(200); await lines(); await shot('07_대화메뉴'); await asking(); await shot('08_물어보기');
  await page.locator('#dialog .choices button').first().click(); await sleep(900); await shot('09_묻는중'); await lines(); await asking(); await shot('10_대답'); await page.click('#dialog .bye'); await sleep(400);
  await goTo(page, 'spot:trophy'); await page.keyboard.press('Space'); await sleep(900); await shot('11_조사'); await settle(page); await shot('12_증거알림');
}
if (part.includes('b')) {
  await go(page, 'lobby'); await page.screenshot({ path: `${dir}/13_로비.png` }); await goTo(page, 'extra:guard'); await page.keyboard.press('Space'); await sleep(200); await lines(); await shot('14_조연'); await page.click('#dialog .bye'); await sleep(400);
  await go(page, 'gukbap'); await sleep(500); await shot('15_국밥집');
}
if (part.includes('c')) {   // 밤: 상태를 밤으로 만들지 않고 화면만 띄운다 → 진짜 흐름은 polish_play story 가 본다
  await page.evaluate(async () => { const { bang, toast } = await import('/js/ui/fx.js'); toast('행동력이 부족하다', 'warn'); toast('1층 로비', 'place'); toast('수첩에 증언 기록: "집에서 쉬었습니다. 8시 반에…"'); toast('증거 획득: 강태오 차량 주차 기록', 'clue'); bang(); }); await sleep(700); await shot('16_모순글씨');
}
console.log(tag, '에러', JSON.stringify(errors.slice(0, 5))); await browser.close();
