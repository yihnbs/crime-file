"""말실수. 직접 친 말로만 끌어낼 수 있는 한마디 (상장 전야의 세 사람, 한 판에 한 번씩).

언제 샐 수 있는지(when)는 코드가 보고, 지금 한 말이 그 자리를 건드렸는지는 AI 가 본다. 새는 말은 사람이 쓴 글 그대로 나간다.
AI 에게는 그 말과 새는 때만 알려 준다. 왜 이상한 말인지는 안 알려 준다. 플레이어에게도 안 알려 준다.
얻은 말은 그 사람의 거짓말을 깰 때 먼저 짚을 수 있다. 짚으면 바로 다음 증거는 한 번 틀려도 생명칸이 안 준다 (lives.lose).
"""
from functools import lru_cache

from . import days
from .lang import fill, now, read
from .state import GameState


@lru_cache(maxsize=None)
def _all(lang: str) -> dict:
    return fill("slips", lang)


def of(npc: str, s: GameState) -> dict | None:
    """이 사람의 말실수"""
    if s.flags.get("case"):
        return None
    return next(({"id": k, **v} for k, v in _all(now.get()).items() if v["npc"] == npc), None)


def got(sid: str, s: GameState) -> bool:
    return any(t.id == sid for t in s.testimonies)


def is_slip(sid: str) -> bool:
    return sid in read("slips")


def due(npc: str, s: GameState) -> dict | None:
    """지금 샐 수 있는 말"""
    x = of(npc, s)
    return x if x and not got(x["id"], s) and days.holds(x["when"], s) else None


def fresh(sid: str, s: GameState) -> bool:
    """들었는데 아직 짚지 않은 말"""
    return got(sid, s) and sid not in s.flags.get("slipped", [])


def usable(npc: str, s: GameState) -> dict | None:
    """대화하다가 짚을 수 있는 말. 심문 장면의 것은 days.json 의 slip 에 있다"""
    x = of(npc, s)
    return x if x and "use" in x and fresh(x["id"], s) and days.holds(x["use"], s) else None


def point(sid: str, npc: str, s: GameState) -> None:
    """그 말을 짚었다"""
    s.flags.setdefault("slipped", []).append(sid)
    s.flags["shield"] = npc
