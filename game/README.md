# 크라임 파일 (whiteout, 임시 이름) — AI Agent 추리 게임

여러 사건 가운데 하나를 골라 푸는 웹 추리 게임.

- **상장 전야**: 핀테크 상장 72시간 전, 재무이사가 죽었다. 형사가 되어 증거를 모으고 거짓말하는 NPC를 무너뜨린다. (1일차까지)
- **기억을 잃은 목격자**: 병실에서 깨어난 유일한 목격자가 된다. 떠오르는 말을 직접 치면 VectorDB가 뜻이 가까운 기억을 찾아 준다. (결말 3개까지)
- **수상한 마을**: 만드는 중

NPC는 LangGraph로 짠 AI Agent(기억 검색 → 규칙 → 생성 → 검증 → 반영)로 움직이고, 기억과 사내 문서는 VectorDB(ChromaDB)에 있다.

## 실행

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
| `WHITEOUT_MODEL` | 지금 `claude-haiku-5-5`(싸다, 개발용). 발표 때 더 좋은 말투가 필요하면 `claude-opus-5-5` |
| `LLM_MODE` | `auto`(키 있으면 Claude) · `mock` · `claude` |

`.env`는 git에 올라가지 않는다.

## 조작

방향키/WASD 이동 · Space 조사·대화·넘기기 · N 수첩 · L 노트북 · P AI 패널 · Esc 메뉴·닫기

기억을 잃은 목격자: 방향키 이동 · Space 조사·대화 · R 떠올리기 · N 수첩 · P AI 패널

## 테스트

```bash
cd game/backend && python -m pytest -q
```

테스트는 mock LLM과 가짜 임베딩으로 돌아서 키나 인터넷 없이 된다.

## 구조

```
game/
  backend/
    app/
      main.py        FastAPI: /api/new, state, investigate, talk, search, open_doc, warrant, scene
      npc_agent.py   NPC Agent (LangGraph: recall → rules → generate → validate → commit)
      llm.py         Claude 호출(구조화 출력) / MockLLM
      memory.py      ChromaDB: 인물 기억(신념 가중 검색) + 사내 문서(하이브리드 검색)
      witness.py     「기억을 잃은 목격자」: /api/w/* (떠올리기 검색, 장, 최후의 진술, 결말)
      rules.py       행동력, 단서, 들이밀기 판정, 공개 기준, 하루 끝 — 사람이 정한 규칙
      search.py      게임 속 노트북 검색 (잠긴 문서는 제목만)
      state.py       게임 상태 + SQLite 저장
    content/         사건의 진실·인물·단서·문서 (사람이 쓰고 LLM은 못 바꿈). 목격자 사건은 content/witness/
    tests/
  frontend/
    index.html, css/ui.css
    js/main.js       전체 흐름 (오프닝 → 타이틀 → 수사 → 부검 전화 → 1일차 끝)
    js/scenes/OfficeScene.js   Phaser 4 맵
    js/witness/      「기억을 잃은 목격자」의 흐름, 떠올리기, 기억 재생, 수첩, 첫 화면
    js/ui/           대화창, 수첩, 노트북, AI 패널, 연출
    js/audio.js      Web Audio 합성 효과음·배경음
    vendor/phaser.min.js (4.3.0), assets/ (도트, 초상화, Galmuri 글꼴 OFL)
```

## 설계 원칙

- **진실은 고정, 말투만 AI.** 누가 무엇을 했는지는 `content/`에 고정. LLM은 정해진 사실 안에서 말투와 감정, 신뢰 변화만 정한다.
- **비밀 누설 방지.** 공개 기준이 안 된 사실의 키워드가 대사에 나오면 검증 단계가 막고 한 번 다시 생성, 그래도 안 되면 대본 대사.
- **공정한 모순.** NPC가 할 거짓말과 그걸 깨는 증거는 규칙으로 정해 두고, 판정도 코드가 한다.
- **API 장애에도 게임은 계속.** 오류가 나면 대본 대사로 넘어간다.
