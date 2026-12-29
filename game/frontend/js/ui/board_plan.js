// 추리 보드의 규칙: 어떤 카드가 있고, 무엇끼리 저절로 이어지고, 어디에 꽂히나. 화면은 모른다 (그리기는 board_art.js, 조작은 notebook.js).
// 단위는 도트 한 칸(화면 640×360 기준). 카드 이름표(key): p:인물, c:증거, t:증언
import { re, tr } from '../i18n.js';
export const WORLD = [1248, 640];            // 판 전체. 가까이 보면 절반(624×320)이 보이고, 멀리 보면 다 보인다. 자리가 모자라면 아래로 늘어난다 (notebook.js grow)
const NEAR = [312, 160, 936, 480];           // 처음 보이는 자리. 카드는 되도록 여기부터 채운다
const GAP = 8; const PIN_ROOM = 5;           // 카드 사이, 압정이 튀어나올 자리

// 피해자와 용의자 네 명. at: 사진의 가운데, re: 글에서 이 사람을 부르는 말
const CAST = [
  { id: 'jaekyung', name: tr('name.jaekyung'), role: tr('role.jaekyung'), big: true, at: [624, 316], re: re('re.jaekyung') },
  { id: 'boss', name: tr('name.boss'), role: tr('role.boss'), at: [438, 212], re: re('re.boss') },
  { id: 'sua', name: tr('name.sua'), role: tr('role.sua'), at: [810, 212], re: re('re.sua') },
  { id: 'jiho', name: tr('name.jiho'), role: tr('role.jiho'), at: [438, 424], re: re('re.jiho') },
  { id: 'sunja', name: tr('name.sunja'), role: tr('role.sunja'), at: [810, 424], re: re('re.sunja') },
];

const isBroken = (s, t) => !!(t.lie_id && (s.npc[t.npc] || s.extras?.[t.npc])?.contradicted?.includes(t.lie_id));

/** 사람 목록. 조연은 증언을 했거나 증거에 이름이 나온 뒤에만 */
function people(s) {
  const text = s.clues.map((c) => `${c.name} ${c.text}`).join('\n');
  const extras = Object.entries(s.extras || {}).filter(([id, x]) => s.testimonies.some((t) => t.npc === id) || text.includes(x.name));
  return [...CAST, ...extras.map(([id, x]) => ({ id, name: x.name, role: (x.role || '').replace(/\s*\(.*\)$/, ''), small: true, re: { test: (v) => v.includes(x.name) } }))];
}
export const nameOf = (s, id) => CAST.find((p) => p.id === id)?.name ?? s.extras?.[id]?.name ?? id;

// 종이 모양. 이름의 흔한 낱말로만 고르고, 아무것도 안 맞으면 현장 사진(조사한 물건)이나 서류
const KIND = [['slip', re('re.slip')], ['memo', re('re.memo')], ['print', re('re.print')]];
const SIZE = { slip: [70, 84], memo: [84, 66], print: [92, 66], photo: [84, 76], file: [84, 72], say: [104, 72] };

/** 지금 상태에서 꽂힐 카드 전부. spotOf(증거) → 조사한 물건 이름 또는 undefined */
export function cardsOf(s, spotOf) {
  const out = people(s).map((p) => ({ key: `p:${p.id}`, type: 'person', kind: 'face', id: p.id, name: p.name, sub: p.role, text: '', big: p.big, small: p.small, at: p.at, size: p.big ? [82, 104] : p.small ? [66, 80] : [70, 90] }));
  for (const t of s.testimonies) out.push({ key: `t:${t.id}`, type: 'say', kind: 'say', id: t.id, npc: t.npc, lie: t.lie_id, name: nameOf(s, t.npc), text: t.text, broken: isBroken(s, t), size: SIZE.say });
  for (const c of s.clues) { const kind = KIND.find(([, re]) => re.test(c.name))?.[0] ?? (spotOf(c.id) ? 'photo' : 'file'); out.push({ key: `c:${c.id}`, type: 'clue', kind, id: c.id, name: c.name, text: c.text, spot: spotOf(c.id), size: SIZE[kind] }); }
  return out;
}

/** 이미 드러난 사실로만 저절로 이어지는 실 [카드, 카드]. 증언 - 말한 사람, 증거 - 글에 나온 사람. 피해자는 다른 이름이 없을 때만 (거의 다 나오니까) */
export function linksOf(s, cards) {
  const who = people(s); const out = [];
  for (const c of cards) {
    if (c.type === 'say') out.push([c.key, `p:${c.npc}`]);
    if (c.type !== 'clue') continue;
    const hit = who.filter((p) => p.re.test(`${c.name} ${c.text}`)); const rest = hit.filter((p) => !p.big);
    for (const p of rest.length ? rest : hit) out.push([c.key, `p:${p.id}`]);
  }
  return out;
}

/** 카드가 있고 싶어 하는 자리(가운데): 이어진 사람들의 한가운데. 아무도 없으면 피해자 곁 */
export function wish(card, links, at) {
  if (card.at) return card.at;
  const near = links.filter(([a]) => a === card.key).map(([, b]) => at[b]).filter(Boolean);
  if (!near.length) return card.type === 'person' ? [624, 470] : [624, 316];
  return [0, 1].map((i) => near.reduce((n, p) => n + p[i], 0) / near.length);
}

/** 원하는 가운데 자리에서 가장 가까운 빈자리의 왼쪽 위 [x, y]. boxes = 이미 꽂힌 카드 [x, y, w, h]. 절대 겹치지 않는다. 자리가 없으면 null */
export function fit(boxes, [cx, cy], [w, h], step = 4) {
  let best = null; let low = Infinity;
  const free = (x, y) => boxes.every(([bx, by, bw, bh]) => x + w + GAP <= bx || bx + bw + GAP <= x || y + h + GAP + PIN_ROOM <= by || by + bh + GAP + PIN_ROOM <= y);
  const cost = (x, y) => {
    const out = Math.max(0, NEAR[0] - x, x + w - NEAR[2]) + Math.max(0, NEAR[1] - y, y + h - NEAR[3]);
    return Math.hypot(x + w / 2 - cx, (y + h / 2 - cy) * 1.25) + out * 0.8;
  };
  for (let y = 12; y <= WORLD[1] - h - 8; y += step) for (let x = 8; x <= WORLD[0] - w - 8; x += step) { const c = cost(x, y); if (c < low && free(x, y)) { low = c; best = [x, y]; } }
  return best;
}

/** dir 쪽으로 가장 가까운 카드. list: [{key, x, y}] 가운데 좌표 */
export function toward(list, from, [dx, dy]) {
  let best = null; let low = Infinity;
  for (const c of list) {
    if (c.key === from.key) continue;
    const ax = c.x - from.x; const ay = c.y - from.y; const along = ax * dx + ay * dy; const side = Math.abs(ax * dy) + Math.abs(ay * dx);
    if (along < 6 || side > along * 2.6) continue; const d = along + side * 1.8; if (d < low) { low = d; best = c; }
  }
  return best;
}
