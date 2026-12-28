# 디자인 시안

- 실행되는 시안: https://claude.ai/artifact/FD1vng7CkJcuYn3FCtnoeG (Play 버튼으로 플레이)
- `미리보기_로비.png`, `미리보기_초상화.png`: 한눈에 보는 그림
- `art/`: 게임에 쓴 도트 그림 원본 (배경 320×180, 캐릭터 16×24, 초상화 48×48, 아이콘 16×16). 화면에서는 4배로 키워서 씀
- `art_scripts/`: 그림을 만든 파이썬 코드. `python3 scene.py` 등으로 다시 생성 가능 (Pillow, numpy 필요). 출력 경로는 코드 안 OUT 변수
- `시안_화면코드.dc.html`: 시안 화면 코드. Claude 디자인 캔버스 전용 형식이라 이 파일만 브라우저로 열면 안 돌아감. 실제 게임 만들 때 화면 구조·대화 로직 참고용
- 글꼴: 갈무리(Galmuri, SIL Open Font License) — npm 패키지 galmuri
