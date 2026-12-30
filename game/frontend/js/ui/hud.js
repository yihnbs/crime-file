// 위쪽 표시: 날짜, 남은 검색, 돌아가는 단추. 생명칸은 js/ui/lives.js 가 그린다
import { tr } from '../i18n.js';
import { ico } from './kit.js';

const day = document.querySelector('.hud-left .date'); const back = document.querySelector('[data-back]'); const search = document.querySelector('.hud-left .search');
export const leaveWord = (s) => tr(s.case === 'village' ? 'village.next' : 'day.back');
export function showHud(s) {
  document.querySelector('#hud .hud-right').prepend(document.getElementById('agents'));
  search.innerHTML = `${ico('mag')}${tr('hud.search', s.searches_left)}`;
  const village = s.case === 'village'; document.body.classList.toggle('village', village);      // 생명칸도 검색도 없는 사건 (css/village.css)
  day.textContent = village ? tr(`village.day.${s.day}`) : `D-${4 - (s.day ?? 1)}`; back.classList.toggle('hidden', !s.leave); back.textContent = leaveWord(s);      // 다 했는지는 화면도 모른다. 눌러 보면 서버가 정한다
}
