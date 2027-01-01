// 서버 API와 공유 상태. 상태가 바뀌면 'state' 이벤트를 쏜다.
import { SPEAK, tr } from './i18n.js';
export const bus = new EventTarget();
export const store = { sid: null, state: null, busy: false, seen: new Set() };   // seen: 이미 조사한 물건

/** AI 가 지금 대답하고 있나 (backend/app/llm.py 의 Health). 바뀌면 'ai' 이벤트. 물어보기만 하고 AI 를 부르지는 않는다 */
export const ai = { state: 'ready', model: null, why: null };
export function setAi(a) { if (!a) return; Object.assign(ai, a); bus.dispatchEvent(new CustomEvent('ai', { detail: ai })); }
export const askAi = () => fetch('/api/ai', { headers: SPEAK }).then((r) => (r.ok ? r.json() : null)).then(setAi).catch(() => {});

export function setState(s) {
  if (!s) return;
  store.state = s;
  bus.dispatchEvent(new CustomEvent('state', { detail: s }));
}

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : detail?.message || tr('net.error'));
    this.status = status;
    this.code = detail?.error;
  }
}

const LOST = tr('net.lost');
/** fetch 와 같다. 서버에 닿지 못하면 브라우저의 영어 오류 대신 우리말 ApiError(status 0)를 던진다 */
export async function reach(path, init) { try { return await fetch(path, { headers: SPEAK, ...init }); } catch { throw new ApiError(0, LOST); } }
/** 꼭 되어야 하는 부름 (새 판, 대본, 심문의 시작과 끝): 서버가 끊겨 있으면 알리고 돌아올 때까지 다시 해 본다. 서버가 안 된다고 답한 것은 그대로 던진다 */
export async function insist(call) {
  for (;;) {
    try { return await call(); } catch (e) { if (e.status !== 0) throw e; bus.dispatchEvent(new CustomEvent('offline')); await new Promise((r) => { setTimeout(r, 2500); }); }
  }
}

async function post(path, body = {}) {
  const r = await reach(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...SPEAK },
    body: JSON.stringify({ sid: store.sid, ...body }),
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new ApiError(r.status, j.detail);
  setState(j.state); setAi(j.ai);
  return j;
}

export const api = {
  async newGame(which = 'ipo') {
    const j = await insist(() => post('/api/new', { case: which }));
    store.sid = j.sid;
    return j;
  },
  resume(sid, state) { store.sid = sid; setState(state); },
  async investigate(object) { const r = await post('/api/investigate', { object }); store.seen.add(object); return r; },
  talk: (npc, opts = {}) => post('/api/talk', { npc, ...opts }),
  move: (npc, near) => post('/api/move', { npc, near }), takeMove: () => post('/api/move/take'),      // 대화 뒤에 인물이 스스로 하는 일 (js/visit.js)
  search: (query) => post('/api/search', { query }),
  openDoc: (doc) => post('/api/open_doc', { doc }),
  warrant: (doc) => post('/api/warrant', { doc }),
  extra: (npc, opts = {}) => post('/api/extra', { npc, ...opts }),
  interrogate: (npc) => insist(() => post('/api/interrogate', { npc })),
  // 2일차부터 (js/days.js). at 을 같이 보내서 끊겼다가 두 번 가도 한 번만 넘어간다
  next: (at = null, met = null) => insist(() => post('/api/next', { at, met })),      // met: 말을 건 사람
  beat: () => insist(() => post('/api/beat')),
  answer: (at, pick) => insist(() => post('/api/answer', { at, pick })),
  endDay: () => insist(() => post('/api/end_day')),                 // 1일차에 경찰서로 돌아간다
  hint: () => post('/api/hint'),                                   // 막힌 자리에서 「힌트를 본다」를 골랐을 때만
  nudge: () => post('/api/nudge'),                                 // 오래 헤맸을 때 한 줄 (js/nudge.js)
  remark: () => post('/api/remark'),                               // 하루 끝 화면의 형사 한마디. 하루에 한 번만 지어진다
  close: () => post('/api/close'),                                 // 하루 마감 화면이 떠 있는 동안 인물끼리 이야기한다. 무슨 말을 했는지는 안 온다
  lookback: () => post('/api/lookback'),                           // 결말 뒤의 되돌아보기 (js/ui/lookback.js)
  quiz: (scene, at, pick) => insist(() => post('/api/quiz', { scene, at, pick })),      // 전화 대본 속의 물음. at = 대본의 몇 번째 줄
  back: (to) => insist(() => post('/api/back', { to })),             // 생명칸이 다 꺼진 뒤 (js/ui/lives.js)
  rewind: () => insist(() => post('/api/rewind')),                 // 나쁜 결말 뒤에 마지막 밤의 처음으로
  final: (what) => insist(() => post('/api/final', what)),
  interrogateEnd: () => insist(() => post('/api/interrogate/end')),
  async glossary() {
    const r = await reach('/api/glossary');
    return (await r.json()).terms;
  },
  async scene(name) {
    return insist(async () => (await (await reach(`/api/scene/${name}`)).json()).lines);
  },
};
