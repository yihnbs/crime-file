"""인터넷 서버(Vercel)에서 돌릴 때만 쓰는 것들.

- 서버의 디스크는 언제든 비워진다. 그래서 저장은 모두 Postgres 에 둔다. 표는 app/state.py 의 것과 같다.
- 여러 사람이 같은 주소로 들어온다. 브라우저마다 쿠키로 번호를 하나 주고, 저장 칸을 그 번호별로 나눈다.
"""
import json
import re
import uuid
from contextvars import ContextVar

from psycopg_pool import ConnectionPool

from .state import GameState

COOKIE = "crimeboard"
YEAR = 60 * 60 * 24 * 365
who: ContextVar[str] = ContextVar("who", default="")

TABLES = (
    "CREATE TABLE IF NOT EXISTS sessions (sid TEXT PRIMARY KEY, json TEXT NOT NULL, at TIMESTAMPTZ NOT NULL DEFAULT now())",
    "CREATE TABLE IF NOT EXISTS slots (owner TEXT NOT NULL, n INTEGER NOT NULL, sid TEXT NOT NULL, json TEXT NOT NULL, PRIMARY KEY (owner, n))",
    "CREATE TABLE IF NOT EXISTS casefiles (sid TEXT PRIMARY KEY, json TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS notes (id TEXT PRIMARY KEY, npc TEXT NOT NULL, sid TEXT NOT NULL, text TEXT NOT NULL, importance INTEGER NOT NULL, seq BIGSERIAL)",
    "CREATE INDEX IF NOT EXISTS notes_sid ON notes (sid, npc)",
    "CREATE TABLE IF NOT EXISTS ai_calls (day DATE NOT NULL, owner TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, owner))",
)


class Visitor:
    """브라우저마다 번호 하나. 처음 온 브라우저에는 쿠키를 심는다."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        sent = "; ".join(v.decode("latin-1") for k, v in scope["headers"] if k == b"cookie")
        old = re.search(rf"(?:^|;\s*){COOKIE}=([0-9a-f]{{32}})(?:;|$)", sent)
        me = old[1] if old else uuid.uuid4().hex
        safe = "; Secure" if dict(scope["headers"]).get(b"x-forwarded-proto") == b"https" else ""

        async def give(message):
            if message["type"] == "http.response.start" and not old:
                line = f"{COOKIE}={me}; Path=/; Max-Age={YEAR}; HttpOnly; SameSite=Lax{safe}"
                message = {**message, "headers": [*message.get("headers", []), (b"set-cookie", line.encode())]}
            await send(message)

        was = who.set(me)
        try:
            await self.app(scope, receive, give)
        finally:
            who.reset(was)


class CloudStore:
    """app/state.py 의 Store 와 같은 일을 Postgres 로 한다. 인물이 새로 기억한 것(notes)도 여기 적는다."""

    def __init__(self, url: str):
        # prepare_threshold=None: 접속을 나눠 쓰는 주소(pooler)에서는 미리 준비한 문장이 안 통한다
        self.pool = ConnectionPool(url, min_size=0, max_size=4, max_idle=60, open=True, check=ConnectionPool.check_connection,
                                   kwargs={"prepare_threshold": None, "connect_timeout": 10})
        with self.pool.connection() as db:
            db.execute("SELECT pg_advisory_xact_lock(7310)")       # 서버 두 대가 같이 켜지며 표를 동시에 만들지 않게
            for t in TABLES:
                db.execute(t)

    def _do(self, sql: str, *args) -> None:
        with self.pool.connection() as db:
            db.execute(sql, args)

    def _get(self, sql: str, *args) -> list[tuple]:
        with self.pool.connection() as db:
            return db.execute(sql, args).fetchall()

    def save(self, state: GameState) -> None:
        self._do("INSERT INTO sessions (sid, json) VALUES (%s, %s) ON CONFLICT (sid) DO UPDATE SET json = EXCLUDED.json, at = now()",
                 state.sid, state.model_dump_json())

    def load(self, sid: str) -> GameState | None:
        rows = self._get("SELECT json FROM sessions WHERE sid = %s", sid)
        return GameState.model_validate_json(rows[0][0]) if rows else None

    def delete(self, sid: str) -> None:
        with self.pool.connection() as db:
            db.execute("DELETE FROM sessions WHERE sid = %s", (sid,))
            db.execute("DELETE FROM casefiles WHERE sid = %s", (sid,))

    def put_casefile(self, sid: str, file: dict) -> None:
        self._do("INSERT INTO casefiles (sid, json) VALUES (%s, %s) ON CONFLICT (sid) DO UPDATE SET json = EXCLUDED.json",
                 sid, json.dumps(file, ensure_ascii=False))

    def casefile(self, sid: str) -> dict | None:
        rows = self._get("SELECT json FROM casefiles WHERE sid = %s", sid)
        return json.loads(rows[0][0]) if rows else None

    def put_slot(self, n: int, sid: str, extra: dict) -> None:
        self._do("INSERT INTO slots (owner, n, sid, json) VALUES (%s, %s, %s, %s) ON CONFLICT (owner, n) DO UPDATE SET sid = EXCLUDED.sid, json = EXCLUDED.json",
                 who.get(), n, sid, json.dumps(extra, ensure_ascii=False))

    def drop_slot(self, n: int) -> None:
        self._do("DELETE FROM slots WHERE owner = %s AND n = %s", who.get(), n)

    def slots(self) -> dict[int, dict]:
        rows = self._get("SELECT n, sid, json FROM slots WHERE owner = %s ORDER BY n", who.get())
        return {n: {"sid": sid, **json.loads(extra)} for n, sid, extra in rows}

    def spend(self, owner: str) -> int:
        """AI 를 한 번 부른다고 적고, 오늘(한국 시각) 몇 번째인지 준다 (app/limit.py)"""
        return self._get("INSERT INTO ai_calls (day, owner, n) VALUES ((now() AT TIME ZONE 'Asia/Seoul')::date, %s, 1) "
                         "ON CONFLICT (day, owner) DO UPDATE SET n = ai_calls.n + 1 RETURNING n", owner)[0][0]

    # 인물이 새로 기억한 것 (app/memory.py 의 diary)
    def note(self, id: str, npc: str, sid: str, text: str, importance: int) -> None:
        self._do("INSERT INTO notes (id, npc, sid, text, importance) VALUES (%s, %s, %s, %s, %s)", id, npc, sid, text, importance)

    def notes(self, npc: str, sid: str) -> list[tuple]:
        return self._get("SELECT id, text, importance FROM notes WHERE sid = %s AND npc = %s ORDER BY seq", sid, npc)

    def copy_notes(self, old: str, new: str) -> None:
        self._do("INSERT INTO notes (id, npc, sid, text, importance) SELECT md5(id || %s), npc, %s, text, importance FROM notes WHERE sid = %s ORDER BY seq", new, new, old)

    def drop_notes(self, sid: str) -> None:
        self._do("DELETE FROM notes WHERE sid = %s", sid)
