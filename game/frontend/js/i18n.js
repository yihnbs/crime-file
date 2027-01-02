// 언어. 화면의 글자는 전부 lang/<언어>.json 에 있고, 여기서는 이름표(key)로 찾는다: 고른 언어 → 영어 → 한국어(원본).
// 언어를 더하려면 lang/<언어>.json 과 아래 표의 한 줄, 서버의 content/lang/<언어>/ 만 있으면 된다. 없는 글자는 영어로 나온다.
import { settings } from './settings.js';
import { TOUCH } from './touch.js';

// name: 목록에 보일 이름 · html: <html lang> · stretch: 같은 말이 한국어의 몇 배 길이인가 (글자 찍는 속도와 자르는 길이에 쓴다)
// 글씨체는 전부 도트. font 읽는 글 · small 작은 글과 굵은 외침. 글꼴 파일은 css/kit.css 의 @font-face 에 적는다
const GALMURI = { font: 'Galmuri14', small: 'Galmuri11' };
export const LANGS = [
  { id: 'ko', name: '한국어', html: 'ko', stretch: 1, ...GALMURI },
  { id: 'en', name: 'English', html: 'en', stretch: 2, ...GALMURI },
];
export const LANG = LANGS.find((l) => l.id === settings.get('lang')) ?? LANGS[0];
const read = async (id) => { const r = await fetch(new URL(`../lang/${id}.json`, import.meta.url)); if (!r.ok) throw new Error(`${id} ${r.status}`); return r.json(); };
const books = await Promise.all((LANG.id === 'ko' ? ['ko'] : [...new Set([LANG.id, 'en', 'ko'])]).map((id) => read(id).catch((e) => { console.warn('언어 파일을 못 읽었다', e); return {}; })));

/** 받침이 있으면 앞의 것, 없으면 뒤의 것: '{0:과/와}' */
const josa = (word, a, b) => { const c = word.charCodeAt(word.length - 1) - 0xac00; return word + (c >= 0 && c < 11172 && c % 28 ? a : b); };
/** 손가락으로 쓰는 기기에서는 '이름표@touch' 가 있으면 그것을 먼저 쓴다 (자판 이야기를 손가락 이야기로 바꾼 글) */
const find = (key) => books.find((b) => b[key] !== undefined)?.[key];
/** 이름표에 맞는 글. 글 속의 {0} {1} 자리에 args 가 들어간다. {0:과/와} 는 받침에 따라, 숫자면 {0:one/many} 하나냐 여럿이냐에 따라 갈린다 */
export function tr(key, ...args) {
  const s = (TOUCH ? find(`${key}@touch`) : undefined) ?? find(key) ?? key;
  return args.length ? s.replace(/\{(\d)(?::([^/}]*)\/([^}]*))?\}/g, (_, i, a, b) => { const v = args[i]; return a === undefined ? v : typeof v === 'number' ? (v === 1 ? a : b) : josa(String(v), a, b); }) : s;
}
/** 글에서 낱말을 알아보는 규칙(정규식). 언어마다 다르다 */
export const re = (key) => new RegExp(tr(key), 'i');
/** 알림에 넣을 만큼만 자른다 */
export const cut = (text) => text.slice(0, 22 * LANG.stretch);
/** 서버에 보내는 모든 부름에 붙인다. 서버도 이 언어로 답한다 */
export const SPEAK = { 'X-Lang': LANG.id };

const AGAIN = 'whiteout.again';
/** 언어를 바꾼다. 화면을 새로 여는 게 제일 깨끗하다: 서버의 글과 그림 속 글자까지 한꺼번에 바뀐다. 「시작하려면…」 은 다시 묻지 않는다 */
export function speak(id) { if (id === LANG.id) return; settings.set('lang', id); try { sessionStorage.setItem(AGAIN, '1'); } catch { /* 못 적으면 한 번 더 물을 뿐이다 */ } location.reload(); }
/** 방금 언어를 바꿔서 새로 열렸나 */
export const swapped = (() => { try { const v = sessionStorage.getItem(AGAIN); sessionStorage.removeItem(AGAIN); return !!v; } catch { return false; } })();

// 글씨체와 index.html 의 글자
const root = document.documentElement; root.lang = LANG.html;
root.style.setProperty('--font', `${LANG.font}, Pretendard, sans-serif`); root.style.setProperty('--font-title', `${LANG.font}, sans-serif`); root.style.setProperty('--font-small', `${LANG.small}, Pretendard, sans-serif`);
{ // <!--t:이름표--> 는 글자로, <!--h:이름표--> 는 꾸밈이 든 글로 바뀐다. data-t="aria-label:이름표;title:이름표" 는 속성
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_COMMENT); const marks = []; while (walk.nextNode()) marks.push(walk.currentNode);
  for (const c of marks) { const [, kind, key] = c.data.match(/^([th]):(\S+)$/) ?? []; if (kind === 't') c.replaceWith(tr(key)); else if (kind) c.replaceWith(document.createRange().createContextualFragment(tr(key))); }
  for (const e of document.querySelectorAll('[data-t]')) for (const pair of e.dataset.t.split(';')) { const [name, key] = pair.split(':'); e.setAttribute(name, tr(key)); }
}
