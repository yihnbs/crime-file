// 「기억을 잃은 목격자」 서버 API (backend/app/witness.py). 상태는 store.state 를 같이 쓰되, 바뀌면 'witness' 이벤트를 쏜다
import { SPEAK } from '../i18n.js';
import { ApiError, bus, insist, reach, setAi, store } from '../api.js';

function put(s) { store.state = s; store.sid = s.sid; bus.dispatchEvent(new CustomEvent('witness', { detail: s })); }
async function read(r) { const j = await r.json().catch(() => ({})); if (!r.ok) throw new ApiError(r.status, j.detail); return j; }
async function post(path, body = {}) {
  const j = await read(await reach(`/api/w/${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json', ...SPEAK }, body: JSON.stringify({ sid: store.sid, ...body }) }));
  put(j.state); setAi(j.ai); return j;
}
const get = async (path) => read(await reach(`/api/w/${path}`));

export const witness = {
  newGame: () => insist(() => post('new')),
  resume: put,
  look: async (spot, fit = false) => { const r = await post('look', { spot, fit }); store.seen.add(spot); return r; },
  corridor: () => post('corridor'), rookie: () => post('rookie'), rooftop: (spot) => post('roof', { spot }),
  talk: (npc, ask) => post('talk', { npc, ...ask }),
  move: async (npc, near) => read(await reach('/api/w/move', { method: 'POST', headers: { 'Content-Type': 'application/json', ...SPEAK }, body: JSON.stringify({ sid: store.sid, npc, near }) })), takeMove: () => post('move/take'),      // 대화 뒤에 인물이 스스로 하는 일 (js/visit.js)
  recall: (text, proof, piece) => post('recall', { text, proof, piece }),
  questions: () => get(`questions?sid=${encodeURIComponent(store.sid)}`),
  /** 「눈을 감는다」: n장에서 다음 장으로. 두 번 눌러도 한 번만 넘어간다 */
  next: (n) => insist(() => post('next', { n })),
  /** 2장의 끝: 눈을 감은 사이. 장은 아직 안 넘어간다 */
  close: () => insist(() => post('close')),
  /** 결말 뒤의 되돌아보기 (js/ui/lookback.js) */
  lookback: async () => read(await reach('/api/w/lookback', { method: 'POST', headers: { 'Content-Type': 'application/json', ...SPEAK }, body: JSON.stringify({ sid: store.sid }) })),
  /** 막힌 자리에서 「힌트를 본다」를 골랐을 때만. 판은 안 바뀐다 */
  hint: async () => read(await reach('/api/w/hint', { method: 'POST', headers: { 'Content-Type': 'application/json', ...SPEAK }, body: JSON.stringify({ sid: store.sid }) })),
  nudge: async () => read(await reach('/api/w/nudge', { method: 'POST', headers: { 'Content-Type': 'application/json', ...SPEAK }, body: JSON.stringify({ sid: store.sid }) })),
  finish: (body) => post('finish', body),
  scene: (name) => insist(async () => (await get(`scene/${name}${store.sid && store.state?.case === 'witness' ? `?sid=${encodeURIComponent(store.sid)}` : ''}`)).lines),
  /** 형사가 따져 물은 데 대한 대답: stand 그대로다 · fix 고쳐 말한다 · silent 입을 다문다 */
  settle: (how) => post('settle', { how }),
  /** 형사 혼자 하는 수사. 뒤에서 도는 동안 나는 계속 돌아다니므로 상태는 형사 것만 바꾼다. 안 되면 다음에 또 부르면 된다 */
  async investigate() {
    const sid = store.sid; const j = await read(await reach('/api/w/detective', { method: 'POST', headers: { 'Content-Type': 'application/json', ...SPEAK }, body: JSON.stringify({ sid }) }));
    if (store.sid !== sid || !store.state) return null; const was = store.state.detective; store.state.detective = j.detective; setAi(j.ai); return { was, now: j.detective };
  },
};
