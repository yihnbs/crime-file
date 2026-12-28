"""대본으로 말하는 조연 (경비원, 국밥집 사장, 재무팀 주임).

AI가 아니라 사람이 쓴 대사만 말한다. '~에 대해 묻는다' 화제 목록이 있고,
증거·소품·다른 화제를 보면 새 화제가 열린다. 증거를 내밀면 정해진 반응을 보인다.
상태는 state.flags 에 둔다: heard[npc] = 들은 화제, xbroken[npc] = 깨진 거짓말.
"""
from .content import Content
from .state import GameState, Testimony
from .rules import add_clue


def _heard(s: GameState, npc: str) -> list[str]:
    return s.flags.setdefault("heard", {}).setdefault(npc, [])


def _broken(s: GameState, npc: str) -> list[str]:
    return s.flags.setdefault("xbroken", {}).setdefault(npc, [])


def _open(t: dict, s: GameState, npc: str) -> bool:
    u = t.get("unlock")
    if not u:
        return True
    if "heard" in u:
        return u["heard"] in _heard(s, npc)
    if "flag" in u:
        return bool(s.flags.get(u["flag"]))
    if "clue" in u:
        return u["clue"] in s.clues
    if "broken" in u:
        return u["broken"] in _broken(s, npc)
    return False


def topics(content: Content, s: GameState, npc: str) -> list[dict]:
    """열린 화제. new = 뒤늦게 열렸는데 아직 안 들은 화제 (✦ 표시)."""
    heard = _heard(s, npc)
    return [{"id": t["id"], "label": t["label"], "heard": t["id"] in heard,
             "new": bool(t.get("unlock")) and t["id"] not in heard}
            for t in content.extras[npc]["topics"] if _open(t, s, npc)]


def _testify(s: GameState, npc: str, key: str, td: dict | None) -> list[str]:
    if not td:
        return []
    tid = f"x_{npc}_{key}"
    if any(t.id == tid for t in s.testimonies):
        return []
    s.testimonies.append(Testimony(id=tid, npc=npc, text=td["text"], lie_id=td.get("lie_id")))
    return [tid]


def talk(content: Content, s: GameState, npc: str, topic: str | None = None,
         present: dict | None = None) -> dict:
    x = content.extras[npc]
    faces = x.get("faces", {})
    contradiction = False
    new_t: list[str] = []
    if present:
        clue = present.get("clue")
        lie = next((l for l in x.get("lies", []) if l["id"] == present.get("lie_id")), None)
        if lie and clue in lie["contradicted_by"] and lie["id"] not in _broken(s, npc):
            _broken(s, npc).append(lie["id"])
            lines, contradiction = lie["react"], True
            face = faces.get(f"lie:{lie['id']}", 0)
            new_t = _testify(s, npc, lie["id"], lie.get("testimony"))
        else:
            lines = x["present"].get(clue) or x["present"]["default"]
            face = faces.get(f"present:{clue}", faces.get("present", 0))
            new_t = _testify(s, npc, f"p_{clue}", x.get("present_gives", {}).get(clue))
    elif topic:
        t = next((t for t in x["topics"] if t["id"] == topic), None)
        if not t or not _open(t, s, npc):
            raise KeyError(topic)
        if topic not in _heard(s, npc):
            _heard(s, npc).append(topic)
        lines = t["lines"]
        face = faces.get(topic, 0)
        new_t = _testify(s, npc, topic, t.get("testimony"))
        if t.get("breaks") and t["breaks"] not in _broken(s, npc):
            _broken(s, npc).append(t["breaks"])
            contradiction = True
        if t.get("clue"):
            add_clue(s, t["clue"])
    else:
        met = s.flags.setdefault("met", [])
        lines = x["again"] if npc in met else x["greet"]
        face = faces.get("again" if npc in met else "greet", 0)
        if npc not in met:
            met.append(npc)
    return {"lines": lines, "face": face, "topics": topics(content, s, npc), "new_testimonies": new_t, "contradiction": contradiction}


def public(content: Content, s: GameState) -> dict:
    """화면용: 조연 이름과 깨진 거짓말 (수첩에서 증언에 줄을 긋는 데 쓴다)."""
    return {nid: {"name": x["name"], "role": x["role"], "place": x["place"],
                  "contradicted": s.flags.get("xbroken", {}).get(nid, [])}
            for nid, x in content.extras.items()}
