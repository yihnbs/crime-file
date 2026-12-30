"""사람이 정한 규칙: 조사, 단서, 들이밀기, 공개 기준, 하루 끝."""
from .content import Content
from .state import GameState

ENOUGH = 8                         # 1일차에 이만큼 해 봤으면 돌아가도 된다


class Spent(Exception):
    """한 가지만 할 수 있는 때(once)에 이미 다른 것을 했다."""


def did(state: GameState) -> list[str]:
    """이 토막에서 해 본 일 (물건 하나, 물은 말 하나, 문서 하나). 이 칸이 없던 옛 저장은 남은 흔적으로 센다"""
    old = lambda: [f"o:{o}" for o, d in state.flags.get("looked_day", {}).items() if d == state.day] + [f"t:{n}:{t}" for n, ts in state.flags.get("asked", {}).items() for t in ts]      # noqa: E731
    return state.flags["did"] if "did" in state.flags else old()


def do(state: GameState, key: str) -> None:
    """한 일을 적는다. 같은 일을 또 해도 한 번이다"""
    done = did(state)
    state.flags["did"] = done if key in done else done + [key]


def once(state: GameState, key: str) -> None:
    """마지막 밤에 다시 나왔을 때는 물건 하나나 한 사람과의 이야기 하나만 된다 (days.json 의 once)"""
    if "once" in state.flags and state.flags["once"] not in ("", key):
        raise Spent(key)
    if "once" in state.flags:
        state.flags["once"] = key


def add_clue(state: GameState, clue_id: str | None) -> bool:
    if not clue_id or clue_id in state.clues:
        return False
    state.clues.append(clue_id)
    return True


def investigate(state: GameState, content: Content, object_id: str) -> dict:
    obj = content.objects[object_id]
    if obj.get("clue") and not obj.get("must"):      # must: 꼭 볼 것은 언제든 볼 수 있다
        once(state, f"o:{object_id}")
    if obj.get("flag"):
        state.flags[obj["flag"]] = True
    new = add_clue(state, obj.get("clue"))
    return {"text": obj["text"], "clue": obj["clue"] if new else None}


def lie_open(lie: dict, state: GameState | None, npc_id: str) -> bool:
    """when이 있는 거짓말은 그때가 되기 전에는 없는 것과 같다 (AI에게도 안 보여 준다)."""
    return state is None or "when" not in lie or _revealable({"reveal": lie["when"]}, state, npc_id)


def check_present(content: Content, npc_id: str, lie_id: str | None, clue_id: str,
                  state: GameState | None = None) -> dict:
    lie = content.lie(npc_id, lie_id) if lie_id else None
    if lie and clue_id in lie["contradicted_by"] and lie_open(lie, state, npc_id):
        return {"contradiction": True, "lie_id": lie["id"], "reveals_fact": lie["on_contradiction_reveals"]}
    return {"contradiction": False, "lie_id": None, "reveals_fact": None}


def _revealable(fact: dict, state: GameState, npc_id: str) -> bool:
    r = fact["reveal"]
    ns = state.npc[npc_id]
    if r.get("never"):
        return False
    if r.get("always"):
        return True
    if "trust_gte" in r:
        return ns.trust >= r["trust_gte"]
    if "after_clue" in r:
        return r["after_clue"] in state.clues
    if "after_flag" in r:
        return bool(state.flags.get(r["after_flag"]))
    if "after_contradiction" in r:
        return r["after_contradiction"] in ns.contradicted
    return False


def wording(fact: dict, state: GameState, npc_id: str) -> dict:
    """지금 할 말로 바꾼다. 섞여 있던 거짓이 깨졌으면 그걸 뺀 말(after_broken), 이미 한 말이면 짧은 말(again)."""
    ns = state.npc[npc_id]
    if fact.get("lie_id") in ns.contradicted and "after_broken" in fact:
        return {**fact, "text": fact["after_broken"]}
    if fact["id"] in ns.revealed and "again" in fact:
        return {**fact, "text": fact["again"]}
    return fact


def allowed_facts(content: Content, state: GameState, npc_id: str) -> list[dict]:
    return [wording(f, state, npc_id) for f in content.characters[npc_id]["facts"] if _revealable(f, state, npc_id)]


def hidden_facts(content: Content, state: GameState, npc_id: str) -> list[dict]:
    return [f for f in content.characters[npc_id]["facts"] if not _revealable(f, state, npc_id)]


def lie_wording(lie: dict, state: GameState) -> dict:
    """이미 수첩에 적힌 거짓말은 짧게 우긴다."""
    if "again" in lie and any(t.lie_id == lie["id"] for t in state.testimonies):
        return {**lie, "statement": lie["again"]}
    return lie


def active_lie(content: Content, state: GameState, npc_id: str, topic: str | None, lie_id: str | None = None) -> dict | None:
    """이 주제에 대해 아직 깨지지 않은 거짓말. lie_id: 여럿이면 이것"""
    if not topic:
        return None
    for lie in sorted(content.characters[npc_id]["lies"], key=lambda l: l["id"] != lie_id):
        if lie["topic"] == topic and lie["id"] not in state.npc[npc_id].contradicted and lie_open(lie, state, npc_id):
            return lie_wording(lie, state)
    return None


def autopsy_report(state: GameState) -> None:
    """부검 전화로 들은 두 가지."""
    add_clue(state, "K2")
    add_clue(state, "T1")


def day1_ready(state: GameState) -> bool:
    """1일차를 끝내도 되나: 대표의 거짓말을 깼거나, 이것저것 해 볼 만큼 해 봤다"""
    return state.phase == "day" and bool(state.flags.get("boss_contradicted") or len(did(state)) >= ENOUGH)


def end_day(state: GameState) -> None:
    """1일차 끝. 경찰서로 돌아가면 부검 전화가 온다 (반전 1)"""
    state.flags["autopsy_done"] = True
    state.phase, state.talk_session = "evening", None
    autopsy_report(state)
