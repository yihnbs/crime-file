// 도트 UI 공통 부품의 움직이는 쪽. 모양은 css/kit.css.
//  · 아이콘: 아래 글자 그림을 도트로 찍어 CSS 변수로 넘긴다 → <i class="ico lock"></i> 라고만 쓰면 된다
//  · 고르기: 방향키로 단추 사이를 옮겨 다니고, 고른 것 앞에 ▶ 가 선다. 화면마다 menu() 로 등록한다
//  · 단추 소리: .btn 은 누를 때 '딸', 뗄 때 '깍'. 단추마다 따로 소리를 부르지 않는다
//  · 도트 글씨: 큰 외침 글씨를 진짜 도트로 (letters)
import { LANG } from '../i18n.js';
import { sfx } from '../audio.js';
import { TOUCH } from '../touch.js';

// ------------------------------------------------------------------ 아이콘
const INK = { G: '#6fe0a0', '#': '#141a33', k: '#04060f', i: '#f1ede2', w: '#fffdf6', s: '#cfc7b4', g: '#a89f8d', b: '#8ea8e2', B: '#cfd6e8', d: '#7d8cb8', n: '#22315f', e: '#2a3a70', y: '#ffe9a8', o: '#d9a45e', r: '#ff4d55', m: '#a8263f', p: '#ffd9d4' };
const LINE = { ...INK, '#': '#a3b8ea', w: '#0a0f24', i: '#cfd6e8' };      // 단추 앞의 선 그림: 어두운 바탕에 하늘빛 선
const THIN = new Set(['t-log', 't-record', 't-mail', 't-notice', 't-chat', 't-news', 't-hr', 't-web', 't-file', 'pen', 'lens', 'show', 'tell', 'book', 'screen', 'quill', 'spot', 'next', 'disk']);
const ART = {
  't-log': ['..######..', '.#wwwwww#.', '#www#wwww#', '#www#wwww#', '#www####w#', '#wwwwwwww#', '.#wwwwww#.', '..######..'],                              // 시각이 찍힌 기록: 시계
  't-record': ['##########', '#w#wwwwww#', '##########', '#w#wwwwww#', '##########', '#w#wwwwww#', '##########'],                                         // 조회 결과: 표
  't-mail': ['##########', '##wwwwww##', '#w#wwww#w#', '#ww#ww#ww#', '#www##www#', '#wwwwwwww#', '##########'],
  't-notice': ['....##....', '....##....', '##########', '#wwwwwwww#', '#w######w#', '#wwwwwwww#', '#w####www#', '##########'],                              // 압정으로 붙인 공지
  't-chat': ['########..', '#wwwwww#..', '#w#w#ww#..', '#wwwwww###', '###w####w#', '..##wwwww#', '...####w##', '.......##.'],
  't-news': ['##########', '#w######w#', '#wwwwwwww#', '#w###w##w#', '#w###w##w#', '#w###wwww#', '#wwwww##w#', '##########'],
  't-hr': ['##########', '#www##www#', '#ww####ww#', '#www##www#', '#w######w#', '#w######w#', '##########'],                                              // 얼굴이 붙은 인사 기록
  't-web': ['..######..', '.#ww#w#w#.', '#www#ww#w#', '##########', '#www#ww#w#', '.#ww#w#w#.', '..######..'],
  't-file': ['####......', '#www#####.', '#wwwwwwww#', '#wwwwwwww#', '#wwwwwwww#', '#wwwwwwww#', '##########'],
  bulb: ['..yyyyy..', '.yywwyyy.', 'yywyyyyyo', 'yywyyyyyo', 'yyyyyyyoo', '.yyyyyoo.', '..yyyoo..', '..BBBBd..', '...ddd...', '...BBd...'],                           // 켜진 행동력
  dead: ['..ddddd..', '.d.....d.', 'd.......d', 'd.......d', 'd.......d', '.d.....d.', '..d...d..', '..nnnnn..', '...nnn...', '...nnn...'],                           // 꺼진 행동력
  mag: ['..BBBB....', '.B....B...', 'B..ww..B..', 'B.w....B..', 'B......B..', 'B......B..', '.B....B...', '..BBBBdd..', '.......ddd', '........dd'],
  lens: ['..####....', '.#....#...', '#......#..', '#......#..', '#......#..', '#......#..', '.#....#...', '..####dd..', '.......ddd', '........dd'],
  pen: ['.......##.', '......#oo#', '.....#oyo#', '....#oyo#.', '...#oyo#..', '..#oyo#...', '.#iyo#....', '.#ii#.....', '#k##......', '##........'],
  show: ['##########', '#wwwwwwww#', '#wnnnnnnw#', '#wnnybnnw#', '#wnybbnnw#', '#wnnnnnnw#', '#wwwwwwww#', '#wwwwwwww#', '##########'],                // 증거 사진
  tell: ['.########.', '#wwwwwwww#', '#w#w#w#ww#', '#wwwwwwww#', '#w####www#', '#wwwwwwww#', '.###w####.', '...#w#....', '...##.....'],                // 말풍선
  book: ['.########', '#nnnnnn#w', '#neeeen#w', '#nnnnnn#w', '#nnnnnn#w', '#nnnnnn#w', '#nnnnnn#w', '#######ww', '.########'],
  screen: ['###########', '#nnnnnnnnn#', '#nbbbnnnnn#', '#nnnnnnnnn#', '#nbbbbbnnn#', '#nnnnnnnnn#', '###########', '..#ddddd#..', '.#########.'],
  lock: ['..dddd..', '.d....d.', '.d....d.', 'BBBBBBBB', 'BddddddB', 'BddkkddB', 'BddkkddB', 'BddddddB', 'BBBBBBBB'],
  link: ['.bbbb.....', 'b....b....', 'b..bbbbbb.', 'b..b.b...b', '.bbbbbb..b', '...b....b.', '....bbbb..'],
  file: ['iiiiii..', 'iiiiisi.', 'iiiiisss', 'iddddiii', 'iiiiiiii', 'iddddddi', 'iiiiiiii', 'idddddii', 'iiiiiiii', 'ssssssss'],
  pin: ['.mmmmm.', 'mprrrrm', 'mprrrrm', '.mrrrm.', '.mrrrm.', 'mrrrrrm', '.mmmmm.', '...B...', '...B...', '...d...'],
  phone: ['.GG......G', 'GGG...G..G', 'GGG....G.G', '.GG..G.G.G', '.GGG......', '..GGG.GG..', '...GGGGGG.', '....GGGGG.', '......GG..'],                          // 통화 중: 수화기와 소리
  bang: ['mmmm', 'mrrm', 'mrrm', 'mrrm', 'mrrm', '.mm.', '....', 'mmmm', 'mrrm', 'mmmm'],
  quill: ['#########', '#wwwwwww#', '#w#####w#', '#wwwwwww#', '#w####ww#', '#wwwwwww#', '#w###www#', '#wwwwwww#', '#########'],                          // 받아 적은 증언
  spot: ['..###..', '.#nnn#.', '#nnwnn#', '#nwwwn#', '#nnwnn#', '.#nnn#.', '.#nnn#.', '..#n#..', '...#...'],                                                   // 장소
  next: ['#########', '.#######.', '..#####..', '...###...', '....#....'],
  disk: ['#########.', '#nwwwwwnn#', '#nwwwwwnn#', '#nwwwwwnn#', '#nnnnnnnn#', '#nBBBBBBn#', '#nBddBBBn#', '#nBddBBBn#', '##########'],                    // 저장
  arrow: ['y....', 'yy...', 'yyy..', 'yyyy.', 'yyyo.', 'yyo..', 'yo...'],                                                                                        // 고른 것 앞의 표시
};
/** 글자 그림 → 도트 캔버스 */
export function dots(rows, ink = INK) {
  const c = document.createElement('canvas'); c.width = Math.max(...rows.map((r) => r.length)); c.height = rows.length; const g = c.getContext('2d');
  rows.forEach((r, y) => [...r].forEach((k, x) => { if (ink[k]) { g.fillStyle = ink[k]; g.fillRect(x, y, 1, 1); } })); return c;
}
const style = document.createElement('style');
style.textContent = Object.entries(ART).map(([name, rows]) => { const c = dots(rows, THIN.has(name) ? LINE : INK); return `:root{--art-${name}:url(${c.toDataURL()})}.ico.${name}{--art:var(--art-${name});--iw:${c.width};--ih:${c.height}}`; }).join('\n'); document.head.append(style);
{ // 초상화 뒤의 어둠: 위가 조금 밝은 남색이 도트로 풀린다
  const B = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; const c = document.createElement('canvas'); c.width = 4; c.height = 134; const g = c.getContext('2d');
  for (let y = 0; y < 134; y++) for (let x = 0; x < 4; x++) { const v = (1 - y / 134) * 2 + B[(y & 3) * 4 + x] / 16; g.fillStyle = ['#141d42', '#1b2752', '#263568'][Math.min(2, v | 0)]; g.fillRect(x, y, 1, 1); }
  style.textContent += `\n:root{--backdrop:url(${c.toDataURL()})}`;
}
export const ico = (name) => `<i class="ico ${name}"></i>`;

// ------------------------------------------------------------------ 도트 글씨
/** 글자를 도트로 찍어 테두리와 그림자를 두른 캔버스. k = 글자 도트 하나가 몇 칸인가, lean = 몇 줄마다 한 칸씩 눕히나 */
export async function letters(text, { fill = '#fffdf6', edge = '#ff4d55', shade = '#04060f', k = 4, lean = 4 } = {}) {
  const px = 12; const font = `bold ${px}px ${LANG.small}`;
  await document.fonts.load(font, text); const t = document.createElement('canvas').getContext('2d', { willReadFrequently: true }); t.font = font; const w = Math.ceil(t.measureText(text).width) + 2; const h = px + 3;
  t.canvas.width = w; t.canvas.height = h; t.font = font; t.textBaseline = 'alphabetic'; t.fillText(text, 1, px); const a = t.getImageData(0, 0, w, h).data; const on = (x, y) => a[(y * w + x) * 4 + 3] > 110;
  const c = document.createElement('canvas'); const slip = lean ? Math.floor(h / lean) : 0; const m = 2; c.width = (w + slip) * k + m * 6; c.height = h * k + m * 6; const g = c.getContext('2d');
  const run = (color, dx, dy, grow) => { g.fillStyle = color; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (on(x, y)) { const s = lean ? Math.floor((h - 1 - y) / lean) : 0; g.fillRect((x + s) * k + m * 2 + dx - grow, y * k + m * 2 + dy - grow, k + grow * 2, k + grow * 2); } };
  run(shade, 4, 4, m); run(shade, 0, 0, m + 1); run(edge, 0, 0, m); run(fill, 0, 0, 0); return c;
}

// ------------------------------------------------------------------ 고르기
// menu({ on, items, input, sent, empty, first, view, esc, side })
//   on()     지금 이 화면이 맨 앞인가        items()  고를 수 있는 것들 (지금 눌러도 되는 것만 거른다)
//   input    글 치는 칸 (있으면 늘 여기에 글자가 들어간다. 비어 있을 때만 방향키·Space 가 고르기로 쓰인다)
//            쓰던 글이 있으면 그게 먼저다: 방향키나 스친 마우스가 선택을 가져가지 못하고, Enter 는 언제나 그 글을 보낸다. 다른 단추는 직접 눌러야만 눌린다
//   sent()   벌써 보낸 글 (검색창처럼 보낸 말이 칸에 남는 화면). 칸의 글이 이것과 같으면 쓰던 글로 치지 않는다
//   empty()  빈 칸에서 Enter 를 쳤을 때 대신 비출 것
//   first()  처음에 비출 것 (없으면 글 치는 칸)   view()  길면 훑어 내릴 판
//   side(d, cur)  ← → 를 눌렀을 때 (d = -1 · 1). 처리했으면 true: 값을 바꾸는 줄에서 쓴다 (js/ui/options.js)
//   esc(full)  Esc 를 눌렀을 때. 처리했으면 true. full = 글자가 있나
const CALM = 350;                        // 대사를 넘기던 Space 연타가 단추까지 누르지 않게: 이만큼 손을 뗐다가 눌러야 먹는다
const stage = document.getElementById('stage'); const hand = document.createElement('div'); hand.id = 'hand'; hand.className = 'hidden'; hand.innerHTML = ico('arrow'); stage.append(hand);
const menus = []; let now = null; let cur = null; let calm = false; let tapped = -1e9; let still = null;

export function menu(m) { menus.push(m); return m; }
const list = (m) => m.items().filter((e) => e && !e.disabled && e.getClientRects().length);
/** 표시를 옮긴다 */
export function pick(e, quiet = false) { if (e === cur) return; cur?.classList.remove('cur'); cur = e; cur?.classList.add('cur'); if (cur && !quiet) sfx.tick(); }
const box = (e) => { const r = e.getClientRects()[0] ?? e.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height, cx: r.left + r.width / 2, cy: r.top + r.height / 2 }; };
/** 그 방향의 다음 것. 위아래는 가장 가까운 줄에서 가로로 가까운 것, 옆은 같은 줄에서 다음 것 */
function toward(from, all, [dx, dy]) {
  const a = box(from); const rest = all.filter((e) => e !== from).map((e) => [e, box(e)]);
  if (dx) { const row = rest.filter(([, b]) => Math.abs(b.cy - a.cy) < Math.max(a.h, b.h) / 2 && (b.cx - a.cx) * dx > 0).sort((p, q) => Math.abs(p[1].cx - a.cx) - Math.abs(q[1].cx - a.cx)); return row[0]?.[0] ?? all[all.indexOf(from) + dx]; }
  const over = rest.filter(([, b]) => (b.cy - a.cy) * dy > Math.min(a.h, b.h) / 2); if (!over.length) return null; const line = Math.min(...over.map(([, b]) => Math.abs(b.cy - a.cy)));
  const gap = (b) => Math.max(0, b.x - a.x - a.w, a.x - b.x - b.w) + Math.abs(b.x - a.x) * 0.01; return over.filter(([, b]) => Math.abs(b.cy - a.cy) < line + Math.min(a.h, b.h) / 2).sort((p, q) => gap(p[1]) - gap(q[1]))[0][0];
}
/** 아직 안 보낸 글이 칸에 있나 */
const drafting = () => typing() && !!now.input.value && now.input.value !== now.sent?.();
/** 칸에 쓴 글을 보낸다. 한글을 조립하던 중의 Enter 는 글자가 다 붙은 뒤에 보낸다. 브라우저에 따라 진짜 Enter 가 한 번 더 오기도 해서, 먼저 온 쪽만 보낸다 */
let late = 0;
function send(m) { clearTimeout(late); late = 0; if (m !== now || !m.on()) return; if (m.input.value.trim()) m.input.form.requestSubmit(); else m.blank?.(); }
const typing = () => !!now?.input && !now.input.disabled && now.input.getClientRects().length > 0;
/** 고른 것을 누른다. 눌리는 모습이 보이게 잠깐 내려앉힌다 */
function press(e) { if (e === now.input) return; e.classList.add('down'); setTimeout(() => e.classList.remove('down'), 90); sfx.press(); e.click(); }

/** 글 치는 칸(대화·검색·떠올리기)은 어디서든 키보드 소리가 난다. 한글은 조립 중에 keydown 이 글자를 안 알려 줘서 input 으로 듣는다.
    한 번 눌러도 앞 글자가 끝나고 새 글자가 시작되면서 input 이 두 번 올 수 있어, 바로 붙어 온 것은 한 타로 친다 */
let struck = -99;
addEventListener('input', (e) => {
  if (!e.target.matches?.('input.field') || !e.inputType) return; if (now?.input === e.target) pick(e.target, true); const t = performance.now(); if (t - struck < 14) return; struck = t; sfx.key(e.data === ' ');
}, true);

const ARROW = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
addEventListener('keydown', (e) => {
  const fire = e.code === 'Space' || e.key === 'Enter'; const last = tapped; if (fire) tapped = performance.now();
  if (!now?.on() || e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.isComposing || e.keyCode === 229) {
    if (/Enter/.test(e.code) && typing()) { if (!e.repeat) { const m = now; clearTimeout(late); late = setTimeout(() => send(m), 60); } return; }
    if (e.isComposing) return;
  }
  const text = typing() ? now.input : null; const full = !!text?.value; const draft = drafting(); const stop = () => { e.preventDefault(); e.stopImmediatePropagation(); };
  if (e.key === 'Escape') { if (now.esc?.(full)) stop(); return; }
  const tab = e.key === 'Tab'; const d = ARROW[e.code] ?? (tab ? [e.shiftKey ? -1 : 1, 0] : null);
  if (draft && (d || e.key === 'Enter')) {                                              // 쓰던 글이 먼저다. 왼쪽·오른쪽은 글자 사이를 옮긴다
    if (!tab && d?.[0]) return; stop(); if (e.key === 'Enter' && !e.repeat) send(now); return;
  }
  if (d && (tab || !(full && d[0] && cur === text))) {
    stop(); calm = true; const all = list(now); if (!all.length) return; if (!tab && d[0] && all.includes(cur) && now.side?.(d[0], cur)) return; if (!all.includes(cur)) { pick(all[0]); return; }
    const to = tab ? all[(all.indexOf(cur) + d[0] + all.length) % all.length] : toward(cur, all, d); const v = d[1] && now.view?.();
    if (v && (to ? v.contains(to) : d[1] > 0)) {                                        // 다음 것이 판 밖에 있으면 먼저 훑어 내린다
      const b = v.getBoundingClientRect(); const out = () => { if (!to) return true; const t = box(to); return t.y < b.top - 1 || t.y + t.h > b.bottom + 1; }; const room = d[1] > 0 ? v.scrollHeight - v.clientHeight - v.scrollTop > 1 : v.scrollTop > 1;
      if (out() && room) { v.scrollTop += d[1] * b.height * 0.3; if (out()) return; }
    }
    if (to) pick(to); return;
  }
  if (fire) {
    if (e.code === 'Space' && (draft || (full && cur === text))) return;                // 글자가 있는 동안 Space 는 글자
    stop(); if (e.repeat || (!calm && tapped - Math.max(last, now.since) < CALM)) return; calm = true;
    if (cur && cur === text) { if (full) send(now); else { const to = now.empty?.(e); if (to) pick(to); } return; }
    if (cur && list(now).includes(cur)) press(cur); return;
  }
  if (text && (e.key.length === 1 || e.key === 'Backspace' || e.key === 'Process')) {   // 어디를 고르고 있었든 치면 글 치는 칸으로
    if (document.activeElement !== text) text.focus({ preventScroll: true }); pick(text, true);
  }
}, true);

// 마우스로 고른 것도 같은 표시가. 정말 움직였을 때만 (화면이 바뀌어 저절로 닿은 것은 고른 게 아니다)
addEventListener('pointermove', (e) => { if (!now || (still && Math.hypot(e.clientX - still[0], e.clientY - still[1]) < 3)) return; still = [e.clientX, e.clientY]; if (drafting()) return; const t = list(now).find((i) => i.contains(e.target)); if (t) pick(t); });
addEventListener('mousedown', (e) => { if (now?.input && now.on() && e.target.closest('button, a, li, .result')) e.preventDefault(); });   // 단추를 눌러도 글 치는 칸이 초점을 잃지 않게
if (TOUCH) addEventListener('pointerdown', (e) => { if (!now?.on() || e.target.closest?.('.proofs')) return; const t = list(now).find((i) => i.contains(e.target)); if (t) pick(t, true); }, true);      // 손가락은 스치지 않고 바로 누른다. 누른 것이 고른 것이다
addEventListener('pointerdown', (e) => { if (e.target.closest?.('.btn:not(:disabled)')) sfx.press(); }, true);
addEventListener('click', (e) => { if (e.target.closest?.('.btn:not(:disabled)')) sfx.click(); }, true);

(function tick() {
  requestAnimationFrame(tick);
  const m = menus.findLast((k) => k.on()) ?? null;
  if (m !== now) { pick(null, true); now = m; calm = false; if (m) m.since = performance.now(); }
  if (now) { const all = list(now); if (!TOUCH && typing() && !document.activeElement?.matches('input')) now.input.focus({ preventScroll: true }); if (!cur || !all.includes(cur)) { const f = drafting() ? now.input : now.first?.() ?? (typing() ? now.input : null); pick(all.includes(f) ? f : all[0] ?? null, true); } }
  const show = !!cur && cur.isConnected && !cur.matches('.kw, .bare'); hand.classList.toggle('hidden', !show); if (!show) { hand.dataset.at = ''; return; }
  const s = stage.getBoundingClientRect(); const u = s.width / 640; const b = box(cur); const x = Math.round((b.x - s.left + parseFloat(getComputedStyle(cur).paddingLeft)) / u) - 7; const y = Math.round((b.cy - s.top) / u) - 3; const v = now.view?.(); const r = v?.contains(cur) && v.getBoundingClientRect();
  hand.style.visibility = r && (b.cy < r.top || b.cy > r.bottom) ? 'hidden' : ''; const at = `${x} ${y}`; if (hand.dataset.at === at) return;
  hand.style.transition = hand.dataset.at ? '' : 'none'; hand.dataset.at = at; hand.style.transform = `translate(calc(${x} * var(--u)), calc(${y} * var(--u)))`;   // 처음 나타날 때는 날아오지 않고 그 자리에
}());

// ------------------------------------------------------------------ 말 걸기 안내
// 글은 js/world.js 가 'Space · 이름' 으로 넣는다. 여기서는 그 글을 키 모양과 이름으로 갈라 보여 준다 (글 자체는 그대로 남는다)
const prompt = document.getElementById('prompt'); const tag = (name, text) => { const e = document.createElement(name); e.textContent = text; return e; };
new MutationObserver(() => { if (prompt.firstElementChild) return; const [key, ...rest] = prompt.textContent.split(' · '); if (rest.length) prompt.replaceChildren(tag('kbd', key), tag('i', ' · '), tag('span', rest.join(' · '))); }).observe(prompt, { childList: true });

/** 고르다 말고 수첩이나 노트북을 편다. 덮으면 back 을 부르고, 고르던 자리로 돌아온다 */
export const covered = () => !!document.querySelector('.modal:not(.hidden, .pick-one)');
export function peek(show, back = () => {}) {
  const was = cur; show();
  const wait = setInterval(() => { if (covered()) return; clearInterval(wait); back(); setTimeout(() => { if (was?.isConnected) pick(was, true); }, 40); }, 40);
}

/** 진하기 k(x, y) 만큼 어둡게 덮는다. 굵은 점 대신 한 칸짜리 점과 잘게 나눈 단계로 섞어서 그림 결이 살아 있다 */
export function dusk(p, [r, gr, b], k) {
  const { width: W, height: H } = p.canvas; const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]; const d = p.getImageData(0, 0, W, H); const a = d.data;
  for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i += 4) { const q = Math.floor(Math.max(0, Math.min(1, k(x, y))) * 10 + (B4[(y & 3) * 4 + (x & 3)] + 0.5) / 16) / 10; a[i] += (r - a[i]) * q; a[i + 1] += (gr - a[i + 1]) * q; a[i + 2] += (b - a[i + 2]) * q; }
  p.putImageData(d, 0, 0);
}
