// 며칠째인지. 세 사건 모두 금요일에 시작해서 일요일에 끝난다
import { tr } from '../i18n.js';

const CHAPTER = [1, 1, 2, 3];      // 목격자는 장이 넷이다. 깨어난 장과 병문안 장이 같은 날이다
export const dayNo = (s) => (s.case === 'witness' ? CHAPTER[(s.chapter ?? 1) - 1] ?? 3 : s.day ?? 1);
/** 위쪽 표시: 2일차 · 토요일 */
export const dayLine = (s) => tr('hud.day', dayNo(s), tr(`hud.week.${Math.min(dayNo(s), 3)}`));
