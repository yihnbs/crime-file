"""결말 뒤의 되돌아보기. 게임이 적어 둔 것(GameState.notes, nights)만으로 문장을 만든다. AI 는 안 부른다.

글은 전부 days.json 의 lookback 에 있다.
- moments : 순간들 [{need, when, spare, lines}]. need 가 다 적혀 있고 when 이 맞는 것만, 차례대로 most 개까지. spare 는 자리가 남을 때만
- clean   : 한 번도 안 틀렸다고 볼 조건. 맞으면 깃발 clean
- night   : 하루 마감에 나눈 말을 보여 주는 자리 (map 이 있으면 소문이 퍼지는 과정으로) · last 마지막 줄 · last_night 마지막 밤의 토막들
글 속의 {이름} 은 facts 가 채우고, {을/를} 은 바로 앞 글자의 받침에 따라 갈린다. 맞았다, 틀렸다는 말은 하지 않는다.
"""
import re

from . import days
from .content import Content
from .state import GameState


def fill(text: str, words: dict) -> str:
    """앞에서부터 한 번만 채운다. 플레이어가 친 말에 { } 가 있어도 다시 풀지 않는다"""
    out = ""
    for part in re.split(r"(\{[^{}]+\})", text):
        if not part.startswith("{"):
            out += part
        elif "/" in part:
            a, b = part[1:-1].split("/")
            last = next((ord(ch) - 0xAC00 for ch in reversed(out) if "가" <= ch <= "힣"), 0)
            out += a if last % 28 else b
        else:
            out += str(words[part[1:-1]])
    return out


def facts(content: Content, s: GameState, spec: dict) -> dict:
    """기록에서 뽑은 것. 물음 하나(noise)마다 noise_pick 마지막에 고른 글 · noise_id 그 이름 · noise_first 처음 고른 글 · noise_changed 다시 해서 바뀌었다"""
    out: dict = {**s.flags, **s.flags.get("wrote", {})}
    keep = lambda key: [n for n in s.notes if n["key"] == key]      # noqa: E731
    for key in {n["key"] for n in s.notes if "text" in n}:
        rows = keep(key)
        out |= {f"{key}_pick": rows[-1]["text"], f"{key}_id": rows[-1]["value"], f"{key}_first": rows[0]["text"], f"{key}_changed": rows[0]["value"] != rows[-1]["value"]}
    known, names, shown = days.people(content), list(dict.fromkeys(n["value"] for n in keep("heard"))), keep("show")
    out |= {"heard_n": len(names), "heard_names": ", ".join(known[n]["name"] for n in names), "heard_many": len(names) > 3,
            "same": out.get("note_id") == out.get("who_id"), "redone": bool(keep("redo")), "missed": any(not n["ok"] for n in shown)}
    for a, b in zip(shown, shown[1:]):                               # 마지막 밤에 하나가 안 통하고 바로 다음 것이 통했다
        if a["beat"] in spec.get("last_night", []) and a["beat"] == b["beat"] and b["ok"] and not a["ok"]:
            name = lambda n: content.clues[n["value"]]["name"].replace("「", "『").replace("」", "』")   # noqa: E731  글이 「」 로 감싸니 안쪽은 『』
            return out | {"swap": True, "show_bad": name(a), "show_good": name(b)}
    return out


def rumor(m: dict, s: GameState, f: dict, known: dict) -> dict:
    """소문이 퍼지는 과정. 그 판에서 실제로 나눈 말(nights)에서 소문이 든 줄을 고르고, 나에게 말해 준 사람(heard)과 내 기억에 섞였는지(mixed)를 붙인다"""
    told = list(dict.fromkeys(n["value"] for n in s.notes if n["key"] == "heard"))
    rows = []
    for t in m["talk"]:
        said = [l["text"] for l in s.nights[m["close"]]["talks"][t["pair"]] if l["who"] == t["who"]]
        line = t["told"] if t["who"] in told and "told" in t else next((x for x in said if t["find"] in x), said[0])
        rows.append({"id": t["who"], "name": known[t["who"]]["name"], "face": t["face"], "text": line, "mark": t["mark"], "note": t["note"], "told": t["who"] in told})
    return {"title": m["title"], "talk": rows, "me": m["me"]["mixed" if f.get("mixed") else "heard" if told else "none"], "first": m["first"], "end": m["end"]}


def look(content: Content, s: GameState, extra: dict | None = None) -> dict | None:
    """화면에 보낼 세 덩어리: {title 제목, moments 순간들 [{tag 언제, lines}, ...], night 밤에 나눈 말 {before, talk: [{who, text}], after} 또는 null, last 마지막 줄들}"""
    spec = (content.days or {}).get("lookback")
    if not spec:
        return None
    f = facts(content, s, spec) | (extra or {})
    trial = s.model_copy(update={"flags": f})                        # 조건(when)의 낱말을 days.py 와 같이 쓰려고 깃발 자리에 얹는다
    f["clean"] = days.holds(spec["clean"], trial)
    has = {n["key"] for n in s.notes} | {k for k in ("swap", *(extra or {})) if f.get(k)}
    fits = [m for m in spec["moments"] if set(m["need"]) <= has and days.holds(m.get("when"), trial)]
    room = sum(not m.get("spare") for m in fits) < spec["most"]
    fits = [m for m in fits if room or not m.get("spare")][:spec["most"]]
    night, known, shown = spec["night"], days.people(content), None
    if night["close"] in s.nights:
        talk = s.nights[night["close"]]["talks"][night["pair"]]
        shown = {**({"map": rumor(night["map"] | {"close": night["close"]}, s, f, known)} if "map" in night else {}), "before": night["before"], "talk": [{"who": known[l["who"]]["name"], "text": l["text"]} for l in talk], "after": night["after"]}
    if not fits and not shown:                                       # 기록이 생기기 전에 끝낸 판이다
        return None
    rows = lambda ms: [{"tag": m["tag"], "lines": [fill(l["text"], f) for l in m["lines"] if days.holds(l.get("when"), trial)]} for m in ms]      # noqa: E731
    more = {"more": rows(m for m in spec["more"] if set(m["need"]) <= has)} if "more" in spec else {}      # 둘째 장 (목격자)
    return {"title": spec["title"], "moments": rows(fits), **more, "night": shown, "last": spec["last"]}
