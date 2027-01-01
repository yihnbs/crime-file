"""대본으로 말하는 조연 (경비원, 국밥집 사장, 재무팀 주임).

AI가 아니라 사람이 쓴 대사만 말한다. 물어볼 화제 목록이 있고,
증거·소품·다른 화제를 보면 새 화제가 열린다. 증거를 내밀면 정해진 반응을 보인다.
상태는 state.flags 에 둔다: heard[npc] = 들은 화제, xbroken[npc] = 깨진 거짓말.
"""
import re

from . import days, dig, jian, weave
from .content import Content
from .hear import fits
from .state import GameState, Testimony
from .rules import add_clue


SAME = 0.6             # 친 말이 화제와 이만큼 가까우면 그 얘기를 한다 (witness.py 의 SAME_TOPIC 과 같은 모델, 같은 값)


def _heard(s: GameState, npc: str) -> list[str]:
    return s.flags.setdefault("heard", {}).setdefault(npc, [])


def _broken(s: GameState, npc: str) -> list[str]:
    return s.flags.setdefault("xbroken", {}).setdefault(npc, [])


def _open(t: dict, s: GameState, npc: str) -> bool:
    u = t.get("unlock")
    if t.get("gone"):                            # 그날은 안 묻는 화제 (days.json)
        return False
    if t.get("typed") and jian.typed(s) and jian.left(s, npc):      # 직접 물어야 들을 수 있는 얘기. 한 번 들으면 단추로 다시 듣는다 (jian.py)
        return False
    if not u:
        return True
    if "heard" in u:
        return u["heard"] in s.flags.get("heard", {}).get(npc, [])
    if "flag" in u:
        return bool(s.flags.get(u["flag"]))
    if "clue" in u:
        return u["clue"] in s.clues
    if "broken" in u:
        return u["broken"] in s.flags.get("xbroken", {}).get(npc, [])
    return False


def topics(content: Content, s: GameState, npc: str) -> list[dict]:
    """열린 화제. new = 뒤늦게 열렸는데 아직 안 들은 화제 (✦ 표시)."""
    heard = s.flags.get("heard", {}).get(npc, [])      # 읽기만 한다. 화면에 알릴 것을 세다가 저장 기록이 바뀌지 않게
    return [{"id": t["id"], "label": t["label"], **dig.word(t["label"]), "heard": t["id"] in heard,
             "new": bool(t.get("unlock")) and t["id"] not in heard}
            for t in content.extras[npc]["topics"] if _open(t, s, npc) and not days.stale(s, npc, t["id"])]


def nearest(text: str, rows: list[dict], memory) -> str | None:
    """직접 친 말이 가리키는 화제. 이름이나 정해 둔 말(say)이 들어 있으면 그것, 아니면 뜻이 가장 가까운 것 (memory 가 없으면 여기까지는 안 본다)"""
    flat = text.replace(" ", "").lower()
    label = {t["id"]: t["label"].replace(" ", "").lower() for t in rows}
    for t in rows:
        if label[t["id"]] in flat:              # '목요일 밤' 과 '목요일 밤 9시 31분' 이 다 있으면 더 자세한 쪽
            return max((i for i, l in label.items() if l in flat and label[t["id"]] in l), key=lambda i: len(label[i]))
        if t.get("say") and re.search(t["say"], text, re.I):
            return t["id"]
    return memory and memory.classify(text, [(t["id"], q) for t in rows for q in (t["label"], t.get("prompt")) if q], SAME)


def guess(content: Content, s: GameState, npc: str, text: str, memory) -> str | None:
    """조연에게 직접 친 말이 가리키는 화제. 지금 물을 수 있는 것 가운데서만, 안 들은 얘기부터"""
    rows = [t for t in content.extras[npc]["topics"] if _open(t, s, npc)]
    if s.flags.get("case") != "village":
        rows = fits(text, rows)
    return nearest(text, sorted(rows, key=lambda t: t["id"] in _heard(s, npc)), memory)


def _testify(s: GameState, npc: str, key: str, td: dict | None) -> list[str]:
    if not td or td.get("off"):                  # off: 이제는 안 적는 말. 이미 적힌 것을 알아보는 데만 쓴다
        return []
    tid = f"x_{npc}_{key}"
    if any(t.id == tid for t in s.testimonies):
        return []
    s.testimonies.append(Testimony(id=tid, npc=npc, text=td["text"], lie_id=td.get("lie_id")))
    return [tid]


def talk(content: Content, s: GameState, npc: str, topic: str | None = None,
         present: dict | None = None, text: str | None = None) -> dict:
    x = content.extras[npc]
    faces = x.get("faces", {})
    contradiction = False
    new_t: list[str] = []
    follow: list = []                            # 그 말에 뒤따르는 줄 (days.py 의 run)
    if present and isinstance(to := x["present"].get(present.get("clue")), dict) and "enter" in to:      # 내밀면 장면이 시작된다
        return {"lines": [], "face": 0, "topics": topics(content, s, npc), "new_testimonies": [], "contradiction": False, "then": [], "enter": to["enter"]}
    if present and isinstance(to := x["present"].get(present.get("clue")), dict):      # 내밀면 어떤 화제와 같은 대답을 한다
        present, topic = None, to["topic"]
    if present:
        clue = present.get("clue")
        lie = next((l for l in x.get("lies", []) if l["id"] == present.get("lie_id")), None)
        if lie and clue in lie["contradicted_by"] and lie["id"] not in _broken(s, npc):
            _broken(s, npc).append(lie["id"])
            lines, contradiction = lie["react"], True
            follow = lie.get("then", [])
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
        if "enter" in t:                         # 물으면 장면이 시작된다
            return {"lines": [], "face": 0, "topics": topics(content, s, npc), "new_testimonies": [], "contradiction": False, "then": [], "enter": t["enter"]}
        lines, follow = t["again"] if topic in _heard(s, npc) and "again" in t else t["lines"], t.get("then", [])      # again: 한 번 더 물으면 하는 말
        if topic not in _heard(s, npc):
            _heard(s, npc).append(topic)
        face = faces.get(topic, 0)
        new_t = _testify(s, npc, topic, t.get("testimony"))
        if t.get("note"):
            days.note(s, t["note"], npc)
        if t.get("breaks") and t["breaks"] not in _broken(s, npc):
            _broken(s, npc).append(t["breaks"])
            contradiction = True
        if t.get("clue"):
            add_clue(s, t["clue"])
    elif text:                                   # 아는 화제가 아니다. 물을 때마다 다른 말로 받는다
        n = s.flags.setdefault("blank", {}).get(npc, 0)
        s.flags["blank"][npc] = n + 1
        lines, face = [x["blank"][n % len(x["blank"])]], 0
    else:
        met, last = s.flags.setdefault("met", []), s.flags.setdefault("greeted", {})
        old = npc in met and last.get(npc, (content.raw or content).extras[npc]["greet"]) == x["greet"]      # 날이 바뀌어 새 인사가 생겼으면 다시 인사한다
        lines, last[npc] = x["again"] if old else x["greet"], x["greet"]
        face = faces.get("again" if old else "greet", 0)
        if npc not in met:
            met.append(npc)
    if lines and isinstance(lines[0], dict):     # 이 사람 말이 아니라 지문이거나 옆 사람의 말이다
        lines, follow = [], lines
    return {"lines": lines, "face": face, "topics": topics(content, s, npc), "new_testimonies": new_t, "contradiction": contradiction, "then": follow}


def _mark(rows: list[dict], out: dict, at: int = 0) -> None:
    """거짓말이 드러난 것은 at 번째 마디에 (화제의 clash. 무엇이 다른지 듣고 난 자리), 따로 없으면 첫마디에, 수첩에 적는 것은 다 듣고 난 끝마디에"""
    rows[at]["clash"] = out["contradiction"]
    rows[-1]["noted"] = out["new_testimonies"]


def answer(content: Content, s: GameState, npc: str, topic: str) -> dict:
    """고른 화제: 내가 묻고 이 사람이 대답한다. 장면처럼 적힌 대답(then)은 내 질문이 그 앞에 온다"""
    row = next((t for t in content.extras[npc]["topics"] if t["id"] == topic), {})
    mine = weave.asked(weave.shelf(s).replace("talks", "asks"), s, npc, [topic], lambda w: days.holds(w, s), topic in _heard(s, npc) and "again" in row)
    lead = [] if topic in _heard(s, npc) else weave.recall(weave.shelf(s).replace("talks", "asks"), s, npc, topic, lambda w: days.holds(w, s))
    out = talk(content, s, npc, topic)
    if not out["lines"]:
        return out | {"then": lead + [{"who": "me", "text": t} for t in mine[:1]] + days._all(out["then"])}
    rows = [{"who": npc, "text": t, "face": out["face"]} for t in out["lines"]]
    _mark(rows, out, row.get("clash", 0))
    return out | {"lines": [], "weave": lead + weave.between(mine, rows)}


def trade(content: Content, s: GameState, npc: str, topic: str, woven, reply: int | None) -> dict:
    """고른 화제를 주고받는 말로 (app/weave.py). {"told": true} 자리에서 원래 하던 대답을 그대로 한다"""
    if not any(t["id"] == topic and _open(t, s, npc) for t in content.extras[npc]["topics"]):
        raise KeyError(topic)
    got = {"face": 0, "new_testimonies": [], "contradiction": False, "then": []}

    def do(_):
        out = talk(content, s, npc, topic)
        got.update({k: out[k] for k in got})
        rows = [{"who": npc, "text": t, "face": out["face"]} for t in out["lines"]]
        if rows:
            _mark(rows, out)
        return rows
    rows, ask = woven.step(reply, do)
    if ask is None and topic not in _heard(s, npc):
        _heard(s, npc).append(topic)
    return {"lines": [], "weave": rows, "ask": ask, **got}


def public(content: Content, s: GameState) -> dict:
    """화면용: 조연 이름과 깨진 거짓말 (수첩에서 증언에 줄을 긋는 데 쓴다)."""
    return {nid: {"name": x["name"], "role": x["role"], "place": x["place"],
                  "contradicted": s.flags.get("xbroken", {}).get(nid, [])}
            for nid, x in content.extras.items()}
