// 플레이어가 바꿀 수 있는 값은 모두 여기서 읽는다. 브라우저에 저장돼서 새로고침해도 남는다.
// 환경설정 화면(js/ui/options.js)은 settings.set(이름, 값) 만 부르고, 쓰는 쪽은 on() 으로 바뀐 순간을 안다.
const KEY = 'whiteout.settings';
const DEFAULTS = {
  lang: 'ko',      // 언어. 첫 화면의 LANGUAGE 쪽지에서 고른다 (js/i18n.js)
  volume: 1,       // 전체 음량 0~1
  bgm: 1,          // 배경음 음량 0~1 (0 = 끔)
  sfx: 1,          // 효과음 음량 0~1
  voice: 1,        // 말소리(글자가 찍힐 때 나는 소리) 음량 0~1
  quiet: true,     // 다른 창이나 탭을 보는 동안 소리를 끈다
  textSpeed: 1,    // 글자 속도 배율 (2 = 두 배 빠르게, 50 이상 = 한 번에 다 나온다)
  textSize: 'mid', // 글자 크기 'small' | 'mid' | 'big' (창이 작으면 저절로 한 단계 크게 보인다. js/ui/options.js)
  nudge: true,     // 오래 헤매면 선배의 문자나 혼잣말이 온다 (js/nudge.js)
  shake: 1,        // 화면 흔들림 세기 0~1 (0 = 끔)
  map: '3d',       // 걸어 다니는 장소 '3d' | '2d' (주소에 ?map= 이 있으면 그쪽이 먼저)
};

let values = { ...DEFAULTS };
try { values = { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; } catch { /* 저장소를 못 쓰면 기본값 */ }
if (!['small', 'mid', 'big'].includes(values.textSize)) values.textSize = DEFAULTS.textSize;      // 예전 값 'auto'
const listeners = {};

export const settings = {
  DEFAULTS,
  get: (name) => values[name],
  set(name, value) {
    if (values[name] === value) return;
    values[name] = value;
    try { localStorage.setItem(KEY, JSON.stringify(values)); } catch { /* 저장 못 해도 이번 판에는 적용된다 */ }
    (listeners[name] || []).forEach((fn) => fn(value));
  },
  on(name, fn) { (listeners[name] ||= []).push(fn); },
  /** 전부 처음 값으로. 언어는 그대로 둔다: 갑자기 못 읽는 글이 되면 안 된다 */
  reset() { for (const [name, value] of Object.entries(DEFAULTS)) if (name !== 'lang') settings.set(name, value); },
};
