// 형사의 심리 → 배경음악. 헛걸음(아무것도 안 나온 조사, 건진 게 없는 질문)이 쌓이면 '미궁',
// 새 증거나 증언을 얻으면 다시 사무실 곡으로.
import { tr } from './i18n.js';
import { bgm, sfx } from './audio.js';
import { toast } from './ui/fx.js';
import { store } from './api.js';
import { hear } from './village/sound.js';

const LIMIT = 4;
let misses = 0;
let lost = false;
let progress = null;
let suspended = false;     // 심문실·컷신 중에는 음악을 건드리지 않는다

export const isLost = () => lost;
export function suspend(v) { suspended = v; }

/** 낮 수사 중 지금 마음에 맞는 곡 */
export function dayBgm() {
  if (!suspended && !hear(store.state?.beat)) bgm(lost ? 'maze' : 'office');
}

/** 상태가 바뀔 때마다: 증거·증언이 늘었으면 실마리를 찾은 것 */
export function onState(s) {
  const p = s.clues.length + s.testimonies.length;
  if (progress !== null && p > progress) {
    misses = 0;
    if (lost) {
      lost = false;
      toast(tr('mood.lead'), 'clue');
      dayBgm();
    }
  }
  progress = p;
}

/** 헛걸음 한 번 */
export function miss() {
  if (lost || suspended) return;
  misses += 1;
  if (misses >= LIMIT) {
    lost = true;
    sfx.blip?.();
    toast(tr('mood.maze'));
    dayBgm();
  }
}
