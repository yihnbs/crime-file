"""저장 칸. 0번은 자동 저장으로 지금 하는 판을 가리키고, 1~5번은 저장한 순간의 판을 통째로 베껴 둔 것이다.

베껴 두기 때문에 저장한 뒤에 더 해도 칸은 그대로고, 불러올 때도 다시 베껴서 칸이 바뀌지 않는다.
"""
import time
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .state import GameState, Store

AUTO = 0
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
        return new

    def forget(sid: str) -> None:
        if gone := store.load(sid):
            cases[case_of(gone)][1].forget(sid)
        store.delete(sid)

    def show(n: int, d: dict, s: GameState) -> dict:
        case = case_of(s)
        return {"n": n, "case": case, **d, "sid": s.sid, "state": cases[case][0](s)}

    def check(n: int, low: int) -> None:
        if not low <= n <= COUNT:
            raise HTTPException(404, "그런 저장 칸은 없다")

    @r.get("")
    def every():
        """차 있는 칸들. 자동 저장에는 kept 가 붙는다: 똑같은 진행이 다른 칸에도 있어서 덮어써도 잃을 게 없다."""
        full = [(n, d, s) for n, d in store.slots().items() if (s := store.load(d["sid"]))]
        same = [s.model_dump(exclude={"sid"}) for n, _, s in full if n != AUTO]
        return {"count": COUNT, "slots": [show(n, d, s) | ({"kept": s.model_dump(exclude={"sid"}) in same} if n == AUTO else {}) for n, d, s in full]}

    @r.put("/{n}")
    def put(n: int, req: SlotReq):
        check(n, AUTO)
        s = store.load(req.sid)
        if not s:
            raise HTTPException(404, "세션이 없습니다")
        old = store.slots().get(n)
        if n != AUTO:
            s = copy(s)
        store.put_slot(n, s.sid, {"spot": req.spot, "seen": req.seen, "time": int(time.time() * 1000)})
        if n != AUTO and old:                    # 덮어쓴 칸의 옛 판은 아무도 안 쓴다
            forget(old["sid"])
        return {"ok": True}

    @r.delete("/{n}")
    def remove(n: int):
        """칸을 비운다. 자동 저장 칸은 가리키던 것만 지운다: 그 판을 지금 하고 있을 수 있다."""
        check(n, AUTO)
        d = store.slots().get(n)
        if d and n != AUTO:
            forget(d["sid"])
        store.drop_slot(n)
        return {"ok": True}

    @r.post("/{n}/load")
    def load(n: int):
        check(n, AUTO)
        d = store.slots().get(n)
        s = store.load(d["sid"]) if d else None
        if not s:
            raise HTTPException(404, "저장된 판이 없다")
        return show(n, d, s if n == AUTO else copy(s))

    return r
