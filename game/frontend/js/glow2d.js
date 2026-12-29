// 2D 장소에서 조사할 물건의 모양. 대상이 되면 이 모양의 테두리가 은은하게 빛나고, 다가가는 카메라도 이 모양의 가운데를 본다.
// 좌표는 배경 그림의 칸(320×180)이다. 배경은 design/art_v2 의 office.py · places.py 가 그린다 → 가구를 옮기면 여기도 옮긴다.
// z: 그리는 깊이 (앞 레이어 가구 위에 놓인 물건만), 네모 [x0, y0, x1, y1] 는 끝 칸을 포함한다. c: 원 [x, y, r], p: 다각형
const SHAPES = {
  body: { z: 70.1, r: [[214, 66, 235, 74], [235, 68, 236, 72]] },
  phone: { r: [[261, 55, 273, 60]] },
  trophy: { z: 78.1, p: [250, 78, 256, 76, 257, 79, 251, 81] },
  diary: { r: [[281, 55, 287, 60]] },
  cabinet: { r: [[213, 105, 226, 133], [227, 105, 240, 133]] },
  sua_desk: { z: 122.1, r: [[51, 98, 84, 121]] },
  whiteboard: { r: [[134, 6, 190, 40]] },
  clock: { c: [[199, 15, 7]] },
  balloons: { c: [[206, 42, 4], [198, 50, 4], [213, 60, 3]] },
  server_door: { r: [[285, 103, 313, 141]] },
  l_cctv: { z: 121.1, r: [[41, 85, 56, 98], [57, 85, 72, 98]] },
  l_radio: { z: 121.1, r: [[95, 100, 107, 106]] },
  l_trash: { z: 121.1, r: [[115, 105, 125, 121]] },
  l_mail: { r: [[79, 21, 105, 45]] },
  l_logo: { r: [[111, 7, 209, 47]] },
  l_wreath: { z: 83.1, c: [[222, 54, 10], [246, 54, 10]] },
  l_stairs: { r: [[267, 21, 293, 53]] },
  l_vending: { z: 63.1, r: [[297, 19, 315, 63]] },
  g_pos: { z: 90.1, r: [[235, 63, 249, 73]] },
  g_coupon: { z: 90.1, r: [[253, 69, 265, 76]] },
  g_calendar: { r: [[213, 15, 229, 37]] },
  g_tv: { r: [[175, 7, 209, 29]] },
  g_menu: { r: [[101, 7, 169, 31]] },
  g_toilet: { r: [[77, 17, 97, 60]] },
  g_pot: { e: [39, 36, 17, 10] },
  w_hand: { r: [[85, 8, 107, 34], [82, 41, 110, 50]] },
  w_locker: { r: [[202, 11, 220, 61]] },
  w_window: { r: [[117, 4, 197, 45]] },
  w_monitor: { z: 99.1, r: [[73, 59, 93, 75]] },
  w_charger: { z: 99.1, p: [87, 77, 92, 78, 94, 84, 92, 88, 97, 94, 95, 96, 90, 88, 91, 82, 87, 79] },
  w_food: { z: 127.2, r: [[152, 101, 161, 116], [153, 97, 160, 101]] },
  h_station: { r: [[149, 5, 235, 40], [145, 40, 239, 63]] },
  h_vending: { r: [[245, 9, 269, 63]] },
  h_board: { r: [[77, 8, 117, 33]] },
  h_clock: { c: [[132, 17, 8]] },
  h_floor: { e: [130, 148, 58, 14] },
  g_stairs: { r: [[282, 12, 316, 58], [261, 5, 277, 15]] },
};
const RIM = [255, 240, 208];

/** 그 물건을 감싸는 네모 {x, y, w, h}. 모르는 물건이면 null */
export function boundsOf(id) {
  const s = SHAPES[id]; if (!s) return null;
  const b = [...(s.r || []), ...(s.c || []).map(([x, y, r]) => [x - r, y - r, x + r, y + r]), ...(s.e ? [[s.e[0] - s.e[2], s.e[1] - s.e[3], s.e[0] + s.e[2], s.e[1] + s.e[3]]] : [])];
  for (let i = 0; s.p && i < s.p.length; i += 2) b.push([s.p[i], s.p[i + 1], s.p[i], s.p[i + 1]]);
  const lo = (k) => Math.min(...b.map((v) => v[k])); const hi = (k) => Math.max(...b.map((v) => v[k]));
  return { x: lo(0), y: lo(1), w: hi(2) - lo(0) + 1, h: hi(3) - lo(1) + 1 };
}

function inside(s, x, y) {
  if (s.r?.some(([a, b, c, d]) => x >= a && x <= c && y >= b && y <= d)) return true;
  if (s.c?.some(([a, b, r]) => Math.hypot(x - a, y - b) <= r + 0.3)) return true;
  if (s.e && ((x - s.e[0]) / (s.e[2] + 0.3)) ** 2 + ((y - s.e[1]) / (s.e[3] + 0.3)) ** 2 <= 1) return true;
  if (!s.p) return false;
  let odd = false; const n = s.p.length / 2;                          // 다각형: 가로로 그은 선이 변을 홀수 번 지나면 안쪽
  for (let i = 0, j = n - 1; i < n; j = i++) { const [ax, ay, bx, by] = [s.p[i * 2], s.p[i * 2 + 1], s.p[j * 2], s.p[j * 2 + 1]]; if (Math.hypot(x - ax, y - ay) < 0.6) return true; if (ay > y !== by > y && x <= ((bx - ax) * (y - ay)) / (by - ay) + ax) odd = !odd; }
  return odd;
}

/** 빛 그림 두 장. [테두리 한 칸 + 바깥으로 번지는 한 칸 + 안쪽은 아주 살짝 밝게, 인물 위에 얹을 점선 테두리]. 처음 쓸 때 한 번만 만든다. K: 배경이 맵 한 칸을 도트 몇 개로 그렸나 (테두리도 그 굵기로) */
export function glowImage(scene, id, K = 1) {
  const s = SHAPES[id]; const b = boundsOf(id); if (!b) return null;
  const key = `glow_${id}${K > 1 ? K : ''}`; const dots = `${key}_dots`; const PAD = 2; const w = b.w * K + PAD * 2; const h = b.h * K + PAD * 2;
  if (!scene.textures.exists(key)) {
    const paint = (name, at) => { const t = scene.textures.createCanvas(name, w, h); const g = t.getContext(); const d = g.createImageData(w, h); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) d.data.set([...RIM, Math.round(at(i, j) * 255)], (j * w + i) * 4); g.putImageData(d, 0, 0); t.refresh(); };
    const on = (i, j) => (K > 1 ? inside(s, b.x + Math.floor((i - PAD) / K), b.y + Math.floor((j - PAD) / K)) : inside(s, b.x - PAD + i, b.y - PAD + j));
    const near = (i, j, n) => { for (let a = -n; a <= n; a++) for (let c = -n; c <= n; c++) if (Math.abs(a) + Math.abs(c) <= n && on(i + a, j + c)) return true; return false; };
    paint(key, (i, j) => (on(i, j) ? 0.1 : near(i, j, 1) ? 0.95 : near(i, j, 2) ? 0.28 : 0));
    paint(dots, (i, j) => ((i + j) % 2 === 0 && !on(i, j) && near(i, j, 1) ? 1 : 0));
  }
  const put = (k) => scene.add.image(b.x - PAD / K, b.y - PAD / K, k).setOrigin(0).setScale(1 / K);
  return [put(key).setDepth(s.z ?? -950), put(dots)];
}
