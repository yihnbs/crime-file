# CRIME BOARD

AI 인물에게 직접 말을 걸어 거짓말을 찾아내는 도트 추리 게임. 웹 브라우저에서 한다.

![CRIME BOARD 첫 화면](docs/images/home.png)

정해진 선택지만 고르는 게 아니라 묻고 싶은 말을 직접 칠 수 있다. 인물은 자기 기억과 성격에 맞춰 대답하고, 숨기는 게 있으면 거짓말을 한다. 모은 증거를 들이밀면 그 거짓말이 무너진다.

## 사건

### 상장 전야
밤 11시 40분, 모르는 번호로 전화가 왔다. "장부가 조작됐습니다." 다음 날 아침, 전화를 건 재무이사가 회사에서 죽은 채 발견됐다. 형사가 되어 현장을 뒤지고 사람마다 다른 말에서 거짓말을 찾는다. 지금은 1일차까지 할 수 있다.

| 현장 조사 | 심문 |
|---|---|
| ![브릿지페이 1층 로비](docs/images/lobby.png) | ![심문실에서 오순자를 심문하는 화면](docs/images/interrogation.png) |

### 기억을 잃은 목격자
어젯밤 친구가 옥상에서 떨어져 죽었다. 병실에서 눈을 뜬 나는 유일한 목격자인데, 떠오르는 기억마다 나를 범인으로 가리킨다. 떠오르는 말을 직접 치면 뜻이 가까운 기억이 돌아온다. 결말은 세 가지이고 끝까지 할 수 있다.

| 병실 | 떠올리기 |
|---|---|
| ![302호 병실에서 형사와 이야기하는 화면](docs/images/ward.png) | ![낱말을 쳐서 기억을 떠올리는 화면](docs/images/recall.png) |

### 수상한 마을
버스에서 잠들어 종점까지 와 버린 나를 처음 보는 마을 사람들이 반겨 준다. 그런데 밤에 건 전화가 내 방 창밖에서 울린다. 사흘을 보내고 결말까지 할 수 있다.

## 실행

Python 3.10 이상이 필요하다.

```bash
git clone https://github.com/yihnbs/crime-file.git
cd crime-file/game/backend
pip install -r requirements.txt
cp ../.env.example ../.env
uvicorn app.main:app --port 8731
```

브라우저에서 http://localhost:8731 을 연다. 처음 켤 때 임베딩 모델 약 720MB를 한 번 내려받는다.

`game/.env`의 `ANTHROPIC_API_KEY`에 Claude API 키를 넣으면 인물이 AI로 대답한다(사용한 만큼 요금이 나온다). 비워 두면 미리 써 둔 대사로 무료로 돌아간다.

## 조작

| 키 | 하는 일 |
|---|---|
| 방향키 · WASD | 걷기, 고르기 |
| Space · Enter | 조사, 대화, 글 넘기기 |
| N | 수첩 |
| L | 노트북 검색 (상장 전야) |
| R | 떠올리기 (기억을 잃은 목격자) |
| P | AI가 어떻게 판단했는지 보기 |
| ⌘S · Ctrl+S | 저장 |
| Esc | 메뉴, 닫기, 도입부 건너뛰기 |

하던 판은 저절로 저장되고, 원하는 순간을 다섯 칸에 따로 저장할 수도 있다.

## AI는 어디에 쓰나

질문 하나에 이런 순서로 답이 나온다.

1. **기억 검색**: 인물마다 가진 기억을 벡터DB에서 뜻으로 찾는다.
2. **규칙**: 지금 말해도 되는 사실과 해야 할 거짓말을 정한다.
3. **생성**: Claude가 인물의 말투로 대사를 쓴다.
4. **검증**: 아직 밝혀지면 안 되는 사실이 섞였으면 막고 다시 쓴다.
5. **반영**: 신뢰와 의심이 바뀌고, 나눈 이야기를 새 기억으로 남긴다.

범인과 사건의 진실은 사람이 미리 정해 두어 AI가 바꾸지 못한다. 모순 판정도 AI가 아니라 코드가 한다. AI 호출이 실패하면 미리 써 둔 대사로 이어진다.

## 만든 것들

- **화면**: Three.js, Phaser 4, HTML/CSS
- **소리**: 음원 파일 없이 Web Audio로 합성
- **서버**: FastAPI, SQLite
- **AI**: Claude API, LangGraph, ChromaDB, FastEmbed
- **글꼴**: [Galmuri](game/frontend/assets/fonts/OFL.md)(SIL OFL), [Pretendard](game/frontend/assets/fonts/Pretendard-LICENSE.txt)

## 폴더

| 폴더 | 내용 |
|---|---|
| [`game/`](game/) | 게임 코드. 구조와 테스트 방법은 [game/README.md](game/README.md) |
| [`사건/`](사건/) | 사건 줄거리와 그림 목록. **범인과 결말이 나온다** |
| [`design/`](design/) | 그림 원본과 도트로 바꾸는 스크립트 |
