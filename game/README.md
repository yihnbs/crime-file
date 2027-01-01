# WHO LIED? 게임 코드

사건 세 편을 골라서 하는 웹 게임.

- **상장 전야**: 핀테크 상장 72시간 전, 재무이사가 죽었다. 형사가 되어 사흘 동안 증거를 모으고 용의자의 거짓말을 깬다. (결말 3개까지)
- **기억을 잃은 목격자**: 병실에서 깨어난 유일한 목격자가 된다. 떠오르는 말을 직접 치면 VectorDB가 뜻이 가까운 기억을 찾아 준다. (결말 3개까지)
- **수상한 마을**: 산골 마을 종점에서 눈을 뜬 여행자가 된다. 다정한 마을 사람들이 무엇을 숨기는지 찾는다. (결말 3개까지)

「상장 전야」의 용의자, 「목격자」의 형사와 네 사람, 「수상한 마을」의 이웃, 마지막 저녁상의 여섯 사람, 찾아오는 인물은 도구를 스스로 골라 쓰는 AI 에이전트다. 인물의 기억과 사내 문서는 VectorDB(ChromaDB)에 있다. 용의자 에이전트의 목표, 도구, 한도, 시험 결과는 [정의서](../대본/용의자_에이전트_정의서.md)에 있다(6절은 스포일러).

## 실행

**맥에서는 `게임 시작.command` 를 더블클릭하면 된다.** 서버를 켜고 브라우저를 열어 준다 (이미 켜져 있으면 브라우저만 연다). 필요한 꾸러미가 없으면 무엇을 깔아야 하는지 알려 준다. 끝낼 때는 그 터미널 창을 닫는다.

직접 켜려면:

```bash
cd game/backend
pip install -r requirements.txt
cp ../.env.example ../.env        # 키를 넣으면 Claude, 비워 두면 무료 mock 모드
uvicorn app.main:app --port 8731
```

브라우저에서 http://localhost:8731 을 연다. 처음 실행할 때 임베딩 모델 두 개(인물 기억·문서용 약 220MB, 떠올리기용 약 500MB)를 한 번 내려받는다. 받은 것은 `backend/data/model_cache/`에 남는다.

### `.env`

| 이름 | 뜻 |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API 키. 비우면 mock 모드 (대사는 대본으로 나오지만 게임 흐름은 그대로) |
| `WHITEOUT_MODEL` | 비우면 `claude-haiku-5-5`(싸고 빠르다). 더 좋은 말투가 필요하면 `claude-sonnet-5-6` (발표용은 이것) |
| `LLM_MODE` | `auto`(키 있으면 Claude) · `mock` · `claude` |

`.env`는 git에 올라가지 않는다.

## 조작

방향키/WASD 이동 · Space 조사·대화·넘기기 · N 수첩 · L 노트북 · P AI 패널 · ⌘S(Ctrl+S) 저장 · Esc 메뉴·닫기 (도입부에서는 건너뛰기)

기억을 잃은 목격자: 방향키 이동 · Space 조사·대화 · R 떠올리기 · N 수첩 · P AI 패널

게임 안에서도 볼 수 있다: 환경설정 → 조작법 보기.

## 저장 · 환경설정 · 지난 대화

- **저장 칸**: 하던 것은 저절로 저장된다 (자동 칸). 저장 단추나 ⌘S, 게임 중 메뉴의 「저장하기」로 1~5번 칸에 그 순간을 따로 남길 수 있다. 첫 화면의 「이어하기」에서 칸을 골라 불러오고, 불러온 뒤에 더 해도 칸은 저장한 그대로다. 칸을 고르고 Delete 를 두 번 누르면 지운다. 저장은 서버의 `backend/data/game.db` 에 들어가서 브라우저를 바꿔도 남는다.
- **환경설정**: 첫 화면과 게임 중 메뉴(Esc)에 있다. 전체 음량 · 배경음 · 효과음 · 말소리(음량 줄에서 Space 를 누르면 그 소리만 껐다 켠다), 다른 창을 볼 때 소리 끄기, 전체 화면, 화면 흔들림, 장소 그림(입체 · 평면), 글자 속도, 조작법 보기, 처음 값으로. 바꾸면 바로 먹고 이 브라우저에 남는다.
- **지난 대화**: 게임 중 메뉴의 「지난 대화」에서 최근 대사 100줄을 다시 본다. 대사를 실수로 넘겼을 때 쓴다 (새로 켜면 비워진다).
- **서버가 끊겼을 때**: 영어 오류 대신 "서버와 연결이 끊겼다"고 알리고, 하던 화면으로 돌아와 다시 해 볼 수 있다.

## 테스트

```bash
cd game/backend && python -m pytest -q
```

테스트는 mock LLM과 가짜 임베딩으로 돌아서 키나 인터넷 없이 된다.

진짜 AI의 대답은 `evals/`에서 시험한다. **돈이 든다.** 결과는 `evals/results/`에 있다.

```bash
python evals/suspect_talk.py --check                          # AI 없이 상황 25개가 맞게 적혔는지만 본다 (무료)
python evals/suspect_talk.py --mode agent --out <폴더>        # 용의자. 한 번에 AI 약 50번
python evals/detective_talk.py                                # 형사. 쓰는 법은 파일 맨 위에 있다
```

## 구조

```
game/
  backend/
    app/
      main.py        FastAPI: /api/new, state, investigate, talk, search, open_doc, warrant, scene
      npc_agent.py   용의자의 한 턴 (LangGraph): 마음 상태와 규칙을 준비하고, 검사를 지난 대답만 저장
      suspect.py     용의자 에이전트: 도구 네 개(기억, 증거, 전에 한 말, 대답), 한도, 대답 검사
      detective.py   「목격자」의 형사 에이전트
      witness_minds.py, village_minds.py   목격자 네 사람과 마을 이웃의 기억과 마음
      moves.py       얘기가 끝난 뒤 누가 누구에게 알리고, 누가 나를 찾아올지
      rise.py        「수상한 마을」의 마지막 저녁상
      mind.py        발표용 「AI 생각 과정」 화면
      limit.py       공개 게임의 하루 AI 횟수 제한
      psych.py       인물의 마음 상태
      llm.py         Claude 호출 / 도구를 쓰는 반복 / MockLLM
      days.py        「상장 전야」 2일차부터 결말까지, 「수상한 마을」 전체의 진행
      memory.py      ChromaDB: 인물 기억(신념 가중 검색) + 사내 문서(하이브리드 검색)
      witness.py     「기억을 잃은 목격자」: /api/w/* (떠올리기 검색, 장, 최후의 진술, 결말)
      rules.py       행동력, 단서, 들이밀기 판정, 공개 기준, 하루 끝 — 사람이 정한 규칙
      search.py      게임 속 노트북 검색: 문서(잠긴 것은 제목만) + 지금까지 들은 증언
      state.py       게임 상태 + SQLite 저장
      slots.py       저장 칸: /api/slots (0 자동 저장, 1~5 직접 저장한 순간의 복사본)
    content/         사건의 진실·인물·단서·문서 (사람이 쓰고 LLM은 못 바꿈). 목격자는 content/witness/, 마을은 content/village/, 글은 content/lang/
    evals/           진짜 AI 대답 시험과 결과
    tests/
  frontend/
    index.html, css/ui.css
    js/main.js       전체 흐름 (오프닝 → 타이틀 → 수사 → 부검 전화 → 1일차 끝)
    js/office3d/     Three.js 로 그리는 장소들 (사무실, 로비, 국밥집, 병실, 마을)
    js/scenes/       Phaser 4 장면 (사무실, 심문실)
    js/days.js       2일차부터의 장면 · js/village/ 「수상한 마을」의 방, 가방, 소리
    js/witness/      「기억을 잃은 목격자」의 흐름, 떠올리기, 기억 재생, 수첩, 첫 화면
    js/ui/           대화창, 수첩, 노트북, AI 패널, 연출, 저장 칸(slots), 환경설정(options), 지난 대화(log)
    js/save.js       자동 저장과 저장 칸 · js/settings.js 환경설정 값
    js/audio.js      Web Audio 합성 효과음·배경음
    vendor/phaser.min.js (4.3.0), assets/ (도트, 초상화, Galmuri 글꼴 OFL)
```

## 설계 원칙

- **진실은 고정, 말투만 AI.** 누가 무엇을 했는지는 `content/`에 고정. LLM은 정해진 사실 안에서 무엇을 찾아볼지, 어떻게 말할지, 감정과 신뢰 변화를 정한다.
- **비밀 누설 방지.** 공개 기준이 안 된 사실의 키워드가 대사에 나오면 검증 단계가 막고 한 번 다시 생성, 그래도 안 되면 대본 대사.
- **거짓말과 환각을 가른다.** 거짓말은 사람이 써 둔 것만 할 수 있다. 구체적인 사실은 출처를 대야 하고, 자료에 없는 시각, 숫자, 이름, 장소는 막는다.
- **공정한 모순.** NPC가 할 거짓말과 그걸 깨는 증거는 규칙으로 정해 두고, 판정도 코드가 한다.
- **API 장애에도 게임은 계속.** 오류가 나면 대본 대사로 넘어간다.
