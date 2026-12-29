// 안내 글씨와 인물이 늘 같은 칸만큼 움직이나 (대표를 0.37칸씩 옮기며 둘의 화면 위치 차이를 잰다)
import { begin, sleep } from './proto_game.mjs';
const { browser, page, errors } = await begin({ map: '3d' }); await sleep(1500);
console.log(JSON.stringify(await page.evaluate(async () => {
  const v = (await import('/js/stage.js')).view(); const w = v.world; v.run(false); const b = w.who('boss'); const dx = new Set(); const dy = new Set(); const raw = new Set(); Object.assign(w.me, { x: 200, y: 155 });
  for (const turn of [-12, 0, 7.3]) { v.set.rig.swing(turn); for (let x = 140; x < 262; x += 0.37) { b.x = x; b.y = 147 + (3 * (x - 140)) / 122; v.set.actors.boss.pose(b); const m = v.set.actors.boss.mesh.position; const { rig } = v.set; const sx = rig.origin.x + m.dot(rig.right) * rig.ppu + rig.shift(b.y); const sy = 360 - (rig.origin.y + m.dot(rig.up) * rig.ppu) + v.set.actors.boss.lift; if (Math.abs(x - 200) < 60) continue; const [a, c] = v.where({ kind: 'npc', id: 'boss' }); dx.add((a * 640 - sx).toFixed(2)); dy.add((c * 360 - sy).toFixed(2)); } }
  return { 가로차이: [...dx], 세로차이: [...dy] };
})), errors.length); await browser.close();
