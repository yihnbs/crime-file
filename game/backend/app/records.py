"""수첩에 적히는 것: 증거를 어디서 언제 얻었나, 증언을 언제 어디서 무슨 말을 물어서 들었나, 사람마다 짧은 소개.

글은 content/notes.json (상장 전야), content/village/notes.json (수상한 마을). 플레이어가 이미 가진 것만 내보내고, 무엇이 이상한지는 적지 않는다.
때는 판을 저장할 때마다 새로 생긴 것에 찍는다 (state.stamp). 이 기능이 생기기 전에 얻은 것은 때를 모른다.
"""
import json
import re
from functools import lru_cache

from .content import Content
from .lang import CONTENT_DIR, now
from .slips import is_slip
from .state import GameState
from .weave import words


@lru_cache(maxsize=None)
def book(village: bool) -> dict:
    return json.loads((CONTENT_DIR / ("village/notes.json" if village else "notes.json")).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def calls() -> dict:
    """전화 녹취: 언제 누구에게서 걸려 왔나, 누가 무슨 말을 했나 (상장 전야)"""
    return json.loads((CONTENT_DIR / "calls.json").read_text(encoding="utf-8"))


def asked(s: GameState, rows: list[dict], typed: str = "") -> None:
    """새로 적힌 증언마다, 바로 앞에 내가 한 말을 같이 적어 둔다"""
    mine = typed
    for r in rows:
        if r.get("who") == "me":
            mine = r["text"]
        for tid in r.get("noted") or []:
            if mine:
                s.flags.setdefault("asks", {}).setdefault(tid, [now.get(), mine])


def folk(s: GameState) -> dict:
    """마을 사람들 판: 들은 말만. 거짓말인 걸 내가 알아낸 말에만 알아낸 것(truth)이 붙는다"""
    from .days import holds
    rows = json.loads((CONTENT_DIR / "village/folk.json").read_text(encoding="utf-8"))
    told = lambda r: {"text": r["text"], "truth": r["truth"] if "cut" in r and holds(r["cut"], s) else None}      # noqa: E731
    return {n: {"role": p["role"], "rows": [told(r) for r in p["rows"] if holds(r["when"], s)]} for n, p in rows.items() if n != "//"}


def public(content: Content, s: GameState) -> dict:
    notes, when = book(s.flags.get("case") == "village"), s.flags.get("when", {})
    beats = {b["id"]: b for b in content.days.get("beats", [])}

    def at(key: str) -> dict | None:
        if not (w := when.get(key)):
            return None
        return {"day": w[0], "night": w[1] == "evening" or beats.get(w[2], {}).get("time") == "night"}

    def where(t) -> str:
        w = when.get(f"t:{t.id}")
        if not w:
            return ""
        beat = beats.get(w[2], {})
        place = "interro" if w[3] else beat.get("place") if beat.get("kind", "free") != "free" else None
        if place:
            return words(notes["places"].get(place, {}))
        return words(notes["people"].get(t.npc, {}).get("at", {})) if beat.get("kind", "free") == "free" else ""

    def ask(tid: str) -> str:
        lang, text = s.flags.get("asks", {}).get(tid, ("", ""))
        return text if lang == now.get() else ""          # 말을 바꿔서 하는 중이면 예전 말로 한 질문은 빼 둔다

    def call(c: str) -> dict | None:
        if s.flags.get("case") == "village" or not (n := calls().get(c)):
            return None
        return {"title": words(n["title"]), "brief": words(n["brief"]), "rows": [words(r) for r in n["rows"]], "lines": [{"who": l["who"], "text": words(l)} for l in n["lines"]]}

    def clue(c: str) -> dict:
        n = notes["clues"].get(c, {})
        paper = next((d for d in content.docs if d.get("clue") == c), None)
        return {"kind": words(n.get("kind", {})), "from": words(n.get("from", {})), "got": words(n["when"]) if "when" in n else at(f"c:{c}"),
                "call": call(c), "paper": paper and {"title": paper["title"], "body": paper["body"]}}

    def person(p: str) -> dict:
        n, role = notes["people"].get(p, {}), (content.characters.get(p) or (content.extras or {}).get(p) or {}).get("role", "")
        age = re.search(r"\((\d+)\)", role)
        return {"at": words(n.get("at", {})), "about": words(n.get("about", {})), "age": age and int(age[1]), "kept": s.flags.get("put_away", {}).get(p, [])}

    return {
        "folk": folk(s) if s.flags.get("case") == "village" else None,
        "clues": {c: clue(c) for c in s.clues},
        "said": {t.id: {"got": at(f"t:{t.id}"), "at": where(t), "ask": ask(t.id), "memo": words(notes.get("said", {}).get(t.id, {})), "slip": is_slip(t.id)} for t in s.testimonies},
        "people": {p: person(p) for p in notes["people"]},
        "looked": {k: w[0] for k, w in when.items() if w and k[0] in "qd"},      # 노트북에서 찾아본 말과 본 문서의 날
    }
