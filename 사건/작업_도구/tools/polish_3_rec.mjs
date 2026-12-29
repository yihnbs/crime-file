// 3 대화 녹화. 인자: old|new, 3d|2d, 사람, 몇 번째 화제
import { boot, stamp, record, go, goTo, sleep, OLD, NEW } from './polish_lib.mjs';
const [which = 'new', map = '3d', id = 'sunja', topic = '0'] = process.argv.slice(2); const extra = /guard|owner|kim/.test(id); const { browser, page, errors } = await boot({ url: which === 'old' ? OLD : NEW, map }); await sleep(700); await page.addStyleTag({ content: '#toast{display:none}' });
if (id === 'guard') await go(page, 'lobby'); console.log((await goTo(page, `${extra ? 'extra' : 'npc'}:${id}`)).ok); await stamp(page, which === 'old' ? '전' : '후'); await page.addStyleTag({ content: '#stage>div[style*="z-index:99"]{bottom:auto!important;top:4.5cqw}' });
const ready = () => page.evaluate(() => { const t = document.querySelector('#dialog .talk'); return !t.classList.contains('hidden') && [...t.querySelectorAll('button')].some((b) => !b.disabled); });
const wait = async (keys) => { for (let i = 0; i < 90 && !(await ready()); i++) { if (keys && i > 14) await page.keyboard.press('Space'); await sleep(60); } };
await record(page, `3_${id}_${map}_${which}`, async () => { const t = Date.now(); const at = (w) => console.log(w, ((Date.now() - t) / 1000).toFixed(2)); await sleep(200); await page.keyboard.press('Space'); at('말걸기'); await wait(true); at('메뉴'); await sleep(200); await page.click('#dialog .ask-open'); await page.click(`#dialog .choices button >> nth=${topic}`); at('질문'); await sleep(300); await wait(extra); at('대답'); await sleep(400); });
console.log(errors); await browser.close();
