// 시안 모음. ab 가 고른 조합이고 a·b·c 는 비교용이다. 방 모델은 하나고, 여기 숫자(카메라·조명·후처리)만 다르다.
// moon.from: 빛이 오는 쪽, ceiling: 천장이 달빛을 막아 창 모양으로만 들어오는지
// pane: 바닥에 깔리는 창 모양 달빛, top: 이사실 천장 등, room: 이사실 안에서 되튄 빛, front: 카메라 쪽 보조광
// leds: 감식용 LED 스탠드 {pos:[x,높이,z], aim, power, angle, soft}
// haze: 어두운 구석을 받쳐 주는 약한 푸른빛 (그림자 없음). 걸어 다니는 바닥이 새까맣게 묻히지 않게
// sway: (선택) 걸으면 도는 시야 {max: 방 양 끝에서의 각도(도), pivot: 제자리에 있는 깊이(z)}. 없으면 고정. 게임은 고정으로 정했다
import { PALETTES } from './palettes.js';

export const LOOKS = {
  // 고른 조합: A 의 카메라 + B 의 조명. 불 꺼진 사무실에 이사실에서 센 빛이 비스듬히 샌다. 시야는 고정
  ab: {
    name: 'A 카메라 + B 조명', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: ['wallL', 'wallR'],
    hemi: ['#4256a0', '#171b32', 1.0], front: ['#7f93cc', 0.6], fill: [0.42, 0.46, 0.66], room: 18, top: 1,
    moon: { color: '#7fa2ff', power: 2.4, from: [-0.34, 0.74, -0.8], ceiling: true, soft: 1 },
    pane: { color: '#7fa2ff', power: 4.2, from: [-0.36, 0.42, -0.84] },
    leds: [
      { pos: [311, 41, 73], aim: [228, 0, 92], power: 2200, angle: 0.74, soft: 0.8 },
      { pos: [217, 41, 64], aim: [264, 0, 112], power: 1200, angle: 0.72, soft: 1.1 },
    ],
    haze: { color: '#8fa9e6', pos: [220, 40, 186], power: 150, reach: 120 },
    lamp: 1.15, screens: 0.95, palette: PALETTES.ab,
    grade: { uExposure: 1, uContrast: 1.12, uSat: 0.98, uVig: 0.25, uBloom: 0.34, uAO: 0.82, uLevels: 32, uChroma: 72, uDither: 0.7 },
  },
  // 무대처럼 정면. 달빛과 이사실 불빛이 둘 다 카메라 쪽으로 뻗는다 (역광, 중간 대비)
  a: {
    name: '정면 무대', yaw: 0, pitch: 38, ppu: 1.9, target: [160, 0, 87], walls: ['wallL', 'wallR'],
    hemi: ['#5a70b8', '#262c48', 1.1], front: ['#8c9cc8', 0.6], fill: [0.5, 0.54, 0.72], room: 34, top: 3.1,
    moon: { color: '#93b0f6', power: 2.6, from: [-0.34, 0.74, -0.8], ceiling: true, soft: 1.2 },
    pane: { color: '#8fadf8', power: 3.6, from: [-0.36, 0.42, -0.84] },
    leds: [{ pos: [217, 41, 62], aim: [266, 0, 106], power: 2000, angle: 0.95, soft: 1.4 }],
    lamp: 1, screens: 1, palette: PALETTES.a,
    grade: { uExposure: 1, uContrast: 1.05, uSat: 0.96, uVig: 0.42, uBloom: 0.4, uAO: 0.72, uLevels: 34, uChroma: 72, uDither: 0.8 },
  },
  // 낮은 모서리 시점. 불 꺼진 사무실에 센 빛 한 줄기만 비스듬히 샌다 (측광, 강한 대비)
  b: {
    name: '모서리 디오라마', yaw: -30, pitch: 32, ppu: 1.6, target: [179.6, 0, 84.1], walls: ['stubL', 'wallR'],
    hemi: ['#4256a0', '#171b32', 0.68], front: ['#7f93cc', 0.42], fill: [0.4, 0.44, 0.64], room: 30, top: 3.0,
    moon: { color: '#7fa2ff', power: 5, from: [-0.86, 0.52, -0.56], ceiling: true, soft: 0.8 },
    leds: [
      { pos: [311, 41, 73], aim: [228, 0, 90], power: 3900, angle: 0.72, soft: 0.8 },
      { pos: [217, 41, 64], aim: [252, 0, 106], power: 2300, angle: 0.62, soft: 1.2 },
    ],
    lamp: 1.25, screens: 0.9, palette: PALETTES.b,
    grade: { uExposure: 1, uContrast: 1.14, uSat: 0.98, uVig: 0.46, uBloom: 0.46, uAO: 0.85, uLevels: 32, uChroma: 72, uDither: 0.7 },
  },
  // 높이 내려다본 모형. 빛이 넓고 부드럽게 퍼져서 구석까지 읽힌다 (확산광, 낮은 대비)
  c: {
    name: '높은 부감', yaw: 18, pitch: 55, ppu: 1.5, target: [154.7, 0, 101.7], walls: ['wallL', 'stubR'],
    hemi: ['#7787bd', '#3a4262', 1.4], front: ['#a7b2d0', 0.3], fill: [0.54, 0.57, 0.74], room: 70, top: 3.2,
    moon: { color: '#a3b4dc', power: 1.6, from: [-0.45, 0.82, 0.42], ceiling: false, soft: 3.2 },
    leds: [{ pos: [217, 43, 62], aim: [256, 0, 98], power: 1100, angle: 1.0, soft: 3 }],
    lamp: 0.95, screens: 1.1, palette: PALETTES.c,
    grade: { uExposure: 1, uContrast: 1.02, uSat: 0.9, uVig: 0.52, uBloom: 0.34, uAO: 0.72, uLevels: 34, uChroma: 72, uDither: 0.8 },
  },
};
