"""생명칸. 다섯 칸이고, 틀린 증거를 거짓말에 맞대거나 답이 정해진 물음에 틀릴 때 한 칸씩 꺼진다.

상장 전야는 선배의 믿음, 목격자는 정신력, 수상한 마을은 마을 인심이다.
날이나 장이 바뀌면 다시 가득 찬다. 그때(dawn)와 대결 바로 앞(check)의 판을 베껴 두었다가, 0 이 되면 거기로 돌아간다.
칸을 정하는 것은 서버뿐이다. 화면은 lives 를 보여 주기만 한다. 무엇이 틀렸는지는 어디에도 적지 않는다.
"""
import json

from .state import GameState

FULL = 5
KEPT = {"mark", "dawn", "check", "notes", "nights"}       # 베껴 둔 판 안에는 베껴 둔 판을 넣지 않는다. 되돌아보기 기록은 되돌아가도 그대로다


def on(s: GameState) -> bool:
    return True


def lose(s: GameState) -> None:
    if s.flags.pop("shield", None):        # 말실수를 먼저 짚었다 (slips.py). 한 번은 안 준다
        return
    if on(s):
        s.lives = max(0, s.lives - 1)


def over(s: GameState) -> bool:
    return on(s) and s.lives <= 0


def shot(s: GameState, file: dict | None = None) -> str:
    """지금 판을 통째로. file: 목격자 형사의 사건철 (판과 따로 저장돼 있다)"""
    return json.dumps(s.model_dump(mode="json", exclude=KEPT) | ({"file": file} if file else {}), ensure_ascii=False)


def morning(s: GameState, file: dict | None = None) -> None:
    """날이나 장이 바뀌었다: 가득 채우고, 여기를 '오늘 처음'으로 적어 둔다"""
    if on(s):
        s.lives, s.check = FULL, None
        s.dawn = shot(s, file)


def before(s: GameState, file: dict | None = None) -> None:
    """대결 바로 앞"""
    if on(s):
        s.check = shot(s, file)


def back(store, s: GameState, to: str = "check") -> GameState:
    """0 이 된 판을 되돌려 저장한다. to: check 마지막 자동 저장 · dawn 오늘 처음"""
    new, file = kept(s, to)
    if now := store.casefile(s.sid):
        file = file or {}
        store.put_casefile(s.sid, file | {"gone": now.get("runs", 0) + now.get("gone", 0) - file.get("runs", 0)})
    store.save(new)
    return new


def kept(s: GameState, to: str = "check") -> tuple[GameState, dict | None]:
    """베껴 둔 판과 그때의 사건철. 베껴 둔 것이 없는 옛 저장은 지금 판에서 칸만 채운 것"""
    was = (s.check if to == "check" else None) or s.dawn
    if not was:
        return s.model_copy(update={"lives": FULL}), None
    data = json.loads(was)
    new = GameState.model_validate(data).model_copy(update={"sid": s.sid, "mark": s.mark, "dawn": s.dawn, "notes": s.notes, "nights": s.nights, "check": s.check if to == "check" else None})
    if to == "check" and s.flags.get("case") == "village":      # 한 칸만 남았을 때 적어 둔 곳이면 돌아가도 금방 또 꺼진다
        new.lives = max(new.lives, 3)
    if calls := s.flags.get("ai_calls"):                  # 이미 부른 AI 횟수는 없던 일이 안 된다 (돈)
        new.flags["ai_calls"] = calls
    return new, data.get("file")
