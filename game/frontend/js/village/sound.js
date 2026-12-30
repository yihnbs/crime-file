// 「수상한 마을」의 음악과 비. 지금이 언제인지(토막)로만 고른다. 누구와 있는지, 어디를 보는지로 바꾸면 소리가 답을 알려 준다.
import { bgm, sfx } from '../audio.js';

// 첫날은 밝고 포근하다. 둘째 날은 조금 비고, 으스스한 것은 밤과 셋째 날부터.
const TIMES = [
  [/^v1_(floor|bell|close)|^v2_door|^v3_confess/, 'village_night'], [/^v1_dinner/, 'village_feast'], [/^v4_table/, 'village_table'],
  [/^v4_/, 'village_pick'], [/^v_(end|fin)_/, 'village_end'], [/^v1_/, 'village_first'], [/^v2_/, 'village_day'], [/^v3_/, 'village_late'],
];
const DRY = /^v1_(stop|wake|walk|sot|cat|bus|door|room|dinner)|^v_/;            // 첫날 밤에 비가 오기 시작해서 월요일에 그친다

/** 이 토막의 음악과 비를 튼다. 이미 나는 것은 그대로 이어진다. 마을 토막이 아니면 false */
export function hear(b) {
  const tune = TIMES.find(([at]) => at.test(b?.id ?? ''))?.[1]; if (!tune) return false;
  bgm(tune); const out = !!(b.place || b.places); sfx.rain(DRY.test(b.id) ? 0 : out ? 1 : 1.8, !out); return true;
}
