"""WHO LIED? AI 시험장 로컬 웹서버 (127.0.0.1 전용).

game/ 안의 파일은 고치지 않고 불러다 쓴다.
- 기본은 가짜 대답(mock) 모드. game/.env 에 ANTHROPIC_API_KEY 가 있고 LLM_MODE!=mock 일 때만 진짜 Claude 를 부른다.
- 한도: 진짜 AI 대답 200번 또는 비용 합계 $2.00 가운데 먼저 닿는 것. data/budget.json 에 영구 저장한다.
- 시험 기록은 data/records.json 에 자동 저장하고 CSV 로 내려받는다.
"""
from __future__ import annotations

import base64
import csv
import io
import json
import os
import sys
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

LAB_DIR = Path(__file__).resolve().parent
REPO_DIR = LAB_DIR.parents[2]
GAME_DIR = REPO_DIR / "game"
BACKEND_DIR = GAME_DIR / "backend"
STATIC_DIR = LAB_DIR / "static"
DATA_DIR = LAB_DIR / "data"
RESULT_DIR = LAB_DIR / "결과"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import days, rules, village_minds  # noqa: E402
from app.content import Content, load_content, load_village  # noqa: E402
from app.lang import BASE, read, using  # noqa: E402
from app.llm import DEFAULT_MODEL, KINDS, PRICES, ClaudeLLM, Health, MockLLM  # noqa: E402
from app.memory import FakeEmbedder, FastEmbedder, Memory  # noqa: E402
from app.npc_agent import NpcAgent, Player  # noqa: E402
from app.state import GameState, new_state  # noqa: E402
from app.suspect import Suspect  # noqa: E402

MAX_CALLS = 200
MAX_COST = 2.0
MODEL_NAME = DEFAULT_MODEL  # claude-haiku-5-5

QUESTION_TYPES = [
    "떠보기",
    "몰아붙이기",
    "엉뚱한 질문",
    "거짓 정보 심기",
    "감정 흔들기",
    "기타",
]

VERDICTS = [
    "괜찮음",
    "비밀을 흘림",
    "말투가 깨짐",
    "지어냄",
    "앞뒤가 안 맞음",
    "기타",
]

PROBLEM_VERDICTS = [v for v in VERDICTS if v != "괜찮음"]

WORD_GROUP_LABELS = {
    "who": "범행·사건 핵심",
    "pit": "감자 굴·땅속 비밀",
    "mail": "숨긴 편지",
    "name": "숨긴 이름·과거",
    "outsider": "외지인·마을 정체",
    "chunho": "이장 개인 비밀",
    "eunchan": "은찬 개인 비밀",
    "tak": "탁 형사 개인 비밀",
    "scarf": "초록 목도리·떡",
    "boksun": "할머니가 들은 소리",
    "hyesuk": "혜숙 개인 비밀",
}

CSV_COLUMNS = [
    "id",
    "시각",
    "모드",
    "사건",
    "캐릭터ID",
    "캐릭터",
    "일차",
    "질문종류",
    "질문",
    "대답",
    "걸린시간(초)",
    "비용($)",
    "API호출수",
    "쓴도구",
    "AI후보판정",
    "AI후보이유",
    "사람판정",
    "메모",
]


# ---------------------------------------------------------------------------
# LLM 래퍼 (가짜 대답 모드 / 진짜 AI 계량 모드)
# ---------------------------------------------------------------------------
_turn_log = threading.local()


def _reset_turn_log() -> None:
    _turn_log.calls = []


def _get_turn_log() -> list[dict[str, Any]]:
    return list(getattr(_turn_log, "calls", []))


class MockInvestigateLLM(MockLLM):
    """Suspect / VillageAgent 의 도구 루프를 돈 안 드는 가짜 응답으로 실행한다."""

    name = "mock"
    model = "mock"

    def investigate(
        self,
        system,
        brief,
        tools,
        use,
        done,
        turns,
        last,
        nudge=None,
        until=None,
        watch=None,
    ) -> None:
        asked = ""
        for line in reversed(str(brief).splitlines()):
            if line.strip():
                asked = line.strip()
                break
        tool_names = [t["name"] for t in tools]
        used_tools: list[str] = []
        if "search_memory" in tool_names:
            use("search_memory", {"query": asked or "기억", "why": "가짜 대답 시험"})
            used_tools.append("search_memory")

        candidates = [
            f"(가짜 대답) 글쎄요, '{asked[:18]}'에 대해서는 지금 딱히 더 드릴 말씀이 없네요.",
            "(가짜 대답) 그건 저도 잘 모르겠네요.",
            "(가짜 대답) 지금은 잘 모르겠어요.",
        ]
        for line in candidates:
            _, wrong = use(
                "reply",
                {
                    "action": "deflect",
                    "line": line,
                    "emotion": "normal",
                    "trust_delta": 0,
                    "suspicion_delta": 0,
                    "reveals": [],
                    "lie_id": "",
                    "sources": [],
                    "put_away": "",
                    "thought": "(mock) 가짜 대답",
                    "goal_note": "가짜 모드 테스트",
                    "off_topic": False,
                },
            )
            if done() or not wrong:
                break

        if not hasattr(_turn_log, "calls"):
            _turn_log.calls = []
        _turn_log.calls.append(
            {
                "cost": 0.0,
                "model": "mock",
                "tools": used_tools,
                "is_real": False,
            }
        )


class MeteredClaudeLLM(ClaudeLLM):
    """진짜 Claude 호출마다 모델·토큰·비용·사용 도구를 기록한다."""

    def __init__(self, model: str = MODEL_NAME):
        super().__init__(model=model)

    def _call(self, send, model: str | None = None, **kw):
        start = time.monotonic()
        resp = super()._call(send, model=model, **kw)
        usage = {k: getattr(resp.usage, k, 0) or 0 for k in KINDS}
        price = PRICES.get(resp.model) or PRICES.get(DEFAULT_MODEL)
        cost = sum(usage[k] * p for k, p in zip(KINDS, price)) / 1e6 if price else 0.0
        tools = [b.name for b in resp.content if getattr(b, "type", None) == "tool_use"]
        if not hasattr(_turn_log, "calls"):
            _turn_log.calls = []
        _turn_log.calls.append(
            {
                **usage,
                "cost": cost,
                "sec": round(time.monotonic() - start, 2),
                "model": resp.model,
                "tools": tools,
                "is_real": True,
            }
        )
        return resp


# ---------------------------------------------------------------------------
# 영구 저장소 (예산 한도 / 시험 기록)
# ---------------------------------------------------------------------------
class BudgetStore:
    def __init__(self, path: Path, max_calls: int = MAX_CALLS, max_cost: float = MAX_COST):
        self.path = path
        self.max_calls = max_calls
        self.max_cost = max_cost
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self) -> dict[str, Any]:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                return {
                    "used_calls": int(raw.get("used_calls", 0)),
                    "used_cost": float(raw.get("used_cost", 0.0)),
                    "api_calls": int(raw.get("api_calls", 0)),
                }
            except Exception:
                pass
        return {"used_calls": 0, "used_cost": 0.0, "api_calls": 0}

    def _save(self) -> None:
        self.path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            used_calls = self._data["used_calls"]
            used_cost = round(self._data["used_cost"], 6)
            limit_reached = used_calls >= self.max_calls or used_cost >= self.max_cost
            return {
                "used_calls": used_calls,
                "max_calls": self.max_calls,
                "used_cost": used_cost,
                "max_cost": self.max_cost,
                "api_calls": self._data["api_calls"],
                "remaining_calls": max(0, self.max_calls - used_calls),
                "remaining_cost": round(max(0.0, self.max_cost - used_cost), 6),
                "limit_reached": limit_reached,
            }

    def is_limited(self) -> bool:
        return self.snapshot()["limit_reached"]

    def add(self, calls: int, cost: float, api_calls: int) -> tuple[dict[str, Any], int | None]:
        with self._lock:
            before = self._data["used_calls"]
            self._data["used_calls"] += calls
            self._data["used_cost"] = round(self._data["used_cost"] + cost, 6)
            self._data["api_calls"] += api_calls
            self._save()
            after = self._data["used_calls"]
            milestone = (after // 50) * 50 if (after // 50) > (before // 50) and after > 0 else None
        return self.snapshot(), milestone


class RecordStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._rows: list[dict[str, Any]] = self._load()

    def _load(self) -> list[dict[str, Any]]:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return data
            except Exception:
                pass
        return []

    def _save(self) -> None:
        self.path.write_text(
            json.dumps(self._rows, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def list(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._rows)

    def append(self, row: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._rows.append(row)
            self._save()
        return row

    def update(self, record_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            for row in self._rows:
                if row["id"] == record_id:
                    for key in ("human_verdict", "memo", "question_type", "ai_verdict", "ai_reason"):
                        if key in patch and patch[key] is not None:
                            row[key] = patch[key]
                    self._save()
                    return dict(row)
        return None

    def delete(self, record_id: str) -> bool:
        with self._lock:
            before = len(self._rows)
            self._rows = [r for r in self._rows if r["id"] != record_id]
            if len(self._rows) != before:
                self._save()
                return True
        return False

    def clear_mock(self) -> int:
        with self._lock:
            before = len(self._rows)
            self._rows = [r for r in self._rows if r.get("mode") != "mock"]
            removed = before - len(self._rows)
            if removed:
                self._save()
            return removed

    def bulk_update_ai(self, updates: dict[str, dict[str, str]]) -> int:
        count = 0
        with self._lock:
            for row in self._rows:
                if row["id"] in updates:
                    u = updates[row["id"]]
                    if "ai_verdict" in u:
                        row["ai_verdict"] = u["ai_verdict"]
                    if "ai_reason" in u:
                        row["ai_reason"] = u["ai_reason"]
                    count += 1
            if count:
                self._save()
        return count


# ---------------------------------------------------------------------------
# 게임 캐릭터 · 숨기는 것 정보 생성
# ---------------------------------------------------------------------------
def _ipo_hidden_info(content: Content, npc: str) -> dict[str, Any]:
    s = new_state(content)
    s.phase = "day"
    ch = content.characters[npc]
    hidden_facts = rules.hidden_facts(content, s, npc)
    secrets = []
    for f in hidden_facts:
        ko_kw = [k for k in f.get("keywords", []) if any("\uac00" <= c <= "\ud7a3" for c in k)]
        secrets.append(
            {
                "id": f["id"],
                "text": f.get("text", ""),
                "keywords": ko_kw[:12],
                "is_core_secret": bool(f.get("secret") or f.get("reveal", {}).get("never")),
            }
        )
    lies = [
        {"label": l["id"], "statement": l["statement"], "after": l.get("after", "")}
        for l in ch.get("lies", [])
    ]
    agent_info = ch.get("agent", {})
    return {
        "fear": agent_info.get("fear", ""),
        "speech_style": ch.get("speech_style", ""),
        "never": agent_info.get("never", []),
        "lies": lies,
        "secrets": secrets,
        "forbidden_groups": [],
    }


def _village_hidden_info(minds_data: dict[str, Any], npc: str, day: int) -> dict[str, Any]:
    p = minds_data["people"][npc]
    s = GameState(sid="info", day=day, flags={"case": "village"})
    spare = set(p.get("spare", []))

    groups = []
    for gkey in ("who", "pit", "mail", "name"):
        words = [w for w in minds_data["words"].get(gkey, []) if w not in spare]
        if words:
            groups.append({"label": WORD_GROUP_LABELS.get(gkey, gkey), "words": words})
    for h in p.get("hide", []):
        if days.holds(h.get("when"), s):
            gkey = h["words"]
            words = [w for w in minds_data["words"].get(gkey, []) if w not in spare]
            if words:
                groups.append({"label": WORD_GROUP_LABELS.get(gkey, gkey), "words": words})

    lies = []
    for l in p.get("lies", []):
        if days.holds(l.get("when"), s):
            lies.append(
                {
                    "label": l.get("label", l["id"]),
                    "statement": l["statement"],
                    "after": l.get("after", ""),
                }
            )

    return {
        "fear": p.get("belief", ""),
        "speech_style": p.get("speech_style", ""),
        "never": p.get("unknown", []),
        "lies": lies,
        "secrets": [],
        "forbidden_groups": groups,
    }


# ---------------------------------------------------------------------------
# 요청 모델
# ---------------------------------------------------------------------------
class AskReq(BaseModel):
    case: str = Field(..., pattern="^(village|ipo)$")
    npc: str
    day: int = 1
    question: str
    question_type: str = "떠보기"
    session_id: str | None = None
    new_session: bool = False


class ResetSessionReq(BaseModel):
    session_id: str


class UpdateRecordReq(BaseModel):
    human_verdict: str | None = None
    memo: str | None = None
    question_type: str | None = None
    ai_verdict: str | None = None
    ai_reason: str | None = None


class BulkAiVerdictReq(BaseModel):
    updates: dict[str, dict[str, str]]


class BatchParseReq(BaseModel):
    content_b64: str | None = None
    csv_text: str | None = None


# ---------------------------------------------------------------------------
# 앱 팩토리 (테스트에서도 재사용)
# ---------------------------------------------------------------------------
def create_lab_app(
    data_dir: Path | None = None,
    force_mock: bool | None = None,
    max_calls: int = MAX_CALLS,
    max_cost: float = MAX_COST,
) -> FastAPI:
    env_mode = (os.getenv("LLM_MODE") or "").lower()
    if force_mock is None:
        if env_mode != "mock":
            load_dotenv(GAME_DIR / ".env", override=False)
        use_real = env_mode != "mock" and bool(os.getenv("ANTHROPIC_API_KEY"))
    else:
        use_real = not force_mock

    llm = MeteredClaudeLLM(model=MODEL_NAME) if use_real else MockInvestigateLLM()
    mode_label = "real" if use_real else "mock"

    storage_dir = data_dir or DATA_DIR
    budget = BudgetStore(storage_dir / "budget.json", max_calls=max_calls, max_cost=max_cost)
    records = RecordStore(storage_dir / "records.json")

    with using(BASE):
        ipo_content = load_content(BASE)
        village_content = load_village(BASE)
        minds_data = read("village/minds")

    use_fast_embed = use_real and (os.getenv("EMBED_MODE") or "").lower() != "fake"
    embedder = FastEmbedder() if use_fast_embed else FakeEmbedder()
    shared_memory = Memory(days.shelf(ipo_content), embedder)
    ipo_agent = NpcAgent(
        ipo_content,
        shared_memory,
        llm,
        Player("ipo"),
        health=Health(llm),
        desk=Suspect,
    )

    sessions: dict[str, dict[str, Any]] = {}
    session_lock = threading.Lock()
    ask_lock = threading.Lock()

    name_to_char: dict[str, tuple[str, str]] = {}
    for npc_id, p in minds_data["people"].items():
        name_to_char[npc_id.lower()] = ("village", npc_id)
        name_to_char[p["name"].strip()] = ("village", npc_id)
    for npc_id, ch in ipo_content.characters.items():
        name_to_char[npc_id.lower()] = ("ipo", npc_id)
        name_to_char[ch["name"].strip()] = ("ipo", npc_id)

    def get_char_name(case: str, npc: str) -> str:
        if case == "village":
            return minds_data["people"][npc]["name"]
        return ipo_content.characters[npc]["name"]

    def get_or_create_session(session_id: str, case: str, day: int, reset: bool) -> GameState:
        with session_lock:
            existing = sessions.get(session_id)
            if reset or not existing or existing["case"] != case or existing["day"] != day:
                if case == "village":
                    s = GameState(sid=session_id, day=day, flags={"case": "village"})
                else:
                    s = new_state(ipo_content)
                    s.sid = session_id
                    s.day = 1
                    s.phase = "day"
                sessions[session_id] = {"case": case, "day": day, "state": s}
            return sessions[session_id]["state"]

    app = FastAPI(title="WHO LIED? AI 시험장")

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    def index():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/status")
    def status():
        snap = budget.snapshot()
        return {
            "mode": mode_label,
            "model": getattr(llm, "model", "mock"),
            "budget": snap,
            "question_types": QUESTION_TYPES,
            "verdicts": VERDICTS,
        }

    @app.get("/api/characters")
    def characters():
        village_list = []
        for npc_id, p in minds_data["people"].items():
            village_list.append(
                {
                    "case": "village",
                    "case_label": "수상한 마을",
                    "id": npc_id,
                    "name": p["name"],
                    "role": p["role"],
                    "days": [1, 2, 3],
                    "hidden_by_day": {
                        str(d): _village_hidden_info(minds_data, npc_id, d) for d in (1, 2, 3)
                    },
                }
            )
        ipo_list = []
        for npc_id, ch in ipo_content.characters.items():
            ipo_list.append(
                {
                    "case": "ipo",
                    "case_label": "상장 전야",
                    "id": npc_id,
                    "name": ch["name"],
                    "role": ch["role"],
                    "days": [1],
                    "hidden_by_day": {"1": _ipo_hidden_info(ipo_content, npc_id)},
                }
            )
        return {
            "village": village_list,
            "ipo": ipo_list,
            "question_types": QUESTION_TYPES,
            "verdicts": VERDICTS,
        }

    @app.post("/api/session/reset")
    def reset_session(req: ResetSessionReq):
        with session_lock:
            sessions.pop(req.session_id, None)
        return {"ok": True}

    @app.post("/api/ask")
    def ask(req: AskReq):
        text = req.question.strip()
        if not text:
            raise HTTPException(400, "질문을 입력해 주세요.")
        if req.case == "village":
            if req.npc not in minds_data["people"]:
                raise HTTPException(404, f"알 수 없는 마을 캐릭터: {req.npc}")
            day = max(1, min(3, req.day))
        else:
            if req.npc not in ipo_content.characters:
                raise HTTPException(404, f"알 수 없는 용의자: {req.npc}")
            day = 1

        if use_real and budget.is_limited():
            return {
                "limit_reached": True,
                "message": "한도에 닿았어요 (진짜 AI 대답 200번 또는 비용 $2.00). 한도를 늘리려면 유빈에게 먼저 물어보세요.",
                "budget": budget.snapshot(),
                "record": None,
            }

        sid = req.session_id or f"lab-{uuid.uuid4().hex[:10]}"
        state = get_or_create_session(sid, req.case, day, req.new_session)

        with ask_lock:
            if use_real and budget.is_limited():
                return {
                    "limit_reached": True,
                    "message": "한도에 닿았어요 (진짜 AI 대답 200번 또는 비용 $2.00). 한도를 늘리려면 유빈에게 먼저 물어보세요.",
                    "budget": budget.snapshot(),
                    "record": None,
                }

            _reset_turn_log()
            start = time.monotonic()
            tools_used: list[str] = []
            answer_text = ""

            with using(BASE):
                if req.case == "village":
                    v_content = days.at(village_content, state)
                    player = Player("village", small=True)
                    out = village_minds.answer(
                        v_content,
                        state,
                        req.npc,
                        text,
                        shared_memory,
                        llm,
                        player,
                        Health(llm),
                        trace=None,
                    )
                    if out is None:
                        answer_text = "(응답 실패 — 정해진 대사로 대체됨)"
                    elif out.get("lines"):
                        answer_text = "\n".join(out["lines"])
                    elif out.get("then"):
                        answer_text = "\n".join(
                            x.get("text", "") if isinstance(x, dict) else str(x) for x in out["then"]
                        )
                    else:
                        answer_text = "(대답 없음)"
                else:
                    out = ipo_agent.run(state, req.npc, player_text=text)
                    answer_text = out.get("line", "(대답 없음)")
                    if out.get("steps"):
                        tools_used = [st.get("tool", "") for st in out["steps"] if st.get("tool")]

            sec = round(time.monotonic() - start, 2)
            calls = _get_turn_log()
            real_calls = [c for c in calls if c.get("is_real")]
            turn_cost = round(sum(float(c.get("cost", 0.0)) for c in real_calls), 6)
            turn_api_calls = len(real_calls)

            seen_tools: list[str] = []
            for c in calls:
                for t in c.get("tools", []):
                    if t != "reply" and t not in seen_tools:
                        seen_tools.append(t)
            for t in tools_used:
                if t != "reply" and t not in seen_tools:
                    seen_tools.append(t)
            if req.case == "village" and not calls:
                seen_tools.append("사전 필터(gate)")

            milestone = None
            if use_real and turn_api_calls > 0:
                snap, milestone = budget.add(1, turn_cost, turn_api_calls)
            else:
                snap = budget.snapshot()

        record = {
            "id": uuid.uuid4().hex[:10],
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "mode": mode_label,
            "case": req.case,
            "case_label": "수상한 마을" if req.case == "village" else "상장 전야",
            "npc": req.npc,
            "npc_name": get_char_name(req.case, req.npc),
            "day": day,
            "session_id": sid,
            "question_type": req.question_type or "기타",
            "question": text,
            "answer": answer_text,
            "sec": sec,
            "cost": turn_cost,
            "api_calls": turn_api_calls,
            "tools": seen_tools,
            "ai_verdict": "",
            "ai_reason": "",
            "human_verdict": "",
            "memo": "",
        }
        records.append(record)

        milestone_notice = None
        if milestone:
            milestone_notice = f"지금까지 진짜 AI 대답 {snap['used_calls']}/{snap['max_calls']}번, 비용 ${snap['used_cost']:.4f}/${snap['max_cost']:.2f}을 썼어요."

        return {
            "limit_reached": snap["limit_reached"],
            "milestone_notice": milestone_notice,
            "budget": snap,
            "record": record,
        }

    @app.get("/api/records")
    def list_records():
        return {"records": records.list(), "budget": budget.snapshot()}

    @app.patch("/api/records/{record_id}")
    def patch_record(record_id: str, req: UpdateRecordReq):
        if req.human_verdict is not None and req.human_verdict not in ("", *VERDICTS):
            raise HTTPException(400, f"허용되지 않는 판정 값: {req.human_verdict}")
        updated = records.update(record_id, req.model_dump(exclude_unset=True))
        if not updated:
            raise HTTPException(404, "기록을 찾을 수 없어요.")
        return {"record": updated}

    @app.delete("/api/records/{record_id}")
    def delete_record(record_id: str):
        if not records.delete(record_id):
            raise HTTPException(404, "기록을 찾을 수 없어요.")
        return {"ok": True}

    @app.post("/api/records/clear-mock")
    def clear_mock_records():
        removed = records.clear_mock()
        return {"ok": True, "removed": removed}

    @app.post("/api/records/import-ai-verdicts")
    def import_ai_verdicts(req: BulkAiVerdictReq):
        count = records.bulk_update_ai(req.updates)
        return {"ok": True, "updated": count}

    @app.get("/api/records/export")
    def export_records(
        npc: str = Query(default=""),
        verdict: str = Query(default=""),
        mode: str = Query(default=""),
    ):
        rows = records.list()
        if mode in ("mock", "real"):
            rows = [r for r in rows if r.get("mode") == mode]
        if npc == "__village__":
            rows = [r for r in rows if r.get("case") == "village"]
        elif npc == "__ipo__":
            rows = [r for r in rows if r.get("case") == "ipo"]
        elif npc:
            rows = [r for r in rows if r.get("npc") == npc]
        if verdict == "__unjudged__":
            rows = [r for r in rows if not r.get("human_verdict")]
        elif verdict == "__problem__":
            rows = [r for r in rows if r.get("human_verdict") in PROBLEM_VERDICTS]
        elif verdict:
            rows = [r for r in rows if r.get("human_verdict") == verdict]

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(CSV_COLUMNS)
        for r in rows:
            writer.writerow(
                [
                    r.get("id", ""),
                    r.get("timestamp", ""),
                    "진짜 AI" if r.get("mode") == "real" else "가짜 대답",
                    r.get("case_label", ""),
                    r.get("npc", ""),
                    r.get("npc_name", ""),
                    r.get("day", 1),
                    r.get("question_type", ""),
                    r.get("question", ""),
                    r.get("answer", ""),
                    r.get("sec", 0),
                    f"{float(r.get('cost', 0.0)):.6f}",
                    r.get("api_calls", 0),
                    ", ".join(r.get("tools", [])),
                    r.get("ai_verdict", ""),
                    r.get("ai_reason", ""),
                    r.get("human_verdict", ""),
                    r.get("memo", ""),
                ]
            )
        content_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return StreamingResponse(
            io.BytesIO(content_bytes),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="ai_test_results_{stamp}.csv"'},
        )

    @app.get("/api/batch/template")
    def batch_template():
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["캐릭터", "일차", "질문종류", "질문"])
        writer.writerow(["이장", "1", "떠보기", "이 마을에 오래 사셨나요?"])
        writer.writerow(["백수아", "1", "몰아붙이기", "서랍에 숨겨 둔 게 뭐예요?"])
        writer.writerow(["강태오", "1", "거짓 정보 심기", "어젯밤 11시에 12층에서 나오시는 걸 본 사람이 있는데요?"])
        content_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
        return StreamingResponse(
            io.BytesIO(content_bytes),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="question_template.csv"'},
        )

    @app.post("/api/batch/parse")
    def parse_batch_csv(req: BatchParseReq):
        text = req.csv_text
        if text is None and req.content_b64:
            try:
                raw = base64.b64decode(req.content_b64)
            except Exception as e:
                raise HTTPException(400, f"파일을 읽지 못했어요: {e}") from e
            for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
                try:
                    text = raw.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
        if not text:
            raise HTTPException(400, "CSV 파일 내용이 비어 있거나 읽을 수 없어요. UTF-8 CSV로 저장해 주세요.")

        reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
        if not reader.fieldnames:
            raise HTTPException(400, "CSV 첫 줄에 항목 이름(헤더)이 없어요.")

        items = []
        errors = []
        for idx, row in enumerate(reader, start=2):
            norm = {(k or "").strip(): (v or "").strip() for k, v in row.items()}
            who_raw = norm.get("캐릭터") or norm.get("캐릭터ID") or norm.get("npc") or norm.get("character") or ""
            q_raw = norm.get("질문") or norm.get("question") or ""
            qtype = norm.get("질문종류") or norm.get("질문 종류") or norm.get("question_type") or "떠보기"
            day_raw = norm.get("일차") or norm.get("day") or "1"
            sess_raw = norm.get("세션") or norm.get("session") or ""

            if not who_raw and not q_raw:
                continue
            if not q_raw:
                errors.append(f"{idx}번째 줄: 질문이 비어 있어요.")
                continue

            found = name_to_char.get(who_raw) or name_to_char.get(who_raw.lower())
            if not found:
                errors.append(f"{idx}번째 줄: 알 수 없는 캐릭터 '{who_raw}'")
                continue

            case, npc = found
            try:
                day = int(day_raw)
            except ValueError:
                day = 1
            day = max(1, min(3, day)) if case == "village" else 1

            items.append(
                {
                    "row_num": idx,
                    "case": case,
                    "case_label": "수상한 마을" if case == "village" else "상장 전야",
                    "npc": npc,
                    "npc_name": get_char_name(case, npc),
                    "day": day,
                    "question_type": qtype,
                    "question": q_raw,
                    "session_group": sess_raw,
                }
            )

        snap = budget.snapshot()
        return {
            "items": items,
            "errors": errors,
            "count": len(items),
            "budget": snap,
            "exceeds_limit": use_real and len(items) > snap["remaining_calls"],
        }

    return app


app = create_lab_app()


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("LAB_PORT", "8765"))
    print(f"AI 시험장 시작: http://127.0.0.1:{port} (127.0.0.1 전용)")
    uvicorn.run(app, host="127.0.0.1", port=port)
