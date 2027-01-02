"""2일차부터 결말까지. 무엇이 언제 바뀌는지는 전부 content/days.json 에 있고, 여기는 그것을 돌리기만 한다.

- beats   : 차례대로 지나가는 토막. scene 정해진 장면 · free 돌아다니는 낮 · night 고르는 심문 · final 지목 · close 하루 마감 (app/closing.py) · end 끝 화면
- patches : 조건(when)이 맞는 동안 1일차 내용 위에 덮어쓰는 것. 물건, 문서, 인물, 조연, 자리(stage)
- lookback: 결말 뒤의 되돌아보기 (app/lookback.py). 물음이나 줄이나 화제에 note 가 있으면 그 이름으로 고른 것과 들은 말을 적어 둔다
- clues, people : 새 단서와, 대화 상대가 아닌 사람의 이름

장면은 다음 물음까지 한 토막씩만 화면으로 보낸다. 답이 맞는지도 서버가 정한다. 정답이 미리 나가지 않게.
- must    : 그날(토막) 꼭 할 것 [{id, when, hint}]. 다 해야 「경찰서로 돌아간다」가 통한다. 1일차 것은 day1 에 있다.
            막을 때는 no 한 줄만 말한다. 무엇이 남았는지는 플레이어가 힌트를 눌렀을 때만, 하나씩 나간다 (hint)
days.json 이 비어 있으면 게임은 1일차 끝에서 멈춘다. 형식 설명: 대본/옮기는_법.md
"""
import re
import zlib
from dataclasses import replace

from . import lives, slips, weave
from .content import Content
from .lang import again
from .state import GameState, Testimony, stamp

KINDS = {"scene": "scene", "free": "day", "night": "evening", "final": "scene", "close": "scene", "end": "end"}      # 토막 → state.phase


class Stuck(Exception):
    """지금은 넘어갈 수 없다."""


# ------------------------------------------------------------------ 조건
def _all(v) -> list:
    return v if isinstance(v, list) else [v]


def _broken(s: GameState) -> set[str]:
    return {l for n in s.npc.values() for l in n.contradicted} | {l for v in s.flags.get("xbroken", {}).values() for l in v}


def _told(s: GameState, npc: str, topic: str | None) -> bool:
    done = s.flags.get("asked", {}).get(npc, []) + s.flags.get("heard", {}).get(npc, [])
    return topic in done if topic else bool(done)


CHECK = {
    "day": lambda v, s: s.day in _all(v),
    "from": lambda v, s: s.day >= v,                                          # 그날부터 쭉
    "beat": lambda v, s: s.beat in _all(v),
    "clue": lambda v, s: all(c in s.clues for c in _all(v)),                  # 여럿이면 다 있어야 한다
    "flag": lambda v, s: all(s.flags.get(f) for f in _all(v)),
    "broken": lambda v, s: set(_all(v)) <= _broken(s),
    "is": lambda v, s: all(s.flags.get(k) == x for k, x in v.items()),
    "interrogated": lambda v, s: all(s.interrogated.get(d) == n for d, n in v.items()),      # {"1": "boss"} 첫날 밤에 대표를 불렀다
    "looked": lambda v, s: all(s.flags.get("looked_day", {}).get(o, 99) <= d for o, d in v.items()),      # {"body": 1} 그 물건을 1일차가 가기 전에 봤다
    "told": lambda v, s: all(_told(s, n, t) for n, t in v.items()),           # {"kim": "night"} 그 사람에게 그 화제를 물었다. null 이면 아무 화제나
    "said": lambda v, s: any(v in (t.id, t.lie_id) for t in s.testimonies),   # 이 말이 증언으로 적혀 있다 (직접 친 말로 들었을 때)
    "jian": lambda v, s: len(s.flags.get("jian", [])) >= v if isinstance(v, int) else v in s.flags.get("jian", []),      # 지안의 기억을 그만큼, 또는 그 사람에게 들었다 (jian.py)
    "not": lambda v, s: not holds(v, s),
    "any": lambda v, s: any(holds(w, s) for w in v),
}


def holds(when: dict | None, s: GameState) -> bool:
    """적힌 것이 모두 맞나. 모르는 낱말은 오류다: 오타가 '늘 참'이 되면 정답이 일찍 샌다"""
    if bad := set(when or {}) - set(CHECK):
        raise ValueError(f"모르는 조건: {bad}")
    return all(CHECK[k](v, s) for k, v in (when or {}).items())


# ------------------------------------------------------------------ 덮어쓰기
def _merge(a, b, key=None):
    """사전은 낱낱이, id 가 있는 목록은 id 끼리 합치고, 나머지는 새것으로 바꾼다. 둘 다 고치지 않고 새로 만든다"""
    if isinstance(a, dict) and isinstance(b, dict):
        return {**a, **{k: _merge(a[k], v, k) if k in a else v for k, v in b.items()}}
    if key == "memories" and isinstance(a, list):
        return a + [m for m in b if m not in a]
    if isinstance(b, list) and b and all(isinstance(v, dict) and "id" in v for v in b) and isinstance(a, list):
        new = {v["id"]: v for v in b}
        return [_merge(v, new.pop(v["id"])) if v["id"] in new else v for v in a] + list(new.values())
    return b


FIELDS = ("clues", "characters", "objects", "docs", "extras", "glossary", "stage")


def _apply(raw: Content, picked: tuple[int, ...]) -> Content:
    out = {f: getattr(raw, f) for f in FIELDS}
    out["clues"] = {**raw.clues, **raw.days.get("clues", {})}
    marks: dict[str, str] = {}
    for i in picked:
        p = raw.days["patches"][i]
        for f in FIELDS:
            if f in p:
                out[f] = _merge(out[f] if out[f] else type(p[f])(), p[f])
        for o in p.get("objects", {}):
            marks[o] = f"{marks.get(o, '')}{i},"
    return replace(raw, **out, marks=marks, raw=raw)


_made: dict = {}


def at(content: Content, s: GameState) -> Content:
    """이 순간의 내용. 1일차이거나 days.json 이 비었으면 원래 그대로다"""
    raw = content.raw or content
    if not raw.days:
        return raw
    picked = tuple(i for i, p in enumerate(raw.days.get("patches", [])) if holds(p.get("when"), s))
    key = (id(raw), picked)
    if key not in _made or _made[key].raw is not raw:
        _made[key] = _apply(raw, picked)
    return _made[key]


def shelf(content: Content) -> Content:
    """찾아보기용으로 모든 날의 문서와 기억을 다 펼친 것. 아직 없는 문서는 찾은 뒤에 걸러 낸다 (search.py)"""
    return _apply(content, tuple(range(len(content.days.get("patches", []))))) if content.days else content


# ------------------------------------------------------------------ 줄
def people(content: Content) -> dict:
    return {**content.characters, **(content.extras or {}), **(content.days or {}).get("people", {})}


def _words(content: Content, s: GameState, text: str) -> str:
    """{note_name} 자리에 골라 둔 이름을 넣는다. {note_name:이라고/라고} 는 받침에 따라 갈린다"""
    who = people(content)

    def put(m):
        if m[1] in (wrote := s.flags.get("wrote", {})):      # 직접 쓴 말은 그대로. 사람 이름표로 읽거나 다시 풀지 않는다
            return wrote[m[1]]
        v = s.flags.get(m[1])
        if v is None:
            return m[0]
        name = who[v]["name"] if v in who else str(v)
        if not m[2]:
            return name
        a, _, b = m[2].partition("/")
        n = ord(name[-1]) - 0xAC00
        return name + (a if 0 <= n < 11172 and n % 28 else b)
    return re.sub(r"\{(\w+)(?::([^}]*))?\}", put, text)


def clue_text(content: Content, s: GameState, c: str) -> dict:
    """수첩에 적히는 단서의 이름과 설명"""
    return {"name": content.clues[c]["name"], "text": _words(content, s, content.clues[c]["text"])}


def note(s: GameState, key: str, value, **more) -> None:
    """되돌아보기에 쓸 것을 적어 둔다. 되돌아간 자리에는 redo 가 적힌다"""
    s.notes.append({"key": key, "value": value, **more})


def _effects(content: Content, s: GameState, line: dict, text: str) -> list[str]:
    """줄 하나가 남기는 것: 단서 give, 깃발 flag, 증언 say, 깨진 거짓말 broken. 새로 얻은 단서를 돌려준다"""
    new = [c for c in _all(line.get("give", [])) if c not in s.clues]
    s.clues += new
    for f in _all(line.get("flag", [])):
        s.flags[f] = True
    if say := line.get("say"):
        say = say if isinstance(say, dict) else {}
        npc, lie = say.get("npc", line.get("who")), say.get("lie")
        said = _words(content, s, say["text"]) if "text" in say else text
        tid = say.get("id") or lie or f"d_{zlib.crc32(said.encode()):x}"
        if not any(t.id == tid or (lie and t.lie_id == lie) for t in s.testimonies):
            s.testimonies.append(Testimony(id=tid, npc=npc, text=said, lie_id=lie))
    stamp(s)                                              # 장면이 바뀌기 전에 지금 자리로 적는다
    if line.get("note"):
        note(s, line["note"], line.get("who"))
    for npc, lies in line.get("broken", {}).items():
        had = s.npc[npc].contradicted if npc in s.npc else s.flags.setdefault("xbroken", {}).setdefault(npc, [])
        had += [l for l in lies if l not in had]
        s.flags[f"{npc}_contradicted"] = True
    return new


def _line(content: Content, s: GameState, l: dict) -> dict:
    who = l.get("who") or None
    known = people(content)
    return {"id": who if who in known or who in ("me", "senior") else None, "who": known[who]["name"] if who in known else who or "", "text": _words(content, s, l.get("text", "")),
            **{k: l[k] for k in ("sfx", "face", "show", "pic", "wait", "paper", "clash", "up") if k in l},
            **({"come": dict(zip(s.flags["stand"], l["come"].values())) if s.flags.get("rise") else l["come"]} if "come" in l else {})}      # 저녁상에서 일어선 사람만, 돌에 가까운 자리부터 온다


def run(content: Content, s: GameState, lines, name: str | None = None) -> list[dict]:
    """줄들을 차례로 겪는다: 조건이 맞는 줄만, 남기는 것까지. 화면에 보낼 줄을 돌려준다.
    글자만 적힌 줄은 name 의 말이다. 글도 소리도 없는 줄은 남기기만 하고 안 보낸다"""
    out = []
    for l in _all(lines or []):
        l = {"who": name, "text": l} if isinstance(l, str) else l
        if not holds(l.get("when"), s):
            continue
        if "rows" in l:                                    # 그때 만들어진 줄들 (rumor.py)
            out += run(content, s, s.flags.get("rows", {}).get(l["rows"], []))
            continue
        row = _line(content, s, l)
        new = _effects(content, s, l, row["text"])
        if new and row["text"]:
            row["clue"], *more = [{"id": c, **clue_text(content, s, c)} for c in new]
            if more:
                row["more"] = more
        if row["text"] or {"sfx", "pic", "wait"} & set(row):
            out.append(row)
    return out


def _source(content: Content, t: Testimony) -> dict | None:
    """증언이 나온 자리: 용의자의 사실이나 거짓말, 조연의 화제나 반응. {text, lie_id}"""
    if ch := content.characters.get(t.npc):
        if f := next((f for f in ch["facts"] if f["id"] == t.id), None):
            return f
        lie = next((l for l in ch["lies"] if l["id"] == t.id), None)
        return lie and {"text": lie.get("testimony", lie["statement"])}
    x, key = (content.extras or {}).get(t.npc), t.id.removeprefix(f"x_{t.npc}_")
    if not x:
        return None
    return next((v.get("testimony") for v in x["topics"] + x.get("lies", []) if v["id"] == key), None)


def noted(content: Content, s: GameState) -> list[Testimony]:
    """수첩에 적힌 증언을 지금 말로. '어젯밤' 이라고 적어 둔 말이 날이 지나면 '목요일 밤' 이 된다. 판에 적힌 것은 안 고친다"""
    if not content.raw:
        return [t.model_copy(update={"text": again(t.text)}) for t in s.testimonies]
    out = []
    for t in s.testimonies:
        text, old, new = again(t.text), _source(content.raw, t), _source(content, t)
        out.append(t.model_copy(update={"text": new["text"] if old and new and text == old["text"] else text, "lie_id": t.lie_id or (new or {}).get("lie_id")}))
    return out


def barred(ch: dict, text: str):
    """아직 꺼내면 안 되는 것을 직접 쳤나. 그러면 AI 를 부르지 않고 이 글을 보여 준다 (돈도 안 든다)"""
    flat = re.sub(r"\s", "", text)
    return next((g["lines"] for g in ch.get("gates", []) if text and re.search(g["say"], flat)), None)


# ------------------------------------------------------------------ 토막
def _beats(content: Content) -> list[dict]:
    return (content.days or {}).get("beats", [])


def beat(content: Content, s: GameState) -> dict | None:
    return next((b for b in _beats(content) if b["id"] == s.beat), None)


def enter(content: Content, s: GameState, bid: str) -> None:
    """토막 하나로 들어간다. 조건이 안 맞거나 보여 줄 줄이 없는 장면은 그냥 지나간다"""
    beats = _beats(content)
    i = next(n for n, b in enumerate(beats) if b["id"] == bid)
    for _ in range(len(beats) + 1):
        b = beats[i]
        if holds(b.get("when"), s):
            s.beat, s.at, s.chose, s.miss = b["id"], 0, None, 0
            s.flags.pop("shield", None)
            s.phase, s.talk_session, s.interro = KINDS[b["kind"]], None, None
            if b["kind"] == "free":
                s.flags["roam"] = b["id"]                    # 곁길 장면이 끝나면 여기로 돌아온다
                s.flags.pop("once", None)
                if b.get("once"):                        # 한 가지만 할 수 있다 (rules.once)
                    s.flags["once"] = ""
            if b.get("day", s.day) != s.day:
                bygone(s)
                s.day = b["day"]
                lives.morning(s)
            if b.get("mark"):
                s.mark = lives.shot(s)
            if b["kind"] == "close":
                settle(s, b)
            if b.get("save"):                            # 대결 바로 앞
                lives.before(s)
            if b["kind"] != "scene" or any(holds(l.get("when"), s) for l in b["lines"]):
                return
        i = _after(beats, i)
    raise Stuck(bid)


def bygone(s: GameState) -> None:
    """날이 넘어간다. 여태 물은 화제를 적어 둔다 (stale)"""
    s.flags["bygone"] = {k: {n: list(v) for n, v in s.flags.get(k, {}).items()} for k in ("asked", "heard")}


def stale(s: GameState, npc: str, topic: str) -> bool:
    """지난날 이미 물은 화제인가. 다시 물어도 새 말이 없으므로 고르는 목록에서 뺀다. 이어지는 대화가 새로 열렸으면 남긴다.
    전에 저장한 판에는 적어 둔 것이 없으니, 여태 물은 것을 다 지난날 것으로 본다"""
    old = s.flags.get("bygone") or (s.flags if s.day > 1 and s.flags.get("case") != "village" else {})
    return any(topic in old.get(k, {}).get(npc, []) for k in ("asked", "heard")) and not weave.Talk(weave.shelf(s), s, npc, topic, lambda w: holds(w, s)).fresh


def settle(s: GameState, b: dict) -> None:
    """하루 마감. 퍼지는 말은 대본이 정했으므로 깃발은 여기서 바로 켜고, 나눈 말은 미리 써 둔 것으로 채워 둔다. AI 가 쓴 말은 나중에 갈아 끼운다 (app/closing.py)"""
    s.flags[b["close"]["flag"]] = True
    s.nights.setdefault(b["id"], {"talks": [p["lines"] for p in b["close"]["pairs"]], "asked": False})


def rewind(content: Content, s: GameState) -> GameState:
    """나쁜 결말에서, 표시해 둔 토막의 처음으로. 그 뒤에 고른 것과 쓴 것은 다 없던 일이 된다"""
    b = beat(content, s)
    if not b or not b.get("again") or not s.mark:
        raise Stuck(s.beat)
    new = GameState.model_validate_json(s.mark).model_copy(update={"sid": s.sid, "mark": s.mark, "dawn": s.dawn, "notes": [*s.notes, {"key": "redo", "value": s.beat}], "nights": s.nights})
    if calls := s.flags.get("ai_calls"):                  # 이미 부른 AI 횟수는 없던 일이 안 된다 (돈)
        new.flags["ai_calls"] = calls
    return new


def start(content: Content, s: GameState) -> None:
    """1일차부터 토막으로 된 사건의 처음"""
    enter(content, s, _beats(content)[0]["id"])
    if rev := content.days.get("rev"):
        s.flags["rev"] = rev


def _after(beats: list[dict], i: int) -> int:
    b = beats[i]
    if "to" in b:
        return next(n for n, x in enumerate(beats) if x["id"] == b["to"])
    for n in range(i + 1, len(beats)):
        if b.get("aside") or not beats[n].get("aside"):      # 곁길(aside)은 가리켜야만 들어간다
            return n
    raise Stuck(b["id"])


def heal(content: Content, s: GameState) -> None:
    """저장한 뒤에 대본이 바뀌어 그 토막이 없어졌으면 그날의 처음으로 간다"""
    if s.beat and _beats(content) and s.flags.get("rev") != (rev := content.days.get("rev")):      # 줄 번호가 다 바뀌었다. 보던 장면을 처음부터
        s.flags["rev"], s.flags["looks"], s.at, s.chose, s.miss = rev, {}, 0, None, 0
    if s.beat and not beat(content, s) and _beats(content):
        enter(content, s, next((b["id"] for b in _beats(content) if b.get("day") == s.day), _beats(content)[0]["id"]))


def has_next(content: Content) -> bool:
    return bool(_beats(content))


def play(content: Content, s: GameState) -> tuple[list[dict], dict | None]:
    """장면을 다음 물음까지 겪는다. (보여 줄 줄, 물음). s 에 남기는 것까지 적히므로, 보기만 할 때는 베낀 판을 넘긴다"""
    b = beat(content, s)
    if not b or b["kind"] != "scene":
        raise Stuck(s.beat)
    rows = []
    if s.chose:                                              # 방금 고른 답에 딸린 말부터
        i, k = s.chose
        rows += run(content, s, _choices(b["lines"][i])[k].get("then", []) if k >= 0 else [])
        s.chose = None
    while s.at < len(b["lines"]):
        l = b["lines"][s.at]
        stop = _choices(l) or "write" in l or "gossip" in l
        if stop and holds(l.get("when"), s):
            return rows, l
        rows += run(content, s, [l]) if not stop else []
        s.at += 1
    return rows, None


def _choices(line: dict) -> list[dict]:
    return line.get("ask") or line.get("pick") or line.get("look") or []


def scenery(content: Content, s: GameState) -> str:
    """지금 줄까지 오는 동안 걸린 마지막 그림. 장면 도중에 이어서 해도 같은 그림이 걸리게"""
    b = beat(content, s) or {}
    return next((l["pic"] for l in reversed(b.get("lines", [])[:s.at]) if "pic" in l and holds(l.get("when"), s)), b.get("pic", ""))      # 토막의 pic: 처음부터 걸려 있는 그림


# ------------------------------------------------------------------ 직접 쓰기와 볼 것 고르기 (수상한 마을)
WRITE_MAX = 10


def write(s: GameState, l: dict, pick) -> None:
    """친 말을 그대로 적어 둔다. 거르지 않는다. <key>_is = blank 빈칸 · read 에 적힌 이름 · some 나머지"""
    text = re.sub(r"\s+", " ", "".join(c for c in str(pick or "") if c.isprintable() or c.isspace() or c == "\u200d")).strip()[:l.get("max", WRITE_MAX)].rstrip(" \u200d")
    key, flat = l["write"], text.lower()
    plain = l.get("unless") and re.search(l["unless"], flat)
    kind = next((k for k, w in l.get("read", {}).items() if not plain and re.search(w, flat)), "some") if text else "blank"
    s.flags.setdefault("wrote", {})[key] = text or l.get("blank", "")
    s.flags[f"{key}_is"] = kind


def _looked(s: GameState, i: int) -> list:
    return s.flags.setdefault("looks", {}).setdefault(f"{s.beat}:{i}", [])


def _look(content: Content, s: GameState, l: dict, i: int, pick) -> dict:
    """하나를 본다. 몇 개든 볼 수 있고, need 를 다(그리고 count 개 이상) 보았거나 out 이 달린 것을 고르면 넘어간다.
    enter 가 달린 것은 처음 고를 때 그 곁길로 들어간다. 다녀오면 다시 여기다"""
    o = next((o for o in l["look"] if o["id"] == pick and holds(o.get("when"), s)), None)
    if not o:
        raise KeyError(pick)
    seen = _looked(s, i)
    rows = run(content, s, o["again"] if pick in seen and "again" in o else o.get("then", []))
    if first := pick not in seen:
        seen.append(pick)
    if first and o.get("enter"):
        enter(content, s, o["enter"])
        return {"ok": True, "lines": rows}
    done = bool(o.get("out") or (l.get("need") or l.get("count")) and set(l.get("need", [])) <= set(seen) and len(seen) >= l.get("count", 0))
    if done:
        s.at, s.chose, s.miss = i + 1, None, 0
    return {"ok": done, "lines": rows}


def question(content: Content, s: GameState, l: dict | None) -> dict | None:
    """화면에 보내는 물음. 무엇이 맞는지는 안 보낸다"""
    if not l:
        return None
    if "write" in l:
        return _line(content, s, l) | {"at": s.at, "write": l["label"], "max": l.get("max", WRITE_MAX)} | {k: l[k] for k in ("wait", "book") if k in l} | ({"rise": True} if l.get("rise") else {})      # label: 빈칸에 옅게 깔리는 안내 글
    if "gossip" in l:                                        # 마을 사람들이 소문을 전하는 동안 걸어 다닌다 (rumor.py)
        return {"at": s.at, "gossip": True}
    if "look" in l:
        seen = _looked(s, s.at)
        return _line(content, s, l) | {"at": s.at, **{k: l[k] for k in ("bag", "also", "inside") if k in l}, "look": [
            {"id": o["id"], "text": _words(content, s, o["text"]), "seen": o["id"] in seen, **{k: o[k] for k in ("talk", "box", "out") if k in o}}
            for o in l["look"] if holds(o.get("when"), s)]}
    slip = {"slip": again(slips.of(l["who"], s)["line"])} if "slip" in l and slips.fresh(l["slip"]["id"], s) else {}
    return _line(content, s, l) | slip | {"at": s.at, "pick": "pick" in l, **{k: True for k in ("book", "bare") if l.get(k)},      # book: 고르는 동안 수첩을 펴 볼 수 있다 · bare: 그림이 다 보이게 글을 내린다
                                   "options": [{"id": i, "text": o["text"]} for i, o in enumerate(l.get("ask", [])) if holds(o.get("when"), s)]}


def answer(content: Content, s: GameState, i: int, pick) -> dict:
    """물음에 답한다. i = 몇 번째 줄의 물음인가. 이미 지난 물음이면 아무 일도 없다 (끊겼다가 두 번 온 답)"""
    trial = s.model_copy(deep=True)
    if play(content, trial)[1] is None or trial.at != i:
        return {"ok": True, "lines": []}
    _, l = play(content, s)
    if "write" in l:
        write(s, l, pick)
        if "must" in l and s.flags[f"{l['write']}_is"] != l["must"]:      # 맞혀야 넘어가는 물음. 몇 번이든 다시 쓸 수 있고 잃는 것은 없다
            return {"ok": False, "lines": run(content, s, l["wrong"])}
        s.at, s.chose, s.miss = i + 1, None, 0
        return {"ok": True, "lines": []} | {k: True for k in ("spread", "rise", "after") if l.get(k)}      # 친 말로 일이 벌어진다: 소문(rumor.py), 저녁상과 다음 날 인사(rise.py)
    if "gossip" in l:
        log = s.flags["gossip"]["log"]
        if isinstance(pick, int) and 0 <= pick <= len(log):
            return {"ok": False, "lines": [], "hop": pick}
        if pick != "end":
            raise KeyError(pick)
        s.at, s.chose, s.miss = i + 1, None, 0
        return {"ok": True, "lines": []}
    if "look" in l:
        return _look(content, s, l, i, pick)
    if pick == "slip":                                       # 말실수를 짚는다. 이것만으로는 안 깨진다
        if "slip" not in l or not slips.fresh(l["slip"]["id"], s):
            raise KeyError(pick)
        slips.point(l["slip"]["id"], l["who"], s)
        return {"ok": False, "slip": True, "lines": run(content, s, l["slip"]["then"])}
    opts = list(enumerate(_choices(l)))
    if "pick" in l:
        if pick not in s.clues:
            raise KeyError(pick)
        usable = [k for k, o in opts if o.get("ok") and set(_all(o["clue"])) & set(s.clues)]
        k = next((k for k, o in opts if pick in _all(o["clue"])), next((k for k, o in opts if o["clue"] == "default"), None))
    else:
        usable = [k for k, o in opts if o.get("ok") and holds(o.get("when"), s)]
        k = next((k for k, o in opts if k == pick and holds(o.get("when"), s)), None)
        if k is None:
            raise KeyError(pick)
    if usable and l.get("note") and "pick" in l:
        note(s, l["note"], pick, ok=k is not None and l_ok(l, k), beat=s.beat)
    if not usable:                                           # 맞는 것을 하나도 안 가졌다. 막히지 않게 아무거나 받는다
        k = -1
    elif k is None or not l_ok(l, k):
        s.miss += 1
        lives.lose(s)
        nudge = l.get("nudge")
        return {"ok": False, "lines": run(content, s, _choices(l)[k].get("then", []) if k is not None else []) + (run(content, s, nudge["lines"]) if nudge and s.miss == nudge["after"] else [])}
    s.flags.pop("shield", None)
    if k >= 0 and l.get("set"):
        o = _choices(l)[k]
        s.flags[l["set"]] = o.get("id") or o.get("text") or pick
    if k >= 0 and l.get("note") and "pick" not in l:
        note(s, l["note"], _choices(l)[k].get("id", k), text=_choices(l)[k]["text"])
    s.at, s.chose, s.miss = i + 1, [i, k], 0
    return {"ok": True, "lines": []}


def l_ok(line: dict, k: int) -> bool:
    return bool(_choices(line)[k].get("ok"))


def due(content: Content, s: GameState) -> bool:
    """돌아다니는 낮이 저절로 이어질 때인가 (until 이 있는 토막만: 민박집에서 방을 물었다)"""
    b = beat(content, s)
    return bool(b and b["kind"] == "free" and b.get("until") and holds(b["until"], s))


def _raw(content: Content) -> dict:
    return (content.raw or content).days or {}


def left(must: list[dict], s: GameState) -> list[dict]:
    """꼭 할 것 가운데 남은 것. when 이 없는 것은 문으로 들어가는 것처럼, 하면 바로 다음 장면이 되는 일이다"""
    return [m for m in must if "when" not in m or not holds(m["when"], s)]


def _here(content: Content, s: GameState) -> dict | None:
    """꼭 할 것이 적힌 자리: 돌아다니는 토막이거나 1일차의 낮"""
    b = beat(content, s)
    if b:
        return b if b["kind"] == "free" else None
    return _raw(content).get("day1", {}) if not s.beat and s.phase == "day" else None


def can_leave(content: Content, s: GameState) -> bool:
    """넘어가는 단추를 눌러 볼 수 있는 때인가. 다 했는지와는 상관없다: 화면에는 이것만 나간다"""
    return _here(content, s) is not None


def ready(content: Content, s: GameState) -> bool:
    """꼭 할 것을 다 했나. 이 답은 화면으로 안 나간다"""
    b = _here(content, s)
    return b is not None and not left(b.get("must", []), s)


def leftover(content: Content, s: GameState) -> list[dict]:
    return left((_here(content, s) or {}).get("must", []), s)


def hint(content: Content, s: GameState) -> str:
    """플레이어가 힌트를 눌렀다. 남은 것 하나를, 장소나 사람 이름까지만"""
    return next((m["hint"] for m in leftover(content, s)), "")


def nudge(must: list[dict], s: GameState) -> str:
    """새로 알아낸 것 없이 오래 헤맨다. 남은 것 하나를 정해진 글로 (nudge 가 없으면 hint). 같은 일로 두 번은 안 한다. AI 는 안 쓴다"""
    said = s.flags.setdefault("nudged", [])
    m = next((m for m in must if m["hint"] not in said), None)
    if m:
        said.append(m["hint"])
    return m.get("nudge", m["hint"]) if m else ""


def refusal(content: Content) -> str:
    """덜 했을 때 하는 한마디"""
    return _raw(content).get("no", "")


def forward(content: Content, s: GameState, met: str | None = None) -> None:
    """다음 토막으로. 1일차에서는 밤이 된 뒤에만. met: 이 사람에게 말을 걸었다 (토막의 meet 에 있으면 그 대화가 다음 장면이다)"""
    b = beat(content, s)
    if not b:
        if not has_next(content) or s.phase != "evening":
            raise Stuck("day1")
        enter(content, s, _beats(content)[0]["id"])
        return
    if b["kind"] in ("final", "end") or (b["kind"] == "free" and met not in b.get("meet", []) and not due(content, s) and not ready(content, s)):
        raise Stuck(b["id"])
    if b["kind"] == "scene":
        trial = s.model_copy(deep=True)
        if play(content, trial)[1]:
            raise Stuck(b["id"])
        play(content, s)
    beats = _beats(content)
    to = beats[_after(beats, beats.index(b))]
    if "to" in b and to["kind"] == "free" and to["id"] != (was := s.flags.get("roam")):      # 저녁에 들른 뒷마당에서 나와도 저녁이다
        to = next((x for x in beats if x["id"] == was and x.get("day", s.day) == s.day), to)
    enter(content, s, to["id"])


# ------------------------------------------------------------------ 지목
def _filled(s: GameState, slot: dict) -> list[str]:
    return s.flags.get("envelope", {}).get(slot["id"], [])


def _full(s: GameState, slot: dict) -> bool:
    return len(_filled(s, slot)) >= slot.get("need", 1)


def _done(s: GameState, b: dict) -> str | None:
    """이름도 칸도 다 찼으면 선배가 하는 말. 이름이 맞는지는 말하지 않는다"""
    return b.get("done") if s.flags.get("accused") and all(_full(s, x) for x in b["slots"]) else None


def final(content: Content, s: GameState, do: str, name=None, slot=None, clue=None) -> dict:
    """봉투. 증거가 칸에 맞는지는 이름과 상관없이 정한다. 그래야 돌려주는 말로 이름이 새지 않는다"""
    b = beat(content, s)
    if not b or b["kind"] != "final":
        raise Stuck(s.beat)
    if do == "name":
        if name is not None and name not in b["suspects"]:
            raise KeyError(name)
        first = "accused" not in s.flags and name is not None
        if name is None:
            s.flags.pop("accused", None)
        else:
            s.flags["accused"] = name
        return {"ok": True, "line": _words(content, s, b["wrote"]) if first and b.get("wrote") else None, "done": _done(s, b) if first else None}
    if do in ("put", "take"):
        x = next((x for x in b["slots"] if x["id"] == slot), None)
        if not x or clue not in s.clues:
            raise KeyError(clue)
        have = s.flags.setdefault("envelope", {}).setdefault(slot, [])
        if do == "take":
            have[:] = [c for c in have if c != clue]
            return {"ok": True, "line": None}
        if clue not in x["ok"]:
            note(s, "show", clue, ok=False, beat=b["id"])
            return {"ok": False, "line": x["no"].get(clue, x["no"]["default"])}
        new = clue not in have
        if new:
            have.append(clue)
        return {"ok": True, "line": b["fits"] if _full(s, x) else x.get("part", {}).get(clue, b["fits"]), "done": _done(s, b) if new else None}
    if do == "back":
        if not b.get("back") or s.flags.get("looked_back"):
            raise Stuck("back")
        s.flags["looked_back"] = True
        enter(content, s, b["back"])
        return {"ok": True, "line": None}
    if do == "close":
        who = s.flags.get("accused")
        note(s, "who", who or "none", text=people(content)[who]["name"] if who else b.get("none", ""))
        s.flags["ending"] = "miss" if who and who != b["culprit"] else "truth" if who and all(_full(s, x) for x in b["slots"]) else "closed"
        beats = _beats(content)
        enter(content, s, beats[_after(beats, beats.index(b))]["id"])
        return {"ok": True, "line": None}
    raise KeyError(do)


# ------------------------------------------------------------------ 화면에 보내는 것
def public(content: Content, s: GameState) -> dict:
    """지금 토막. 정답(ok, culprit, 결말 이름, 다음에 올 것)은 하나도 안 보낸다"""
    b = beat(content, s)
    out = {"has_next": has_next(content), "leave": can_leave(content, s), "beat": None, "stage": content.stage or {}, "fresh": [o for o, m in content.marks.items() if s.flags.get("looked", {}).get(o) != m]}
    if not b:
        return out
    row = {"id": b["id"], "kind": b["kind"], **{k: b[k] for k in ("place", "with", "time", "places", "closed", "title", "note", "seats", "open", "me", "walk", "mute", "face", "focus", "tight", "desk", "meet") if k in b}}
    if b.get("stood") in (True, s.flags.get("stand_is")) and s.flags.get("rise"):               # 저녁상에서 일어선 사람만 서 있다
        row["only"] = [*s.flags["stand"], "tak"]
    if b["kind"] == "free":
        row["due"] = due(content, s)
    if b["kind"] == "close":                                 # 무슨 말을 했는지는 안 보낸다. 누가 만났는지뿐이다
        c, known = b["close"], people(content)
        row |= {"remark": b.get("remark", ""), "met": {"lead": c["lead"], "tail": c.get("tail", ""), "pairs": [[known[n]["name"] for n in pair(p)] for p in c["pairs"]]}}
    if b["kind"] == "end" and b.get("again") and s.mark:
        row["again"] = True
    if b["kind"] == "night":
        row["people"] = b.get("people", list(content.characters))
    if b["kind"] == "final":
        empty = [x.get("nth", x["label"]) for x in b["slots"] if not _filled(s, x)]
        part = any(_filled(s, x) and not _full(s, x) for x in b["slots"])      # 넣기는 했는데 모자란 칸
        who, known = s.flags.get("accused"), people(content)
        row |= {"text": b["text"], "none": b["none"], "suspects": [{"id": i, "name": known[i]["name"]} for i in b["suspects"]], "name": who,
                "slots": [{"id": x["id"], "label": x["label"], "clues": _filled(s, x), "full": _full(s, x), "count": x.get("need", 1)} for x in b["slots"]],
                "closing": b["blank"] if not who else b["short"].format(slots=", ".join(empty)) if empty else b.get("thin", b["blank"]) if part else b["full"],
                "back": bool(b.get("back")) and not s.flags.get("looked_back")}
    return out | {"beat": row}


def pair(p: dict) -> list[str]:
    """하루 마감에 만난 두 사람. 먼저 말한 사람부터"""
    return list(dict.fromkeys(l["who"] for l in p["lines"]))


def lead(content: Content, s: GameState) -> str:
    b = beat(content, s) or {}
    return next((l["text"] for l in b.get("lead", []) if holds(l.get("when"), s)), "")


# ------------------------------------------------------------------ 글 옮긴 뒤 검사
def problems(content: Content) -> list[str]:
    """days.json 의 틀린 이름을 찾는다. 빈 목록이면 괜찮다"""
    d, bad = content.days or {}, []
    if not d:
        return bad
    clues, beats = {**content.clues, **d.get("clues", {})}, d.get("beats", [])
    known, ids = people(shelf(replace(content, days={**d, "patches": [{**p, "when": None} for p in d.get("patches", [])]}))), [b["id"] for b in beats]
    probe = GameState(sid="probe")

    def when(w, where):
        try:
            holds(w, probe)
            for x in [(w or {}).get("not"), *(w or {}).get("any", [])]:
                when(x, where) if x else None
        except (ValueError, TypeError, AttributeError) as e:
            bad.append(f"{where}: {e}")
        for c in _all((w or {}).get("clue", [])):
            clue(c, where)
        for n, t in (w or {}).get("told", {}).items():
            if n not in known or t and t not in [x["id"] for x in known[n].get("topics", [])]:
                bad.append(f"{where}: 없는 화제 {n}.{t}")

    def clue(c, where):
        if c not in clues:
            bad.append(f"{where}: 없는 단서 {c}")

    def walk(o, where):
        if isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{where}.{v['id'] if isinstance(v, dict) and 'id' in v else i}")
        elif isinstance(o, dict):
            if "when" in o and "statement" not in o:         # 거짓말의 when 은 rules.py 의 형식이다
                when(o["when"], where)
            for c in _all(o.get("give", [])) + ([o["clue"]] if isinstance(o.get("clue"), str) and o["clue"] != "default" else []):
                clue(c, where)
            for k, v in o.items():
                if k not in ("when", "unlock"):
                    walk(v, f"{where}.{k}")
    walk({k: d[k] for k in ("day1", "beats", "patches") if k in d}, "days")
    if len(set(ids)) != len(ids):
        bad.append("beats: 같은 id 가 둘")
    for b in beats:
        for k in ("to", "back"):
            if k in b and b[k] not in ids:
                bad.append(f"{b['id']}.{k}: 없는 토막 {b[k]}")
        for o in [o for l in b.get("lines", []) for o in l.get("look", [])]:
            if "enter" in o and o["enter"] not in ids:
                bad.append(f"{b['id']}.{o['id']}: 없는 토막 {o['enter']}")
        if b.get("kind") == "free" and not b.get("must") and not b.get("once"):
            bad.append(f"{b['id']}: 꼭 할 것(must)이 없다")
        if b.get("kind") not in KINDS:
            bad.append(f"{b['id']}: 모르는 종류 {b.get('kind')}")
        for p in b.get("close", {}).get("pairs", []):
            if len(pair(p)) != 2 or [l["who"] for l in p["lines"]] != pair(p) * 2 or not set(pair(p)) <= set(known) & set(b["close"]["cast"]):
                bad.append(f"{b['id']}: 두 사람이 번갈아 두 번씩이 아니다 {pair(p)}")
        for i, l in enumerate(b.get("lines", [])):
            if _choices(l) and "look" not in l and not any(o.get("ok") for o in _choices(l)):
                bad.append(f"{b['id']}.lines.{i}: 맞는 답이 없다")
        for n in (b.get("suspects") or []) + (b.get("people") or []) + ([b["with"]] if "with" in b else []):
            if n not in known:
                bad.append(f"{b['id']}: 없는 사람 {n}")
        for x in b.get("slots", []):
            for c in x["ok"]:
                clue(c, f"{b['id']}.{x['id']}")
    return bad
