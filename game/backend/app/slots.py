"""저장 칸. 자동 저장은 사건마다 하나씩이고 지금 하는 판을 가리킨다. 1~5번은 저장한 순간의 판을 통째로 베껴 둔 것이다.

자동 저장은 화면에서 늘 0번으로 부른다: 저장하면 그 판의 사건 칸으로 가고, 불러오면 가장 나중에 하던 것이 나온다.
특정 사건의 것은 -1(상장 전야) · -2(기억을 잃은 목격자) · -3(수상한 마을)으로 부른다. 사건별로 나누기 전에 남긴 0번 칸도 그대로 읽는다.

베껴 두기 때문에 저장한 뒤에 더 해도 칸은 그대로고, 불러올 때도 다시 베껴서 칸이 바뀌지 않는다.
"""
import time
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from . import lives
from .lang import tr
from .state import GameState, Store

AUTO = 0
AUTOS = {"ipo": -1, "witness": -2, "village": -3}
COUNT = 5


class SlotReq(BaseModel):
    sid: str
    spot: dict | None = None       # 서 있던 자리
    seen: list[str] = []           # 이미 살펴본 물건


def slot_routes(store: Store, cases: dict) -> APIRouter:
    """cases: {사건 id: (화면에 보내는 상태를 만드는 함수, 그 사건의 기억 DB)}"""
    r = APIRouter(prefix="/api/slots")

    def case_of(s: GameState) -> str:
        return s.flags.get("case", "ipo")

    def copy(s: GameState) -> GameState:
        new = s.model_copy(deep=True, update={"sid": uuid.uuid4().hex[:12]})
        cases[case_of(s)][1].copy(s.sid, new.sid)
        store.save(new)
        if file := store.casefile(s.sid):
            store.put_casefile(new.sid, file)
        return new

    def forget(sid: str) -> None:
        if gone := store.load(sid):
            cases[case_of(gone)][1].forget(sid)
        store.delete(sid)

    def show(n: int, d: dict, s: GameState) -> dict:
        case = case_of(s)
        return {"n": n, "case": case, **d, "sid": s.sid, "state": cases[case][0](s)}

    def check(n: int) -> None:
        if not min(AUTOS.values()) <= n <= COUNT:
            raise HTTPException(404, tr("err.no_slot"))

    def find(n: int) -> tuple[int, dict, GameState] | None:
        """칸 하나. 0번은 가장 나중에 하던 자동 저장"""
        rows = store.slots()
        for k in sorted((k for k in rows if k <= AUTO), key=lambda k: -rows[k].get("time", 0)) if n == AUTO else [n]:
            if k in rows and (s := store.load(rows[k]["sid"])):
                return k, rows[k], s
        return None

    @r.get("")
    def every():
        """차 있는 칸들. 자동 저장(0 이하)이 먼저, 나중에 하던 것부터. kept 가 붙는다: 똑같은 진행이 다른 칸에도 있어서 덮어써도 잃을 게 없다."""
        full = [(n, d, s) for n, d in store.slots().items() if (s := store.load(d["sid"]))]
        full.sort(key=lambda r: (r[0] > AUTO, r[0] if r[0] > AUTO else -r[1].get("time", 0)))
        same = [s.model_dump(exclude={"sid"}) for n, _, s in full if n > AUTO]
        return {"count": COUNT, "slots": [show(n, d, lives.kept(s)[0] if lives.over(s) else s) | ({"kept": s.model_dump(exclude={"sid"}) in same} if n <= AUTO else {}) for n, d, s in full]}

    @r.put("/{n}")
    def put(n: int, req: SlotReq):
        check(n)
        s = store.load(req.sid)
        if not s:
            raise HTTPException(404, tr("err.session"))
        rows = store.slots()
        if n <= AUTO:
            n = AUTOS[case_of(s)]
            if AUTO in rows and (was := store.load(rows[AUTO]["sid"])) and case_of(was) == case_of(s):
                store.drop_slot(AUTO)            # 나누기 전의 자동 저장은 이 칸으로 옮겨 왔다
        old = rows.get(n)
        if n > AUTO:
            s = copy(s)
        store.put_slot(n, s.sid, {"spot": req.spot, "seen": req.seen, "time": int(time.time() * 1000)})
        if n > AUTO and old:                     # 덮어쓴 칸의 옛 판은 아무도 안 쓴다
            forget(old["sid"])
        return {"ok": True}

    @r.delete("/{n}")
    def remove(n: int):
        """칸을 비운다. 자동 저장 칸은 가리키던 것만 지운다: 그 판을 지금 하고 있을 수 있다."""
        check(n)
        d = store.slots().get(n)
        if d and n > AUTO:
            forget(d["sid"])
        store.drop_slot(n)
        return {"ok": True}

    @r.post("/{n}/load")
    def load(n: int):
        check(n)
        got = find(n)
        if not got:
            raise HTTPException(404, tr("err.no_save"))
        k, d, s = got
        if lives.over(s):                        # 생명칸이 0 이 된 채로 껐다. 마지막 자동 저장(대결 앞이나 오늘 처음)에서 잇는다
            s, d = lives.back(store, s), d | {"spot": None, "seen": list(s.flags.get("looked_day", {})) if case_of(s) == "ipo" else d.get("seen", [])}
        return show(k, d, s if k <= AUTO else copy(s))

    return r
