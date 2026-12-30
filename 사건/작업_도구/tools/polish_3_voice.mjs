// 3 대화: 감정마다 같은 문장을 진짜 대화창으로 찍어 보고 걸린 시간, 목소리 높이, 쉬는 동안 조용한지, 실제 신호 크기를 잰다
import { boot, sleep } from './polish_lib.mjs';
const { browser, page, errors, warns } = await boot({ map: '2d', settings: { bgm: 0, ...(process.argv[2] ? JSON.parse(process.argv[2]) : {}) } }); await sleep(600);
const r = await page.evaluate(async () => {
  const { sfx } = await import('/js/audio.js'); const { say, press } = await import('/js/ui/dialog.js'); const calls = []; const real = sfx.talk; const tick = sfx.type; sfx.talk = (f, o) => { calls.push([performance.now(), f, o.gain]); real.call(sfx, f, o); }; sfx.type = () => { calls.push([performance.now(), 0, 0]); tick.call(sfx); };
  const text = '그날 밤에는... 아무도 못 봤어요. 정말이에요, 형사님.'; const el = document.querySelector('#dialog .text'); const out = {}; const buf = new Float32Array(2048);
  for (const [who, face] of [['백수아', 'sua_normal'], ['백수아', 'sua_nervous'], ['백수아', 'sua_sad'], ['백수아', 'sua_cold'], ['강태오', 'boss_normal'], ['강태오', 'boss_sweat'], ['강태오', 'boss_angry'], ['오순자', 'sunja_worried'], ['나', 'det_think'], ['', null]]) {
    calls.length = 0; const t0 = performance.now(); let peak = 0; let sum = 0; let n = 0; let hush = 0; let last = ''; let at = 0; const p = say([{ who, text, portrait: face }]);
    while (el.textContent !== text || performance.now() - t0 < 60) { if (window.__ear) { __ear.getFloatTimeDomainData(buf); let s = 0; for (const v of buf) { peak = Math.max(peak, Math.abs(v)); s += v * v; } sum += s / 2048; n++; } if (el.textContent !== last) { last = el.textContent; at = performance.now(); } if (/\.\.\.$/.test(last)) hush = performance.now() - at; await new Promise(requestAnimationFrame); if (performance.now() - t0 > 9000) break; }
    const ms = performance.now() - t0; const f = calls.map((c) => c[1]).filter(Boolean); const quiet = calls.some((c) => 0); await new Promise((r) => setTimeout(r, 40)); press(); await p;
    out[`${who || '지문'} ${face?.split('_')[1] ?? ''}`] = { 걸린시간: Math.round(ms), 소리: calls.length, 높이: f.length ? `${Math.round(Math.min(...f))}~${Math.round(Math.max(...f))}` : '-', 말줄임쉼: Math.round(hush), 최대신호: +peak.toFixed(3), 평균신호: +Math.sqrt(sum / n).toFixed(4) };
  }
  return out;
});
console.table(r); console.log('에러', errors, '경고', warns); await browser.close();
