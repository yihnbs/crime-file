// 말하는 박자와 목소리. 사람마다 높이와 결이 다르고, 감정마다 빠르기·떨림·크기·쉬는 길이가 다르다.
// 서버가 주는 값 중에서는 표정(emotion, 조연은 표정 칸)만 쓴다. 거짓말이나 새 증언을 알려 주는 값을 여기에 섞으면
// 소리만 듣고 범인을 맞힐 수 있게 되니 절대 넣지 않는다.
import { LANG, tr } from './i18n.js';
import { sfx } from './audio.js';
import { settings } from './settings.js';

// 인물 id → [높이 Hz, 파형, 크기]. 낮은 목소리는 작은 스피커에서 안 들려서 배음이 많은 파형을 쓴다
const CAST = {
  me: [152, 'sawtooth', 0.62], sua: [326, 'triangle', 1], boss: [112, 'sawtooth', 0.8], sunja: [228, 'triangle', 1.1],
  guard: [138, 'square', 0.5], owner: [268, 'triangle', 1.05], kim: [204, 'square', 0.42],
  det: [128, 'sawtooth', 0.72], yeoreum: [300, 'triangle', 0.95], doyun: [172, 'sawtooth', 0.55], sera: [282, 'triangle', 0.9], mansu: [118, 'square', 0.5],   // 기억을 잃은 목격자
  sodam: [292, 'triangle', 0.95], hyesuk: [236, 'triangle', 1], chunho: [126, 'sawtooth', 0.7], eunchan: [176, 'sawtooth', 0.55], tak: [108, 'sawtooth', 0.75], boksun: [246, 'triangle', 0.8],   // 수상한 마을
  jeongsik: [150, 'square', 0.45], gapsu: [122, 'square', 0.5], suncheol: [114, 'square', 0.48], malsuk: [258, 'triangle', 1.05], v_mom: [250, 'triangle', 0.8], v_phone_voice: [250, 'triangle', 0.8], v_police: [140, 'square', 0.45], v_jian: [304, 'triangle', 0.6],
  '???': [182, 'square', 0.4], [tr('who.senior')]: [124, 'sawtooth', 0.7],                       // 수화기 너머. 어느 용의자와도 닮지 않게 따로 둔다
};
// ms: 한 글자, uneven: 박자가 들쭉날쭉한 정도, pitch: 높이, tune: 억양의 폭 (0 = 한 음으로), gain: 크기,
// rest: 쉬는 길이, hitch: 낱말 사이에서 말이 걸릴 확률, fall: 한 음절이 끝나며 내려앉는 정도
const MOOD = {
  normal: { ms: 31, uneven: 0.12, pitch: 1, tune: 1, gain: 1, rest: 1, hitch: 0, fall: 0.96 },
  nervous: { ms: 25, uneven: 0.65, pitch: 1.09, tune: 1.7, gain: 0.8, rest: 0.8, hitch: 0.3, fall: 1.05 },      // 빨라졌다 걸렸다 한다
  worried: { ms: 38, uneven: 0.3, pitch: 1.03, tune: 1.2, gain: 0.8, rest: 1.25, hitch: 0.14, fall: 0.95 },
  sad: { ms: 50, uneven: 0.18, pitch: 0.9, tune: 0.6, gain: 0.6, rest: 1.7, hitch: 0.08, fall: 0.86 },          // 느리고 작고 끝이 처진다
  cold: { ms: 36, uneven: 0, pitch: 0.93, tune: 0.12, gain: 0.85, rest: 0.7, hitch: 0, fall: 1 },              // 자로 잰 듯 고르고 억양이 없다
  sweat: { ms: 33, uneven: 0.5, pitch: 1.07, tune: 1.4, gain: 0.8, rest: 1.35, hitch: 0.34, fall: 0.94 },       // 더듬는다
  angry: { ms: 20, uneven: 0.1, pitch: 1.12, tune: 1.3, gain: 1.7, rest: 0.5, hitch: 0, fall: 0.8 },            // 쏘아붙인다
  shocked: { ms: 23, uneven: 0.35, pitch: 1.24, tune: 1.6, gain: 1.2, rest: 1.4, hitch: 0.12, fall: 1.08 },
  think: { ms: 36, uneven: 0.15, pitch: 0.96, tune: 0.8, gain: 0.85, rest: 1.2, hitch: 0, fall: 0.95 },
  sharp: { ms: 24, uneven: 0.05, pitch: 1.04, tune: 1, gain: 1.2, rest: 0.7, hitch: 0, fall: 0.88 },
};
const SAME = { f0: 'normal', f1: 'nervous', f2: 'sweat', f3: 'angry', annoyed: 'cold', surprise: 'shocked' };   // 조연은 표정 칸 번호로 온다
const STILL = { ...MOOD.normal, rest: 0.6 };                                        // 지문. 고르게 찍힌다

const DOT = /[.…]/;
const LETTER = /[\p{L}\p{N}]/u;

/** '나'의 목소리를 이 인물의 것으로 (사건마다 내가 다르다) */
export const speakAs = (id) => { CAST.me = CAST[id]; };

/** 말 한 줄. who = 인물 id · 'me' 형사 · 없으면 지문, mood = 표정 이름 또는 조연의 표정 칸 'f0'~'f3' */
export function voice(who, mood = 'normal') {
  const cast = CAST[who]; const m = cast ? MOOD[SAME[mood] || mood] || MOOD.normal : STILL; let beat = 0;
  return {
    /** i 번째 글자를 찍고 나서 다음 글자까지 쉬는 시간 (ms) */
    wait(text, i) {
      const c = text[i]; const next = text[i + 1] || ''; let ms = m.ms * (1 + (Math.random() * 2 - 1) * m.uneven);
      if (c === '…' || (c === '.' && (next === '.' || text[i - 1] === '.'))) ms = DOT.test(next) ? 95 : 300 * m.rest;   // 말줄임표: 점마다 머뭇거리고 끝에서 한참 쉰다
      else if ('.?!'.includes(c) && next === ' ') ms = 210 * m.rest;
      else if (c === ',' || c === '—') ms = 120 * m.rest;
      else if (c === ' ') ms = Math.random() < m.hitch ? 150 : ms * 0.6;
      return ms / settings.get('textSpeed') / LANG.stretch;       // 같은 말도 언어마다 글자 수가 다르다
    },
    /** i 번째 글자의 소리. 쉬는 글자는 조용하다 */
    speak(text, i) {
      const c = text[i]; if (!LETTER.test(c) || beat++ % 2) return;
      if (!cast) { sfx.type(); return; }
      const code = c.charCodeAt(0) - 0xac00; const vowel = code >= 0 && code < 11172 ? Math.floor((code % 588) / 28) : code & 15;
      const tune = 1 + (((vowel * 7) % 11) - 5) * 0.022 * m.tune;                    // 모음마다 음이 다르다 → 같은 말은 늘 같은 가락
      const tail = text.slice(i + 1, i + 4); const end = tail.includes('?') ? 1.16 : /[.!]/.test(tail) && !tail.includes('..') ? 0.93 : 1;
      sfx.talk(cast[0] * m.pitch * tune * end, { type: cast[1], gain: cast[2] * m.gain, dur: Math.min(0.09, 0.034 + m.ms / 1000), fall: m.fall });
    },
  };
}
