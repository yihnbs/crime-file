"""게임 상태와 SQLite 저장."""
import json
import sqlite3
import uuid
from pathlib import Path

from pydantic import BaseModel, Field

from .content import Content
from .psych import init_psych


class NpcState(BaseModel):
    trust: int
    suspicion: int
    emotion: str = "normal"
    contradicted: list[str] = Field(default_factory=list)
    revealed: list[str] = Field(default_factory=list)
    history: list[dict] = Field(default_factory=list)  # 최근 대화 [{who, text}]
    psych: dict = Field(default_factory=dict)          # 체면, 기억 오염도 등 (app/psych.py)


class Testimony(BaseModel):
    id: str
    npc: str
    text: str
    lie_id: str | None = None


class GameState(BaseModel):
    sid: str
    day: int = 1
    searches_left: int = 10
    phase: str = "opening"  # opening | day | evening | end
    clues: list[str] = Field(default_factory=list)
    testimonies: list[Testimony] = Field(default_factory=list)
    npc: dict[str, NpcState] = Field(default_factory=dict)
    flags: dict = Field(default_factory=dict)
    warrants: list[str] = Field(default_factory=list)
    talk_session: dict | None = None  # {"npc": id} 낮에 말을 걸고 있는 사람. 이어서 물으면 인사를 다시 안 한다
    interrogated: dict[str, str] = Field(default_factory=dict)  # {"1": npc} 하루 한 번
    interro: dict | None = None       # 진행 중인 심문 {"npc": id, "left": 5}
    log: list[dict] = Field(default_factory=list)
    # 2일차부터 (app/days.py). 기본값이 있어서 옛 저장도 그대로 열린다
    beat: str = ""                    # 지금 토막. 1일차에는 비어 있다
    at: int = 0                       # 장면에서 몇 번째 줄까지 왔나
    chose: list | None = None         # 방금 고른 답 [줄, 답]. 딸린 말을 아직 안 봤다
    miss: int = 0                     # 이 물음에 몇 번 틀렸나
    # 생명칸 (app/lives.py)
    lives: int = 5
    dawn: str | None = None           # 오늘(목격자는 이 장)의 처음. 「오늘 처음부터」가 여기로 돌아간다
    check: str | None = None          # 대결 바로 앞
    # 되돌아보기 (app/lookback.py, app/closing.py). 되돌아가도 안 지워지고, 결말을 보기 전에는 화면으로 안 나간다
    notes: list[dict] = Field(default_factory=list)      # 고른 것과 들은 말, 일어난 차례로 [{key, value, ...}]
    nights: dict = Field(default_factory=dict)           # 하루 마감에 인물끼리 나눈 말 {토막: {talks, asked}}
    mark: str | None = None           # mark 가 달린 토막에 들어선 순간의 판. 끝 화면에서 여기로 되돌아간다


def new_state(content: Content) -> GameState:
    npcs = {
        nid: NpcState(trust=ch["init"]["trust"], suspicion=ch["init"]["suspicion"], psych=init_psych(ch))
        for nid, ch in content.characters.items()
    }
    return GameState(sid=uuid.uuid4().hex[:12], npc=npcs, clues=["CALL"], flags={"when": {}})


def stamp(s: GameState) -> None:
    """새로 얻은 것마다 때를 찍는다: {종류:이름: [날, 때, 장면, 심문 중인가]}. 수첩과 노트북이 쓴다 (records.py)"""
    if s.flags.get("case") == "witness":
        return
    keys = [*(f"c:{c}" for c in s.clues), *(f"t:{t.id}" for t in s.testimonies), *(f"q:{q}" for q in s.flags.get("searched", [])), *(f"d:{d}" for d in s.flags.get("read", []))]
    if "when" not in s.flags:                             # 이 기능이 생기기 전의 판. 이미 가진 것은 때를 모른다
        s.flags["when"] = dict.fromkeys(keys)
    for k in keys:
        s.flags["when"].setdefault(k, [s.day, s.phase, s.beat, bool(s.interro)])


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS sessions (sid TEXT PRIMARY KEY, json TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS casefiles (sid TEXT PRIMARY KEY, json TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS slots (n INTEGER PRIMARY KEY, sid TEXT NOT NULL, json TEXT NOT NULL)")

    def save(self, state: GameState) -> None:
        stamp(state)
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT OR REPLACE INTO sessions (sid, json) VALUES (?, ?)",
                       (state.sid, state.model_dump_json()))

    def load(self, sid: str) -> GameState | None:
        with sqlite3.connect(self.path) as db:
            row = db.execute("SELECT json FROM sessions WHERE sid = ?", (sid,)).fetchone()
        return GameState.model_validate_json(row[0]) if row else None

    def delete(self, sid: str) -> None:
        with sqlite3.connect(self.path) as db:
            db.execute("DELETE FROM sessions WHERE sid = ?", (sid,))
            db.execute("DELETE FROM casefiles WHERE sid = ?", (sid,))

    # 형사의 사건철 (app/detective.py). 내가 노는 동안 뒤에서 적히므로 판과 따로 둔다. 같이 두면 늦게 저장한 쪽이 덮어쓴다
    def put_casefile(self, sid: str, file: dict) -> None:
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT OR REPLACE INTO casefiles (sid, json) VALUES (?, ?)", (sid, json.dumps(file, ensure_ascii=False)))

    def casefile(self, sid: str) -> dict | None:
        with sqlite3.connect(self.path) as db:
            row = db.execute("SELECT json FROM casefiles WHERE sid = ?", (sid,)).fetchone()
        return json.loads(row[0]) if row else None

    # 저장 칸 (app/slots.py). json 에는 서 있던 자리, 본 물건, 저장한 때가 들어간다
    def put_slot(self, n: int, sid: str, extra: dict) -> None:
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT OR REPLACE INTO slots (n, sid, json) VALUES (?, ?, ?)", (n, sid, json.dumps(extra, ensure_ascii=False)))

    def drop_slot(self, n: int) -> None:
        with sqlite3.connect(self.path) as db:
            db.execute("DELETE FROM slots WHERE n = ?", (n,))

    def slots(self) -> dict[int, dict]:
        with sqlite3.connect(self.path) as db:
            rows = db.execute("SELECT n, sid, json FROM slots ORDER BY n").fetchall()
        return {n: {"sid": sid, **json.loads(extra)} for n, sid, extra in rows}
