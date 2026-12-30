"""사람이 정한 규칙: 행동력, 조사, 단서, 들이밀기, 공개 기준, 하루 끝."""
from .content import Content
from .state import GameState

COST = {"investigate": 1, "talk": 1, "present": 0, "search": 0, "warrant": 1}


class NoAP(Exception):
    """행동력이 모자라다."""


def spend(state: GameState, kind: str) -> None:
    cost = COST[kind]
    if state.ap < cost:
        raise NoAP(kind)
    state.ap -= cost


def add_clue(state: GameState, clue_id: str | None) -> bool:
    if not clue_id or clue_id in state.clues:
        return False
    state.clues.append(clue_id)
    return True


def investigate(state: GameState, content: Content, object_id: str) -> dict:
    """증거가 나오는 곳만 행동력을 쓴다. 그냥 둘러보는 소품은 공짜."""
    obj = content.objects[object_id]
    cost = 0
    if obj.get("clue") and not (obj.get("free_at_zero") and state.ap < COST["investigate"]):      # 꼭 볼 것은 힘이 없어도 볼 수 있다
        spend(state, "investigate")
        cost = COST["investigate"]
    if obj.get("flag"):
        state.flags[obj["flag"]] = True
    new = add_clue(state, obj.get("clue"))
    return {"text": obj["text"], "clue": obj["clue"] if new else None, "cost": cost}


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


def active_lie(content: Content, state: GameState, npc_id: str, topic: str | None) -> dict | None:
    """이 주제에 대해 아직 깨지지 않은 거짓말."""
    if not topic:
        return None
    for lie in content.characters[npc_id]["lies"]:
        if lie["topic"] == topic and lie["id"] not in state.npc[npc_id].contradicted and lie_open(lie, state, npc_id):
            return lie_wording(lie, state)
    return None


def autopsy_report(state: GameState) -> None:
    """부검 전화로 들은 두 가지."""
    add_clue(state, "K2")
    add_clue(state, "T1")


def maybe_end_day(state: GameState, talking: bool = False) -> dict | None:
    """1일차 끝: 대표 첫 승리 뒤 또는 행동력 0 → 부검 전화 (반전 1).
    talking: 낮 대화 중에 끝났으면 부검 결과는 심문실에 들어갈 때 준다. 전화가 오기 전에 수첩에 보이면 안 된다."""
    if state.phase != "day" or state.flags.get("autopsy_done"):
        return None
    if state.flags.get("boss_contradicted") or state.ap <= 0:
        state.flags["autopsy_done"] = True
        state.phase = "evening"
        if not talking:
            autopsy_report(state)
        return {"type": "autopsy"}
    return None
