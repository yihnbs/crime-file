"""심리학·사회심리학 규칙. LLM이 아니라 코드가 정한다 (공정하고, 플레이어가 배울 수 있게).

- 거짓말 버릇 (lie_tell이 있는 인물): 거짓말할 때 말버릇과 표정이 정해져 있다.
- 인상 관리 (대표): 체면 게이지. 증거 없는 질문엔 여유롭게 받아넘기고, 증거에 깎이면 무너진다.
- 권위에 대한 복종 (수아): 대표가 옆에 있으면 눈치를 보며 기본 사실만 말한다.
- 오정보 효과 (순자): 기억 오염도. 유도 질문(대표 이름을 꺼내며 묻기)은 오염도를 올리고,
  열린 질문과 신뢰는 낮춘다. 기준을 넘으면 '대표 목소리였다'로 굳은 거짓 증언을 한다.
- 상호성 / 신뢰 게임 (모두): 형사가 먼저 정보를 주면 순자는 보답하고, 수아는 고마워하고, 대표는 선을 긋는다.
"""
from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .content import Content
from .lang import tr

if TYPE_CHECKING:
    from .state import GameState

def init_psych(ch: dict) -> dict:
    p = ch.get("psych", {})
    out = {}
    if "face" in p:
        out["face"] = p["face"]["init"]
    if "contamination" in p:
        out["contamination"] = p["contamination"]["init"]
    return out


def clamp(v: int) -> int:
    return max(0, min(100, v))


def _iga(name: str) -> str:
    """받침 있으면 '이', 없으면 '가'"""
    c = ord(name[-1]) - 0xAC00
    return name + ("이" if 0 <= c < 11172 and c % 28 else "가")


def appraise(content: Content, state: GameState, npc: str, player_text: str, present: dict | None,
             share: dict | None, nearby: list[str], room: str | None = None) -> dict:
    """턴 시작 전 심리 평가. 게이지를 바꾸고, 프롬프트 메모와 패널 표시를 돌려준다."""
    ch = content.characters[npc]
    cfg = ch.get("psych", {})
    ns = state.npc[npc]
    ps = ns.psych
    notes: list[str] = []
    panel: list[dict] = []
    restrict = False
    force_emotion = None

    # 권위에 대한 복종
    auth = cfg.get("authority")
    if auth and auth["by"] in nearby:
        notes.append(auth["note"])
        restrict = True
        force_emotion = "nervous" if "nervous" in ch["emotions"] else None
        who = content.characters[auth["by"]]["name"]
        panel.append({"k": tr("psych.authority"), "v": tr("psych.watched", name=who, name_ga=_iga(who))})

    # 심문실: 상황의 힘. 사람마다 다르게 작용한다
    interro = cfg.get("interrogation") if room == "interrogation" else None
    if room == "interrogation":
        notes.append(tr("psych.room.note"))
        ns.suspicion = clamp(ns.suspicion + 2)
        if interro:
            notes.append(interro["note"])
            ns.trust = clamp(ns.trust + interro.get("trust", 0))
            if "face" in ps and interro.get("face"):
                ps["face"] = clamp(ps["face"] + interro["face"])
        panel.append({"k": tr("psych.room"), "v": interro["label"] if interro else tr("psych.pressure")})

    # 오정보 효과
    con = cfg.get("contamination")
    if con:
        delta = 0
        if player_text and re.search(tr("psych.voice"), player_text, re.I):
            delta += 15 if re.search(tr("psych.leading"), player_text, re.I) else -5
            if delta > 0 and interro:
                delta += interro.get("suggestible", 0)   # 겁먹으면 유도 질문에 더 흔들린다
        if ns.trust >= 45 and player_text:
            delta -= 5
        ps["contamination"] = clamp(ps.get("contamination", con["init"]) + delta)
        if delta > 0:
            notes.append(tr("psych.led.note"))
        panel.append({"k": tr("psych.contamination"), "bar": ps["contamination"], "d": delta, "bad": True})

    # 인상 관리
    if "face" in ps:
        if ps["face"] >= 50:
            if not present:
                notes.append(tr("psych.face.up"))
        else:
            notes.append(tr("psych.face.down"))
            force_emotion = force_emotion or ("sweat" if "sweat" in ch["emotions"] else None)

    # 상호성 / 신뢰 게임
    share_effect = None
    if share:
        kind = cfg.get("share")
        clue = content.clues[share["clue"]]
        if kind == "repay":
            ns.trust = clamp(ns.trust + 12)
            if "contamination" in ps:
                ps["contamination"] = clamp(ps["contamination"] - 10)
            notes.append(tr("psych.repay.note", name=clue["name"]))
            share_effect = tr("psych.repay")
        elif kind == "sell":
            ns.trust = clamp(ns.trust + 6)
            state.flags[f"{npc}_knows_{share['clue']}"] = True
            notes.append(tr("psych.sell.note", name=clue["name"]))
            share_effect = tr("psych.sell")
        elif kind == "deflect":
            if "face" in ps:
                ps["face"] = clamp(ps["face"] + 5)
            notes.append(tr("psych.deflect.note", name=clue["name"]))
            share_effect = tr("psych.deflect")
        panel.append({"k": tr("psych.share"), "v": share_effect})

    return {"notes": notes, "panel": panel, "restrict": restrict, "force_emotion": force_emotion}


def adjust_facts(content: Content, state: GameState, npc: str, allowed: list[dict], restrict: bool) -> list[dict]:
    """권위 압박이면 기본 사실만, 오염도가 높으면 오염된 기억으로 바꿔 말한다."""
    if restrict:
        allowed = [f for f in allowed if f["reveal"].get("always")]
    con = content.characters[npc].get("psych", {}).get("contamination")
    if con and state.npc[npc].psych.get("contamination", 0) >= con["threshold"]:
        allowed = [{**f, "text": con["contaminated_text"], "contaminated": True} if f["id"] == con["fact"] else f
                   for f in allowed]
    return allowed


def belief_weight(content: Content, state: GameState, npc: str) -> float:
    """오염도가 있는 인물은 오염도만큼 '믿고 싶은 기억'이 먼저 떠오른다."""
    ps = state.npc[npc].psych
    if "contamination" in ps:
        return ps["contamination"] / 100
    return content.characters[npc]["belief_weight"]


def after_turn(content: Content, state: GameState, npc: str, present: dict | None, contradiction: bool) -> int:
    """턴이 끝난 뒤 체면 변화. 바뀐 양을 돌려준다."""
    ps = state.npc[npc].psych
    if "face" not in ps:
        return 0
    delta = -35 if contradiction else (-5 if present else 0)
    ps["face"] = clamp(ps["face"] + delta)
    return delta


def lie_tell(content: Content, npc: str) -> dict | None:
    return content.characters[npc].get("psych", {}).get("lie_tell")


def panel_gauges(state: GameState, npc: str) -> list[dict]:
    ps = state.npc[npc].psych
    out = []
    if "face" in ps:
        out.append({"id": "face", "k": tr("psych.face"), "bar": ps["face"]})
    return out


# 문장 끝: . ! ? 。 (말줄임표 '...', '…'는 문장 끝으로 치지 않는다. Mr. 나 a.m. 의 점도 아니다)
SENTENCE_END = re.compile(r"(?<![.…])[.!?](?![.…])[\"'”’」)]*\s+|[。！？]+[\"'”’」』）]*\s*")
NOT_END = re.compile(r"\b(Mr|Mrs|Ms|Dr|a\.m|p\.m)$")


def _quoting(text: str, at: int) -> bool:
    """한국어에서 따옴표 안의 느낌표는 문장 끝이 아니다 ("'놔!' 하는 소리"). 영어는 ' 가 줄임말에도 쓰여 가리지 않는다"""
    head = text[:at]
    return bool(re.search("[가-힣]", text)) and (head.count("'") % 2 == 1 or head.count('"') % 2 == 1 or any(head.count(a) > head.count(b) for a, b in ("‘’", "“”", "「」")))


def limit_sentences(line: str, n: int = 3) -> str:
    text = line.strip()
    ends = [m.end() for m in SENTENCE_END.finditer(text + " ") if not NOT_END.search(text[:m.start()]) and not _quoting(text, m.start())]
    return text[:ends[n - 1]].strip() if len(ends) > n else text
