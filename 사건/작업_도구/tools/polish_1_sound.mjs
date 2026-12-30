// 소리를 귀 대신 숫자로: 효과음 하나하나를 오프라인으로 그려서 크기·높이·길이를 잰다
import { launch } from './drive.mjs';
import { NEW } from './polish_lib.mjs';
const { browser, page, errors } = await launch(); await page.goto(NEW + 'bgm.html').catch(() => {});
const r = await page.evaluate(async () => {
  const SR = 44100; const out = {}; let n = 0;
  const measure = async (label, play, sec = 0.6) => {
    const off = new OfflineAudioContext(2, SR * sec, SR); window.AudioContext = function () { return off; };
    const m = await import(`/js/audio.js?check=${n++}`); m.unlock(); play(m.sfx); const b = await off.startRendering();
    const L = b.getChannelData(0); const R = b.getChannelData(1); let peak = 0; let e = 0; let last = 0; let eL = 0; let eR = 0;
    for (let i = 0; i < L.length; i++) { const v = Math.max(Math.abs(L[i]), Math.abs(R[i])); peak = Math.max(peak, v); eL += L[i] ** 2; eR += R[i] ** 2; }
    for (let i = 0; i < L.length; i++) if (Math.max(Math.abs(L[i]), Math.abs(R[i])) > peak * 0.05) last = i;
    const N = 2048; let num = 0; let den = 0; const mono = Float32Array.from({ length: N }, (_, i) => (L[i] + R[i]) * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / N)));
    for (let k = 1; k < N / 2; k += 2) { let re = 0; let im = 0; for (let i = 0; i < N; i++) { const a = (2 * Math.PI * k * i) / N; re += mono[i] * Math.cos(a); im -= mono[i] * Math.sin(a); } const p = re * re + im * im; num += p * ((k * SR) / N); den += p; }
    e = Math.sqrt((eL + eR) / 2 / (SR * 0.1));
    out[label] = `최대 ${peak.toFixed(4)} · 세기 ${e.toFixed(4)} · 무게중심 ${Math.round(num / den)}Hz · 길이 ${((last / SR) * 1000).toFixed(0)}ms · 왼/오 ${(Math.sqrt(eL / (eR || 1e-12))).toFixed(2)}`;
  };
  const near = (d) => 1 / (1 + (d / 60) ** 2);
  for (const f of ['carpet', 'marble', 'vinyl']) for (const k of [0, 1]) await measure(`${f} ${k ? '오른발' : '왼발'}`, (s) => s.step(f, k, 1));
  for (const d of [15, 60, 120, 200]) await measure(`대표 딱 (거리 ${d})`, (s) => s.heel(near(d), 0));
  await measure('대표 딱 오른쪽 60', (s) => s.heel(near(60), 0.5)); await measure('대표 멀쩡한 발 (15)', (s) => s.sole(near(15), 0));
  await measure('글자 소리 (비교)', (s) => s.type()); await measure('버튼 (비교)', (s) => s.click()); await measure('모순 쾅 (비교)', (s) => s.bang());
  return out;
});
for (const [k, v] of Object.entries(r)) console.log(k.padEnd(18), v); console.log('에러', errors.filter((e) => !/404/.test(e))); await browser.close();
