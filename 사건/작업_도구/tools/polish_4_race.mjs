// 두 사람이 동시에 / 차례로 태오에게 물었을 때 증언이 제 수첩에 남는지 (내 서버 8752)
const U = 'http://127.0.0.1:8752'; const post = async (p, b = {}) => (await fetch(U + p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) })).json();
const one = async (sid) => (await post('/api/talk', { sid, npc: 'boss', choice: 'last_night' })).state?.testimonies?.length ?? -1;
let lost = 0; let lostSeq = 0; const N = 30;
for (let i = 0; i < N; i++) { const s = await Promise.all([post('/api/new'), post('/api/new'), post('/api/new')]); lost += (await Promise.all(s.map((x) => one(x.sid)))).filter((n) => n !== 1).length; }
for (let i = 0; i < N; i++) { const s = await post('/api/new'); if (await one(s.sid) !== 1) lostSeq++; }
console.log(`동시에 셋: ${N * 3}번 중 증언 빠짐 ${lost} | 한 명씩: ${N}번 중 빠짐 ${lostSeq}`);
