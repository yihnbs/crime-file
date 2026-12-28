# 상장 전야 첫 플레이 가능 조각 (1~2단계) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 브라우저에서 오프닝 통화 → 1일차 사무실 탐색 → 노트북 검색(VectorDB) → NPC 3명(수아·대표·순자)과 Claude Agent 대화 → 대표 거짓말 들이밀기(첫 승리) → 부검 전화(반전 1)까지 플레이된다.

**Architecture:** Python FastAPI 백엔드가 게임 상태(SQLite), 진실·단서 데이터(JSON), 기억과 문서(ChromaDB)를 갖고, NPC 한 턴을 LangGraph 그래프(기억 검색 → 공개 가능 사실 계산 → Claude 생성 → 검증 → 상태 반영)로 처리한다. 프런트는 Phaser 4 캔버스(맵·이동·조사)와 DOM 오버레이(대화창·수첩·노트북·AI 패널)로 나눈다. 키가 없으면 mock LLM이 대본 응답을 돌려줘서 항상 플레이·테스트된다.

**Tech Stack:** Python 3.10 (conda env fintech), FastAPI + uvicorn, LangGraph, ChromaDB + fastembed(다국어 임베딩), SQLite(sqlite3), anthropic SDK (`claude-opus-5-5`, effort low, structured output), Phaser 4.3.0 (vendored), Galmuri 글꼴, pytest.

**Spec:** `스토리보드_v2.md` (장면 0~7, 단서 K1·K2·K6·T1, 이론 대응표), `스토리_v2.md` (인물·진실·타임라인), `기획서.md` 8장 (Agent 흐름)

## Global Constraints

- 위치: 코드 전부 `game/` 아래. 백엔드 `game/backend/`, 프런트 `game/frontend/`, 테스트 `game/backend/tests/`
- API 키는 `game/.env`의 `ANTHROPIC_API_KEY` (또는 SDK 기본 자격 증명). `.env`는 `.gitignore`. 키가 없으면 `LLM_MODE=mock`으로 자동 전환
- 모델: `claude-opus-5-5` 기본, 환경변수 `WHITEOUT_MODEL`로 교체. `output_config.effort="low"`. thinking 파라미터 보내지 않음. prefill 금지
- 진실·단서·거짓말 내용은 JSON에 고정. LLM은 대사, 감정, 행동 유형, 게이지 변화만 정함. 공개 기준 안 된 비밀을 말하면 검증에서 걸러 재생성 1회, 그래도 실패하면 대본 대사
- AI 패널에는 감정, 행동 유형(답함/둘러댐/인정/침묵), 게이지 변화, 기억 검색 건수만. 비밀 내용과 "거짓말" 표시는 보내지 않음
- 행동력: 하루 6. 조사 1, 묻기 1(대화 세션 하나 = 질문·들이밀기 3번까지), 들이밀기 0, 검색 0(하루 10회), 영장 1, 이동 0
- 화면 기준 320×180 픽셀을 4배(1280×720)로, 이미지 스무딩 끔. 글꼴 Galmuri
- 대사·UI 문구는 한국어, NPC 대사는 3문장 이하

## Review Focus

1. **자유 입력으로 비밀 캐기** ("범인 누구예요?", "다 알아요 털어놔요"): NPC가 공개 기준 안 된 비밀(살인, AI 음성, 봇 서버)을 말하지 않는다 → Task 4 `test_validator_blocks_unrevealed_secret_keyword`
2. **틀린 증거 들이밀기** (대표 진술에 무관한 증거): 모순 연출 없이 "그게 무슨 상관이죠?" 류 반응, 의심도만 소폭 변화 → Task 3 `test_present_wrong_evidence_is_not_contradiction`
3. **행동력 0에서 행동 시도**: 서버가 거절하고 상태 불변, 화면에 "오늘은 더 움직일 수 없다" → Task 3 `test_action_rejected_when_no_ap`
4. **Claude 호출 실패·거절** (네트워크 오류, refusal, JSON 깨짐): 게임이 멈추지 않고 대본 대사로 이어짐 → Task 4 `test_llm_error_falls_back_to_script`
5. **같은 단서 중복 획득/새로고침**: 수첩에 중복 없이 한 번만, 세션 ID로 상태 복원 → Task 3 `test_clue_added_once`, Task 2 `test_state_roundtrip`

---

### Task 1: 프로젝트 뼈대와 콘텐츠 데이터

**Files:**
- Create: `game/backend/requirements.txt`, `game/.env.example`, `game/.gitignore`, `game/README.md`
- Create: `game/backend/app/__init__.py`, `game/backend/app/content.py`
- Create: `game/backend/content/characters.json`, `clues.json`, `objects.json`, `docs.json`, `scenes.json`
- Test: `game/backend/tests/test_content.py`

**Interfaces:**
- Produces: `load_content() -> Content` (dataclass: `characters: dict[str, dict]`, `clues: dict[str, dict]`, `objects: dict[str, dict]`, `docs: list[dict]`, `scenes: dict`)
- characters.json 인물별 필드: `id, name, role, persona, speech_style, tells, memories[{text, importance(1~5), belief_align(-1~1)}], facts[{id, text, keywords[], reveal: {always|trust_gte|after_clue|after_contradiction}}], lies[{id, topic, statement, contradicted_by[clue ids], on_contradiction_reveals fact id}], scripted{greeting, fallback, deflect}`
- clues.json: `K1, K2, K6, T1, P1(주차 기록)` + 플레이어 증언 메모용 `testimony` 항목은 런타임 생성
- docs.json 문서: `id, type(mail|chat|log|news|notice|record), title, body, date, locked(bool), unlock("warrant"|null), clue(id|null)`. 25개 이상, 주차 기록·출입 기록·뉴스·사내 메일·단톡 일부 포함

- [ ] **Step 1: 테스트** `test_every_lie_contradicted_by_existing_clue`, `test_fact_keywords_nonempty_for_secrets`, `test_docs_have_unique_ids_and_25_plus`, `test_three_npcs_present` (sua, boss, sunja)
- [ ] **Step 2: 실패 확인** `cd game/backend && python -m pytest tests/test_content.py -v` → FAIL (모듈 없음)
- [ ] **Step 3: requirements 설치, JSON 작성, `load_content` 구현.** 대표 거짓말: topic "어젯밤 행적", statement "집에서 쉬었습니다", contradicted_by ["P1"], on_contradiction_reveals "boss_hangang". 수아 tell: 묻지 않은 영수증 먼저 제시
- [ ] **Step 4: 통과 확인** 같은 명령 → PASS

### Task 2: 게임 상태와 저장

**Files:**
- Create: `game/backend/app/state.py`
- Test: `game/backend/tests/test_state.py`

**Interfaces:**
- Produces: `GameState` (pydantic: `sid, day=1, ap=6, searches_left=10, phase("opening"|"day"|"evening"|"end"), clues: list[str], testimonies: list[{id,npc,text,lie_id|None}], npc: dict[str, {trust:int, suspicion:int, emotion:str, contradicted: list[str], revealed: list[str]}], flags: dict, log: list[dict]}`; `new_state() -> GameState`; `Store(path).save(state)`, `Store.load(sid) -> GameState|None` (SQLite 테이블 `sessions(sid TEXT PRIMARY KEY, json TEXT)`)
- 초기값: trust 수아 55, 대표 40, 순자 30 / suspicion 전원 10

- [ ] **Step 1: 테스트** `test_new_state_defaults` (ap 6, day 1, phase "opening"), `test_state_roundtrip`
- [ ] **Step 2~4:** 실패 확인 → 구현 → 통과 (`python -m pytest tests/test_state.py -v`)

### Task 3: 규칙 엔진 (행동력, 조사, 단서, 들이밀기)

**Files:**
- Create: `game/backend/app/rules.py`
- Test: `game/backend/tests/test_rules.py`

**Interfaces:**
- Consumes: `Content`, `GameState`
- Produces: `spend(state, kind) -> None` (raise `NoAP`), `investigate(state, content, object_id) -> {text, clue_id|None}`, `add_clue(state, clue_id) -> bool`, `check_present(content, npc_id, testimony, clue_id) -> {contradiction: bool, lie_id|None, reveals_fact|None}`, `allowed_facts(content, state, npc_id) -> list[fact]`, `maybe_end_day(state) -> event|None` (AP 0 또는 플래그 `boss_contradicted` 이후 대화 종료 시 → `{"type":"autopsy_call"}` 하고 K2 추가, phase "evening")
- 비용: investigate 1, talk 1(세션 시작 시), present 0, search 0, warrant 1

- [ ] **Step 1: 테스트** `test_action_rejected_when_no_ap`(ap 0에서 investigate → NoAP, state 불변), `test_clue_added_once`, `test_present_parking_contradicts_boss_home`(testimony lie_id "boss_home" + P1 → contradiction True, reveals "boss_hangang"), `test_present_wrong_evidence_is_not_contradiction`, `test_allowed_facts_respects_trust`, `test_autopsy_after_boss_contradiction`
- [ ] **Step 2~4:** 실패 → 구현 → 통과

### Task 4: LLM 클라이언트와 NPC Agent 그래프

**Files:**
- Create: `game/backend/app/llm.py`, `game/backend/app/memory.py`, `game/backend/app/npc_agent.py`
- Test: `game/backend/tests/test_npc_agent.py`

**Interfaces:**
- Produces:
  - `NpcReply` (pydantic, structured output 스키마): `action: Literal["answer","deflect","lie","admit","silent"]`, `line: str`, `emotion: str`(인물별 허용 표정 id 중 하나), `trust_delta: int(-10~10)`, `suspicion_delta: int(-10~15)`, `reveals: list[str]`, `thought: str`
  - `LLM.reply(system: str, prompt: str) -> NpcReply` — mode "claude": `client.messages.parse(model, max_tokens=2000, output_config={"effort":"low"}, system=[{..., cache_control ephemeral}], messages=[...], output_format=NpcReply)`, `stop_reason=="refusal"`이면 `LLMError`. mode "mock": 인물 scripted 대사로 결정적 응답
  - `Memory(content, persist_dir)`: 인물별 컬렉션 `mem_<npc>` 시드, `recall(npc, query, k=4) -> list[{text, score}]` 점수 = 0.6·관련성 + 0.2·중요도/5 + 0.2·(신념일치 × belief_weight[npc]), `remember(npc, text)`; 문서 컬렉션 `docs`
  - `run_npc_turn(content, state, memory, llm, npc_id, player_text, present: {testimony_id, clue_id}|None) -> TurnResult{reply: NpcReply, panel: {emotion, action, trust_delta, suspicion_delta, memories_used:int}, new_testimonies, contradiction: bool}` — LangGraph `StateGraph` 노드: `recall → rules → generate → validate → commit`, validate 실패 시 generate로 1회 복귀
- validate 규칙: `reveals ⊆ allowed_facts`, line에 미공개 fact의 keywords 포함 시 실패, emotion이 허용 목록 밖이면 "normal"
- 임베딩: fastembed `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (지원 목록에 없으면 `intfloat/multilingual-e5-small`), 테스트는 `FakeEmbedder`(문자 n-gram 해시) 주입

- [ ] **Step 1: 테스트** `test_validator_blocks_unrevealed_secret_keyword`(가짜 LLM이 "AI 음성" 포함 대사 2번 → 최종 대사는 scripted.deflect), `test_llm_error_falls_back_to_script`, `test_contradiction_turn_reveals_fact_and_sets_flag`(대표 + P1 → state.npc.boss.contradicted에 "boss_home", flags.boss_contradicted True), `test_recall_ranks_belief_aligned_memory_first_for_sunja`, `test_panel_has_no_secret_text`
- [ ] **Step 2~4:** 실패 → 구현 → 통과
- [ ] **Step 5: 실제 키 스모크** (키 있을 때만) `python -m app.smoke` → 수아 인사 한 턴 출력, 응답 시간 표시

### Task 5: API

**Files:**
- Create: `game/backend/app/main.py`, `game/backend/app/search.py`
- Test: `game/backend/tests/test_api.py`

**Interfaces:**
- Produces (JSON): `POST /api/new → {sid, state}` · `GET /api/state?sid=` · `POST /api/investigate {sid, object} → {text, clue, state, event}` · `POST /api/talk {sid, npc, text?, choice?, present?} → {line, emotion, choices[], panel, state, event, contradiction}` · `POST /api/search {sid, query} → {results[{id,title,snippet,type,locked}], state}` · `POST /api/open_doc {sid, doc} → {doc, clue, state}` · `POST /api/warrant {sid, doc} → {state}` · 정적 파일 `/` → `game/frontend/`
- search: `docs` 컬렉션 top 6, locked 문서는 제목만·본문 숨김, searches_left 차감

- [ ] **Step 1: 테스트** (TestClient, mock LLM, FakeEmbedder) `test_new_and_state`, `test_search_hides_locked_body`, `test_open_parking_doc_gives_P1`, `test_talk_flow_boss_first_win`, `test_search_limit`
- [ ] **Step 2~4:** 실패 → 구현 → 통과

### Task 6: 맵 캐릭터 도트

**Files:**
- Create: `design/art_v2/sprites.py` → `design/art_v2/out/spr_{det,sua,boss,sunja,jiho}.png` (16×24, 아래·옆·위 3프레임씩 시트 48×72), 결과를 `game/frontend/assets/`로 복사
- 그림체: 초상화 일러스트와 같은 옷 색(형사 베이지 코트, 수아 크림 카디건+파란 목걸이줄, 대표 네이비 재킷+검은 터틀넥, 순자 하늘색+초록 앞치마, 지호 회색 후드+빨간 헤드폰), 치비 눈(검은 2px + 흰 하이라이트)

- [ ] **Step 1:** 스크립트 실행 → 미리보기 `out/preview_sprites.png` 확인 (밤 사무실 배경 위 5명)

### Task 7: 프런트엔드

**Files:**
- Create: `game/frontend/index.html`, `css/ui.css`, `js/main.js`(Phaser 설정), `js/scenes/OfficeScene.js`, `js/ui/dialog.js`, `js/ui/notebook.js`, `js/ui/laptop.js`, `js/ui/panel.js`, `js/ui/opening.js`, `js/api.js`, `js/audio.js`, `vendor/phaser.min.js`(4.3.0), `assets/`(office_bg/fg, 스프라이트, portraits_game 사본, 글꼴)
- 흐름: 오프닝(검은 화면 타자 효과, 전화 노이즈) → 타이틀 → OfficeScene(WASD/방향키, 충돌 사각형, 가까운 오브젝트·인물에 "Space 조사/대화" 표시) → 대화창(초상화 일러스트 + 대사 타자 효과 + 선택지 3개 + 자유 입력 + "들이밀기" 버튼 → 수첩에서 증언·증거 선택) → 모순이면 화면 흔들림 + "모순 발견!" → 노트북(HUD 버튼, 검색창·결과·문서 열기·영장 신청) → AP 0 또는 대표 첫 승리 후 저녁 전화 연출(반전 1) → "2일차는 다음 업데이트" 화면
- HUD: 날짜 D-3, 행동력 ●●●●●●, 수첩·노트북 버튼, 오른쪽 AI 패널(접기 가능)
- 효과음: Web Audio로 합성(전화벨, 타자, 발견, 모순 쾅, 심장박동). 외부 음원 없음

- [ ] **Step 1:** `cd game/backend && uvicorn app.main:app --port 8000` → 브라우저 `http://localhost:8000`
- [ ] **Step 2:** Playwright 스모크(가능하면): 오프닝 넘기기 → 사무실 로드 → 노트북에서 "주차" 검색 → 결과 1개 이상 → 콘솔 에러 0
- [ ] **Step 3:** 수동 플레이: 대표에게 P1 들이밀기 → 모순 연출 → 부검 전화

### Task 8: 마무리

- [ ] `game/README.md`: 설치(`pip install -r requirements.txt`), 키 설정(`.env`), 실행, mock 모드, 폴더 구조
- [ ] 전체 테스트 `python -m pytest -q` PASS
