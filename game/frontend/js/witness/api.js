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
  look: async (spot) => { const r = await post('look', { spot }); store.seen.add(spot); return r; },
  talk: (npc, ask) => post('talk', { npc, ...ask }),
  recall: (text, proof) => post('recall', { text, proof }),
  questions: () => get(`questions?sid=${encodeURIComponent(store.sid)}`),
  finish: (body) => post('finish', body),
  scene: (name) => insist(async () => (await get(`scene/${name}`)).lines),
};
