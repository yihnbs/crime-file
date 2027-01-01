// 도트 흉상 시트 (assets/bust_<id>.png): 가로로 표정 4칸 [보통, 불안·딴 데 봄, 식은땀·슬픔, 화남·놀람].
// 크기 = 한 칸의 [가로, 세로] (assets/bust_meta.json 과 같다). design/art_v2/sprites_ai.py convert_bust 로 만든다.
export const BUST = { sua: [169, 200], boss: [206, 199], sunja: [168, 194], jiho: [204, 206], det: [214, 201],
  guard: [212, 195], kim: [213, 197], owner: [211, 196],
  yeoreum: [212, 197], dain: [213, 199], doyun: [212, 199], sera: [212, 198], mansu: [212, 199], rookie: [213, 203], minsanghyeok: [214, 191], parkmallye: [214, 194],
  sodam: [212, 196], hyesuk: [210, 196], eunchan: [212, 196], boksun: [177, 187], jeongsik: [198, 195], gapsu: [205, 197], suncheol: [205, 196], malsuk: [212, 198], chunho: [205, 190], tak: [205, 195] };
// 사건마다 얼굴이 다른 사람: 목격자의 det 은 민상혁, sunja 는 박말례. 사건을 시작할 때 js/witness/main.js 가 채운다 (사건을 나가면 페이지를 새로 연다)
const CAST = {};
export const recast = (map) => Object.assign(CAST, map);
export const artOf = (id) => CAST[id] ?? id;
// 대화창 초상화 (assets/bust_<id>_l.png): 얼굴이 크게 나오는 시트. 작은 얼굴(수사 기록, 소문)은 머리 크기와 눈 높이를 맞춘 _s. 칸 크기가 다 같다. design/art_v2/bust_small.py 로 만든다.
export const MUG = [126, 134];
export const FACE = {
  normal: 0, nervous: 1, worried: 1, cold: 1, annoyed: 1, think: 1,
  sweat: 2, sad: 2, surprise: 2,
  angry: 3, shocked: 3, sharp: 3,
  teary: 4, tear: 5, cry: 6, sob: 7,               // 심문실의 백수아만 있다 (design/art_v2/sua_cry.py)
};
