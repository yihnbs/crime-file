// 누르고 있는 방향키. 한글 입력 상태에서도 걸을 수 있게 글자가 아니라 자판 자리(code)로 읽는다.
const DIR = { ArrowUp: [0, -1], KeyW: [0, -1], ArrowDown: [0, 1], KeyS: [0, 1], ArrowLeft: [-1, 0], KeyA: [-1, 0], ArrowRight: [1, 0], KeyD: [1, 0] };
const down = new Set();

addEventListener('keydown', (e) => {
  if (!DIR[e.code] || e.metaKey || e.ctrlKey || e.target.tagName === 'INPUT') return;   // 단축키와 글 입력은 걷기가 아니다
  down.add(e.code);
});
addEventListener('keyup', (e) => { if (e.key === 'Meta') down.clear(); else down.delete(e.code); });   // 맥은 ⌘ 를 누른 동안 다른 키의 keyup 을 안 준다
addEventListener('blur', () => down.clear());

/** 누른 방향 [x, y], 각각 -1 · 0 · 1 */
export function heading() {
  let x = 0; let y = 0;
  for (const k of down) { x += DIR[k][0]; y += DIR[k][1]; }
  return [Math.sign(x), Math.sign(y)];
}
