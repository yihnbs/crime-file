// 화면에 이름을 적을 때 보는 곳: 누구이고, 무슨 일을 하고, 얘기해 본 적이 있나.
import { tr } from './i18n.js';
import { store } from './api.js';

export const NPCS = {
  // again: 방금 하던 대화를 다시 이어 갈 때 하는 말
  sua: { name: tr('name.sua'), role: tr('role.sua'), again: tr('again.sua') },
  boss: { name: tr('name.boss'), role: tr('role.boss'), again: tr('again.boss') },
  sunja: { name: tr('name.sunja'), role: tr('role.sunja'), again: tr('again.sunja') },
};
const EXTRAS = { jiho: { name: tr('name.jiho'), role: tr('role.jiho') }, guard: { name: tr('name.guard'), role: tr('role.guard') }, owner: { name: tr('name.owner'), role: tr('role.owner') }, kim: { name: tr('name.kim'), role: tr('role.kim') } };

/** 이 사람의 {name, role, met}. 얘기해 본 적 없으면 아직 이름을 모른다 */
export function who(id) {
  const s = store.state; const p = s?.people?.[id] ?? s?.folk?.[id] ?? NPCS[id] ?? EXTRAS[id]; if (!p) return null;
  return { name: p.name, role: p.role.replace(/\s*\(.*\)$/, ''), met: p.met ?? !!s?.met?.includes(id), call: !!p.call || !!s?.calls?.includes(id) };
}
/** 말 걸기 안내 글 */
export function talkLabel(id) { const p = who(id); return !p ? tr('talk.any') : p.met ? tr('talk.with', p.name) : tr('talk.to', p.role); }
