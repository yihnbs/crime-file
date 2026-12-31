// 장소 지도 (월드 320×180). 막힌 곳, 조사할 곳, 나가는 곳, 서 있는 사람.
// 배경 그림: design/art_v2/office.py, places.py — 가구 좌표가 그 그림과 같아야 한다.
//
// blocks : 막힌 곳 [x0, y0, x1, y1] (발 위치 기준)
// props  : 3D 맵에만 놓인 물건이 막는 곳 (office3d 의 그 방 모델과 맞춘다). 2D 맵에서는 없는 물건이라 안 막는다
// spots  : 조사할 곳 {id(objects.json), x, y, r, label}
// exits  : 나가는 곳 {to, x, y, r, label}
// npcs   : 용의자 (AI 대화) {id, x, y, row, flip}
// extras : 조연 (대본 대화) {id, x, y, row, flip, r(말 걸 수 있는 거리), behind(이 사람 앞을 가리는 조사 지점. 겹친 데를 누르면 물건이 먼저다)}
// fg     : 앞 레이어 조각 [x, y, w, h, 깊이] — 인물이 그 가구보다 위(뒤)에 서면 가려진다
// spawn  : 어디서 왔느냐에 따라 서는 자리 {from: {x, y, facing}}
import { tr } from './i18n.js';

export const PLACES = {
  office: {
    name: tr('place.office'), bg: 'office_bg', fgKey: 'office_fg', tint: 0xc8cdf0,
    fg: [[0, 112, 320, 12, 122], [0, 74, 320, 6, 78]],
    blocks: [
      [0, 0, 320, 57],
      [5, 57, 33, 82], [35, 52, 48, 82],
      [50, 72, 179, 126],
      [190, 55, 208, 82],                       // 책상과 풍선 사이 길. 벽시계와 화이트보드로 가는 하나뿐인 길이라 넉넉히 비운다
      [208, 46, 213, 93],
      [208, 77, 254, 94], [270, 77, 320, 94],
      [213, 63, 238, 76],
      [236, 57, 297, 75], [297, 59, 313, 77],
      [4, 142, 62, 167], [16, 166, 50, 176],
      [56, 134, 80, 163],
      [212, 103, 242, 135], [246, 109, 277, 133],
      [284, 102, 315, 142],
      [130, 158, 139, 180], [175, 158, 184, 180], [139, 162, 175, 168],
      [0, 177, 320, 180], [0, 0, 3, 180], [317, 0, 320, 180],
    ],
    spots: [
      { id: 'body', x: 226, y: 72, r: 16, label: tr('spot.body') },
      { id: 'phone', x: 267, y: 62, r: 18, label: tr('spot.phone') },
      { id: 'trophy', x: 254, y: 79, r: 12, label: tr('spot.trophy') },
      { id: 'diary', x: 284, y: 60, r: 20, label: tr('spot.diary') },
      { id: 'cabinet', x: 227, y: 122, r: 18, label: tr('spot.cabinet') },
      { id: 'sua_desk', x: 78, y: 112, r: 18, label: tr('spot.sua_desk') },
      { id: 'whiteboard', x: 160, y: 42, r: 20, label: tr('spot.whiteboard') },
      { id: 'clock', x: 199, y: 40, r: 30, label: tr('spot.clock') },
      { id: 'balloons', x: 197, y: 74, r: 16, label: tr('spot.balloons') },
      { id: 'server_door', x: 299, y: 132, r: 16, label: tr('spot.server_door'), enter: 'server' },
    ],
    exits: [{ to: 'lobby', x: 157, y: 160, r: 12, label: tr('exit.office.lobby') }],
    npcs: [
      { id: 'sua', x: 106, y: 157, row: 'down', flip: false },
      { id: 'boss', x: 262, y: 150, row: 'side', flip: true },
      { id: 'sunja', x: 30, y: 136, row: 'side', flip: false },
    ],
    extras: [],
    spawn: { _: { x: 157, y: 150, facing: 'up' }, lobby: { x: 157, y: 152, facing: 'up' }, server: { x: 297, y: 150, facing: 'side' } },
  },

  // 서버실. 첫날에만 들어간다 (날이 바뀌면 days.json 의 stage 가 문의 enter 를 지운다)
  server: {
    name: tr('place.server'), deep: true, tint: 0xc8cdf0, fg: [],
    blocks: [
      [0, 0, 320, 58], [126, 0, 172, 66],          // 뒷벽과 책상
      [0, 0, 126, 180], [194, 0, 320, 180],        // 방 바깥
      [0, 90, 147, 180], [173, 90, 320, 180],      // 랙
      [157, 62, 194, 96],                          // 문지호와 상자. 말은 옆에서 건다 (바로 앞에 서면 얼굴을 가린다)
      [0, 177, 320, 180],
    ],
    spots: [],
    exits: [{ to: 'office', x: 160, y: 171, r: 10, label: tr('exit.server.office') }],
    npcs: [],
    extras: [{ id: 'jiho', x: 174, y: 76, row: 'down', flip: false, r: 30 }],
    spawn: { _: { x: 160, y: 161, facing: 'up' }, office: { x: 160, y: 161, facing: 'up' } },
  },

  lobby: {
    name: tr('place.lobby'), bg: 'lobby_bg', fgKey: 'lobby_fg', tint: 0xc8cdf0,
    fg: [[36, 84, 92, 38, 121], [210, 40, 50, 44, 83], [294, 18, 22, 47, 63], [224, 126, 68, 21, 145], [290, 116, 26, 36, 151]],
    blocks: [
      [0, 0, 320, 62],
      [210, 58, 258, 84], [294, 0, 320, 66],
      [36, 94, 126, 122],
      [224, 126, 290, 146], [292, 132, 314, 152],
      [0, 175, 128, 180], [192, 175, 320, 180],
      [0, 0, 3, 180], [317, 0, 320, 180],
    ],
    props: [[36, 86, 126, 94], [15, 149, 45, 155]],   // 경비원 의자, 불 켜진 입간판
    spots: [
      { id: 'l_cctv', x: 56, y: 124, r: 14, label: 'CCTV' },
      { id: 'l_radio', x: 100, y: 124, r: 11, label: tr('spot.l_radio') },
      { id: 'l_trash', x: 121, y: 125, r: 10, label: tr('spot.l_trash') },
      { id: 'l_mail', x: 92, y: 65, r: 13, label: tr('spot.l_mail') },
      { id: 'l_logo', x: 160, y: 65, r: 22, label: tr('spot.l_logo') },
      { id: 'l_wreath', x: 234, y: 88, r: 16, label: tr('spot.l_wreath') },
      { id: 'l_stairs', x: 280, y: 65, r: 13, label: tr('spot.l_stairs') },
      { id: 'l_vending', x: 305, y: 70, r: 12, label: tr('spot.l_vending') },
    ],
    exits: [
      { to: 'office', x: 43, y: 65, r: 18, label: tr('exit.lobby.office') },
      { to: 'gukbap', x: 160, y: 170, r: 14, label: tr('exit.lobby.gukbap') },
    ],
    npcs: [],
    extras: [{ id: 'guard', x: 75, y: 90, row: 'down', flip: false, r: 34 }],
    spawn: { _: { x: 43, y: 72, facing: 'down' }, office: { x: 43, y: 72, facing: 'down' }, gukbap: { x: 160, y: 160, facing: 'up' } },
  },

  gukbap: {
    name: tr('place.gukbap'), bg: 'gukbap_bg', fgKey: 'gukbap_fg', tint: 0xfff0dc,
    fg: [[228, 62, 50, 29, 90], [22, 90, 46, 30, 118], [102, 90, 46, 30, 118], [182, 90, 46, 30, 118],
      [22, 130, 46, 30, 158], [182, 130, 46, 30, 158], [294, 94, 22, 36, 129]],
    blocks: [
      [0, 0, 320, 66],
      [228, 60, 279, 91],
      [26, 90, 64, 119], [106, 90, 144, 119], [186, 90, 224, 119],
      [26, 130, 64, 159], [186, 130, 224, 159],
      [294, 92, 316, 130],
      [0, 176, 140, 180], [180, 176, 320, 180],
      [0, 0, 3, 180], [317, 0, 320, 180],
    ],
    props: [[105, 144, 119, 156], [186, 164, 194, 171]],   // 난로, 우산꽂이
    spots: [
      { id: 'g_pos', x: 242, y: 95, r: 10, label: tr('spot.g_pos') },
      { id: 'g_coupon', x: 260, y: 95, r: 9, label: tr('spot.g_coupon') },
      { id: 'g_calendar', x: 221, y: 70, r: 11, label: tr('spot.g_calendar') },
      { id: 'g_tv', x: 192, y: 70, r: 13, label: 'TV' },
      { id: 'g_menu', x: 136, y: 70, r: 18, label: tr('spot.g_menu') },
      { id: 'g_toilet', x: 87, y: 70, r: 11, label: tr('spot.g_toilet') },
      { id: 'g_pot', x: 40, y: 70, r: 18, label: tr('spot.g_pot') },
      { id: 'g_stairs', x: 292, y: 72, r: 14, label: tr('spot.g_stairs') },
    ],
    exits: [{ to: 'lobby', x: 160, y: 170, r: 14, label: tr('exit.gukbap.lobby') }],
    npcs: [],
    extras: [
      { id: 'owner', x: 252, y: 70, row: 'down', flip: false, r: 30, behind: ['g_pos'] },
      { id: 'kim', x: 233, y: 148, row: 'side', flip: true, r: 22 },
    ],
    spawn: { _: { x: 160, y: 160, facing: 'up' }, lobby: { x: 160, y: 160, facing: 'up' } },
  },
};
