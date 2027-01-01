"""지안의 기억 (수상한 마을). 마을 사람 아홉 명이 앞에 살던 아가씨와의 기억을 하나씩 갖고 있다. 글은 content/village/jian.json.

AI 가 켜져 있으면 물음 단추로는 안 나온다. 그 아가씨가 어떤 사람이었는지 직접 말로 물어야 들을 수 있다.
그 사람이 정말 그 얘기를 했는지는 AI 의 말을 믿지 않고, 화면에 나간 대답에 정해 둔 낱말(keys)이 있는지로 본다.
AI 가 꺼져 있으면 (공개 게임) 같은 얘기를 물음 단추로 듣는다.
하나 들을 때마다 수첩의 「지안의 기억」이 늘고 마을 인심이 한 칸 찬다. 무엇이 들었는지는 s.flags["jian"] 에 적는다.
"""
import re
from contextvars import ContextVar

from .lang import BASE, now, read
from .npc_agent import GAME_CALLS
from .state import GameState

ID, CLUE, FULL = "jian", "V_JIAN", 5
on: ContextVar[bool] = ContextVar("own_words", default=False)      # 이 요청을 받을 때 AI 가 켜져 있었나


class OwnWords:
    """요청마다 AI 가 켜져 있는지 적어 둔다"""

    def __init__(self, app, check):
        self.app, self.check = app, check

    async def __call__(self, scope, receive, send):
        on.set(bool(self.check()))
        await self.app(scope, receive, send)


def book() -> dict:
    return read("village/jian")["people"]


def typed(s: GameState) -> bool:
    """직접 친 말로 물을 수 있나. 그러면 이 얘기는 단추로 안 내놓는다"""
    return on.get() and now.get() == BASE and s.flags.get("ai_calls", 0) < GAME_CALLS


def left(s: GameState, npc: str) -> bool:
    return s.flags.get("case") == "village" and s.day in (2, 3) and npc in book() and npc not in s.flags.get(ID, [])


def about(s: GameState, npc: str, text: str) -> bool:
    """그 아가씨가 어떤 사람이었는지 묻는 말. 정해진 대답으로 안 보내고 그 사람이 스스로 답하게 둔다"""
    other = any(re.search(find, text) for find, _ in read("dig")["village"]["people"].values()) and not re.search(r"아가씨|언니|지안|살던", text)
    return left(s, npc) and not other and bool(re.search(read("village/jian")["about"], text))


def deep(s: GameState, npc: str) -> bool:
    """첫마디를 들었나. 그다음부터는 속에 있는 얘기를 한다"""
    return npc in s.flags.get("jian_hint", []) or npc in s.flags.get(ID, [])


def first(s: GameState, npc: str, text: str, said: str) -> str | None:
    """첫마디를 들었으면 적어 둔다. 어떻게 물었든 대답에 첫마디가 나왔으면 들은 것이다. 더 물어보라는 내 혼잣말을 돌려준다"""
    if not left(s, npc) or deep(s, npc) or re.search(book()[npc]["keys"], said) or not re.search(book()[npc]["seen"], said):
        return None
    s.flags.setdefault("jian_hint", []).append(npc)
    return read("village/jian")["more"]


def patch() -> dict:
    """물음 단추로 듣는 얘기. 둘째 날부터"""
    return {"when": {"day": [2, 3]}, "extras": {n: {"topics": [{"id": ID, "label": p["label"], "typed": True, "lines": p["lines"], "again": p["lines"][-1:]}]} for n, p in book().items()}}


def catch(s: GameState, npc: str, said: str) -> list[dict]:
    """방금 한 말에 그 기억이 있으면 적는다. 뒤따르는 줄을 돌려준다"""
    if not left(s, npc) or not re.search(book()[npc]["keys"], said):
        return []
    got, heard = s.flags.setdefault(ID, []), s.flags.setdefault("heard", {}).setdefault(npc, [])
    got.append(npc)
    if ID not in heard:
        heard.append(ID)
    s.flags.setdefault("wrote", {}).update(jian_n=str(len(got)), jian_rows="\n".join(book()[n]["note"] for n in got))
    full = s.lives >= FULL
    s.lives = min(FULL, s.lives + 1)
    rows = [{"who": "", "text": book()[npc]["after"], "give": CLUE}]
    return rows + [{"who": "", "text": read("village/jian")["all"] if len(got) == len(book()) else read("village/jian")["count" if full else "warm"].format(n=len(got), all=len(book()))}]


def inner(s: GameState, npc: str) -> dict | None:
    """셋째 날, 마음이 열린 사람이 털어놓는 얘기"""
    from . import days, village_minds
    x = book()[npc].get("inner")
    return x if x and s.day == 3 and village_minds.heart(s, npc) == "open" and days.holds(x.get("when"), s) else None


def opened(s: GameState, npc: str, said: str) -> str | None:
    """방금 그 얘기를 털어놓았으면 적는다. 내 혼잣말을 돌려준다"""
    x = inner(s, npc)
    if not x or npc in s.flags.get("inner", []) or not re.search(x["keys"], said):
        return None
    s.flags.setdefault("inner", []).append(npc)
    return x["after"]
