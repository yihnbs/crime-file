// 서버 API와 공유 상태. 상태가 바뀌면 'state' 이벤트를 쏜다.
export const bus = new EventTarget();
export const store = { sid: null, state: null, busy: false, seen: new Set() };   // seen: 이미 조사한 물건

export function setState(s) {
  if (!s) return;
  store.state = s;
  bus.dispatchEvent(new CustomEvent('state', { detail: s }));
}

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : detail?.message || '서버 오류');
    this.status = status;
    this.code = detail?.error;
  }
}

async function post(path, body = {}) {
  const r = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sid: store.sid, ...body }),
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new ApiError(r.status, j.detail);
  setState(j.state);
  return j;
}

export const api = {
  async newGame() {
    const j = await post('/api/new');
    store.sid = j.sid;
    return j;
  },
  resume(sid, state) { store.sid = sid; setState(state); },
  async investigate(object) { const r = await post('/api/investigate', { object }); store.seen.add(object); return r; },
  talk: (npc, opts = {}) => post('/api/talk', { npc, ...opts }),
  search: (query) => post('/api/search', { query }),
  openDoc: (doc) => post('/api/open_doc', { doc }),
  warrant: (doc) => post('/api/warrant', { doc }),
  extra: (npc, opts = {}) => post('/api/extra', { npc, ...opts }),
  interrogate: (npc) => post('/api/interrogate', { npc }),
  interrogateEnd: () => post('/api/interrogate/end'),
  async glossary() {
    const r = await fetch('/api/glossary');
    return (await r.json()).terms;
  },
  async scene(name) {
    const r = await fetch(`/api/scene/${name}`);
    return (await r.json()).lines;
  },
};
