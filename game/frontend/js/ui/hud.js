// 위쪽 표시. 행동력은 전구다: 하나 쓰면 그 전구가 지직거리다 나간다
import { tr } from '../i18n.js';
import { sfx } from '../audio.js';
import { ico } from './kit.js';

const FULL = 6; const ap = document.querySelector('.hud-left .ap'); const search = document.querySelector('.hud-left .search'); let had = null;
export function showHud(s) {
  search.innerHTML = `${ico('mag')}${tr('hud.search', s.searches_left)}`;
  if (s.ap === had) return; const from = had !== null && s.ap < had ? had : s.ap; had = s.ap;
  ap.innerHTML = `<span>${tr('hud.ap')}</span>${Array.from({ length: Math.max(FULL, s.ap) }, (_, i) => ico(i < s.ap ? 'bulb' : i < from ? 'dead gone' : 'dead')).join('')}`;
  if (from > s.ap) sfx.fizz();
}
