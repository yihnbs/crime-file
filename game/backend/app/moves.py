"""대화가 끝난 뒤 인물이 스스로 하는 일. 세 에피소드가 같이 쓴다 (글은 content/moves.json).

1. 방금 나와 얘기한 사람이 정한다: 다른 사람에게 알린다 (tell) / 혼자 알고 있는다 (keep)
2. 전해 들은 사람이 정한다: 나에게 먼저 다가가 말을 건다 (go) / 모르는 척한다 (stay)
   아무에게도 안 알렸으면, 멀리서 둘이 얘기하는 것을 본 사람이 정한다. 그 사람은 무슨 얘기였는지 모른다
go 를 고르면 화면에서 그 사람이 걸어와 말을 건다 (js/visit.js). 전해 들은 것은 그 사람의 기억에 남아 뒤의 대답에 쓰인다.

에피소드마다 달라지는 것 (Office · Village · Ward):
- 상장 전야: 들은 것이 심문까지 간다
- 수상한 마을: 들은 사람의 마음(heart)이 달라진다. 저녁상에서 누가 내 편에 서는지가 거기서 갈린다
- 기억을 잃은 목격자: 옆방의 형사에게 가서 알릴 수도 있다. 그러면 형사가 나를 믿는 정도가 달라진다

둘은 따로 부른다. 뒷사람은 앞사람이 전한 말이나 제가 본 것만 안다. AI 가 꺼졌으면 정해 둔 사람이 정해 둔 말로 온다.
여기서는 판을 저장하지 않는다. 정한 것은 기다리게 두고, 화면이 받아 갈 때(take) 적는다. 그사이 한 대화를 덮어쓰지 않게.
코드가 지키는 것: 아직 못 할 말과 비밀은 못 꺼낸다 · 한 사람은 한 토막에 한 번만 전한다 · 한 토막에 VISITS 번까지만 온다 · 마음과 믿음은 한 번에 FEEL 만큼만 바뀐다
"""
import re
import time

from . import days, rules, village_minds
from .lang import BASE, now, read
from .llm import LLMError
from .npc_agent import GAME_CALLS, contains_secret
from .psych import limit_sentences
from .state import GameState
from .suspect import HAN, made_up, says

WAIT, TURNS, LOOKS, MAX, LINES, VISITS, FEEL = 22.0, 4, 2, 130, 3, 2, 8
_text = {"type": "string"}


class Office:
    """「상장 전야」의 용의자 셋"""
    key = "ipo"

    def __init__(self, content, s: GameState):
        self.content, self.s, self.cast = content, s, content.characters
        self.d = read("moves")["cases"][self.key]

    def open(self) -> bool:
        """지금 누가 스스로 움직여도 되는 때인가"""
        b = days.beat(self.content, self.s)
        return not self.s.interro and self.s.phase == "day" and not (b and (b["kind"] != "free" or b.get("mute")))

    def spot(self) -> str:
        return self.s.beat or f"day{self.s.day}"

    def name(self, n: str) -> str:
        return self.cast[n]["name"]

    def who(self, n: str) -> dict:
        c = self.cast[n]
        return {"persona": c["persona"], "speech": c["speech_style"], "wants": f"바라는 것: {c['agent']['goal']}\n겁내는 것: {c['agent']['fear']}"}

    def history(self, n: str) -> list:
        return self.s.npc[n].history

    def asked(self, n: str) -> int:
        return sum(h["who"] == self.d["me"] for h in self.history(n))

    def secrets(self, n: str) -> list[dict]:
        return [*rules.hidden_facts(self.content, self.s, n), *(f for o, c in self.cast.items() if o != n for f in c["facts"] if f.get("secret")),
                {"id": "first", "keywords": self.d["asks"].get(n, [])}]      # 내가 먼저 물어야 나오는 얘기

    def spills(self, n: str, line: str) -> bool:
        """낱말로는 못 거르는, 아직 못 할 말인가"""
        return False

    def knows(self, n: str) -> str:
        """원래 아는 것. 백수아는 '백 대리', 강태오는 '강 대표' 로도 부른다"""
        return " ".join([self.cast[n]["persona"], *(f"{c['name']} {c['name'][0]} 대표 {c['name'][0]} 대리" for c in self.cast.values())])

    def far(self, n: str) -> list[str]:
        """눈앞에 없어도 찾아가 알릴 수 있는 사람"""
        return []

    def remember(self, memory, n: str, text: str) -> None:
        memory.remember(n, self.s.sid, text, 3)

    def recall(self, memory, n: str, query: str) -> list[str]:
        """제 기억(VectorDB)에서 지금 떠올려도 되는 것만. 이번 판에 새로 들은 말도 나온다"""
        hidden = self.secrets(n)
        rows = memory.recall(n, query, self.s.sid, 0.0, k=6, blocked={f["id"] for f in hidden})
        return [r["text"] for r in rows if not contains_secret(r["text"], [f for f in hidden if f.get("keywords")]) and not self.spills(n, r["text"])][:3]

    def feel(self, n: str, by: int) -> str | None:
        """들은 일로 달라진 마음을 판에 적는다. 내가 알아챌 만하면 혼잣말 한 줄"""


class Village(Office):
    """「수상한 마을」의 이웃 아홉"""
    key = "village"

    def __init__(self, content, s: GameState):
        super().__init__(content, s)
        self.data = read("village/minds")
        self.cast, self.made = self.data["people"], {}

    def mind(self, n: str) -> dict:
        if n not in self.made:
            self.made[n] = village_minds.character(self.data, self.s, n)
        return self.made[n]

    def who(self, n: str) -> dict:
        return {"persona": self.mind(n)["persona"], "speech": self.mind(n)["speech_style"], "wants": self.d["mood"].get(village_minds.heart(self.s, n) or "", "")}

    def history(self, n: str) -> list:
        return self.s.flags.setdefault("ai_talk", {}).setdefault(n, {}).setdefault("history", [])

    def asked(self, n: str) -> int:
        return max(super().asked(n), len(self.s.flags.get("heard", {}).get(n, [])))      # AI 가 꺼져 있으면 나눈 말을 따로 안 적는다

    def secrets(self, n: str) -> list[dict]:
        return [self.mind(n)["facts"][-1]]

    def knows(self, n: str) -> str:
        m = self.mind(n)
        return " ".join([m["persona"], *(f["text"] for f in m["facts"]), *(x["text"] for x in m["memories"])])

    def remember(self, memory, n: str, text: str) -> None:
        memory.remember(f"v_{n}", self.s.sid, text, 3)

    def recall(self, memory, n: str, query: str) -> list[str]:
        drawer = village_minds._Drawer(memory, n, [m["text"] for m in self.mind(n)["memories"]], self.secrets(n)[0]["keywords"])
        return [r["text"] for r in drawer.recall(query, self.s.sid)][:4]

    def feel(self, n: str, by: int) -> str | None:
        talk, felt = self.s.flags.setdefault("ai_talk", {}).setdefault(n, {}), village_minds.heart(self.s, n)
        talk["trust"] = max(0, min(100, talk.get("trust", 50) + by))
        return village_minds.moved(self.s, n, felt)


class Ward(Office):
    """「기억을 잃은 목격자」의 병실 사람들. w 는 witness.py 의 Witness"""
    key = "witness"

    def __init__(self, w, s: GameState):
        super().__init__(w.content, s)
        self.w = w

    def open(self) -> bool:
        return self.s.flags["chapter"] >= 2 and not self.s.flags.get("ending") and not self.w.det.file(self.s.sid)["ask"]      # 형사가 따지러 오는 중이면 그게 먼저다

    def spot(self) -> str:
        return f"ch{self.s.flags['chapter']}"

    def who(self, n: str) -> dict:
        return {"persona": self.cast[n]["persona"], "speech": self.cast[n]["speech_style"], "wants": ""}

    def secrets(self, n: str) -> list[dict]:
        names = [{"id": k, **h} for k, h in self.w.case["hush"].items()] if n == "det" else []      # 형사는 내가 꺼내지 않은 이름을 먼저 안 꺼낸다
        return [*(f for o in self.cast for f in rules.hidden_facts(self.content, self.s, o)), *names]

    def spills(self, n: str, line: str) -> bool:
        told = {t.id for t in self.s.testimonies}
        return any(f"w_{o}_{h['id']}" not in told and re.search(h["key"], line, re.I) for o, c in self.cast.items() for h in c.get("hidden", [])) \
            or any("leak" in t and t["id"] not in self.s.flags["heard"].get(o, []) and re.search(t["leak"], line) for o, c in self.cast.items() for t in c["topics"])

    def knows(self, n: str) -> str:
        return " ".join([self.cast[n]["persona"], self.d["around"], *(c["name"] for c in self.cast.values()), *(t.text for t in self.s.testimonies if t.npc == n)])

    def far(self, n: str) -> list[str]:
        return [] if n == "det" else ["det"]

    def feel(self, n: str, by: int) -> str | None:
        if n != "det":
            self.s.npc[n].trust = max(0, min(100, self.s.npc[n].trust + by))
            return None
        f = self.w.det.file(self.s.sid)
        belief = max(0, min(100, f["belief"] + by))
        self.w.store.put_casefile(self.s.sid, f | {"belief": belief, "delta": belief - f["belief"]})


def side(content, s: GameState):
    return (Village if s.flags.get("case") == "village" else Office)(content, s)


def _tool(name: str, about: str, **props) -> dict:
    return {"name": name, "strict": True, "description": about, "input_schema": {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}}


def _at(c) -> dict:
    """이 토막에서 누가 전했고 누가 왔나"""
    return c.s.flags.setdefault("moves", {}).setdefault(c.spot(), {"told": [], "came": []})


def due(c, npc: str, near: list[str]) -> list[str]:
    """이 사람이 말을 전할 수 있는 상대. 없으면 아무 일도 안 생긴다"""
    if now.get() != BASE or npc not in c.cast or not c.open():
        return []
    at = _at(c)
    if npc in at["told"] or len(at["came"]) >= VISITS or c.asked(npc) < 2:      # 인사만 하고 간 사람 얘기는 전할 것이 없다
        return []
    return [n for n in dict.fromkeys([*near, *c.far(npc)]) if n != npc and n in c.cast and n not in at["came"]]


def _bad(c, npc: str, line: str, known: str, found: str = "") -> str | None:
    """하면 안 되는 말이면 그 까닭. 비밀의 낱말은 내가 꺼냈거나 전해 들은 것(known)만 쓸 수 있다. 제 기억에서 찾은 것(found)은 시각과 이름의 근거만 된다"""
    hidden = [{"id": f["id"], "keywords": [k]} for f in c.secrets(npc) for k in f.get("keywords", []) if not contains_secret(known, [{"id": "said", "keywords": [k]}])]
    why = read("moves")["why"]
    return why["long"] if not line or len(line) > MAX or limit_sentences(line, LINES) != line \
        else why["secret"] if contains_secret(line, hidden) or c.spills(npc, line) or "범인" in line or HAN.search(line) or any(says(k, line) for k in ("blame", "confess", "meta", "promise")) \
        else why["made_up"] if made_up(line, f"{known} {found} {c.knows(npc)}") else None


def _look(c, npc: str, name: str, args: dict, memory) -> str:
    """정하기 전에 스스로 살핀 것. 남의 속마음과 비밀은 안 나온다"""
    d = read("moves")
    if name == "recall":
        try:
            rows = c.recall(memory, npc, args["query"]) if memory else []
        except Exception as e:                            # 기억을 못 찾아도 정할 수는 있다
            print(f"[moves] recall: {e!r}", flush=True)
            rows = []
        return "\n".join(f"- {r}" for r in rows) or d["nothing"]
    at, who = _at(c), args["who"]
    if who not in c.cast:
        return d["nothing"]
    return " ".join([f"{c.name(who)}. {c.cast[who]['role']}.", d["came" if who in at["came"] else "not_came"].format(**c.d["words"]), d["told" if who in at["told"] else "not_told"]])


def _choose(c, npc: str, llm, brief: str, known: str, tools: list[dict], until: float, memory=None) -> dict:
    """살필 것을 스스로 골라 살피고, 하나를 정한다. 못 쓸 말이면 까닭을 알려 주고 다시 시킨다"""
    got, d, steps, found, calls = {}, read("moves"), [], [], []
    others = [n for n in c.cast if n != npc]
    looks = [_tool("recall", d["recall"], query=_text, why=_text), _tool("think_of", d["think_of"], who={"type": "string", "enum": others}, why=_text)]

    def use(name: str, args: dict) -> tuple[str, bool]:
        if name in ("recall", "think_of"):
            if len(steps) >= LOOKS:
                return d["last"], True
            steps.append(name)
            found.append(_look(c, npc, name, args, memory))
            return found[-1], False
        if "line" in args:
            if why := _bad(c, npc, args["line"].strip(), known, " ".join(found)):
                return why, True
        got.update(args, move=name)
        return "ok", False

    who = {**c.who(npc), "habit": c.d["habits"].get(npc) or c.d["habits"]["*"]}
    llm.investigate(d["system"].format(title=c.d["title"], name=c.name(npc), role=c.cast[npc]["role"], **who, **c.d["words"]), brief, [*looks, *tools], use, lambda: bool(got), TURNS, d["last"], until=until, watch=lambda *a: calls.append(a))
    return got | {"looked": steps, "calls": max(1, len(calls))}


def _talked(c, npc: str) -> str:
    return "\n".join(f"{h['who']}: {h['text']}" for h in c.history(npc)[-8:]).replace("{", "(").replace("}", ")")


def decide(c, npc: str, near: list[str], llm, health, memory=None) -> dict | None:
    """누가 누구에게 알리고, 들은 사람이 다가올지. {from, to, told, line, feel, calls, spot} 또는 아무 일도 없으면 None"""
    to = due(c, npc, near)
    if not to:
        return None
    d, w = read("moves"), c.d["words"]
    if not health.on or not hasattr(llm, "investigate") or c.s.flags.get("ai_calls", 0) + 2 * TURNS > GAME_CALLS:
        came = {n for at in c.s.flags["moves"].values() for n in at["came"]}      # 정해 둔 말은 한 사람이 한 판에 한 번만 한다
        x = next((x for x in c.d["script"] if x["from"] in (npc, "*") and x["to"] in to and x["to"] in near and x["to"] not in came and c.s.day <= x.get("until", 99)), None)
        return x and {"from": npc, "to": x["to"], "told": x["told"], "line": x["line"].format(name=c.name(npc)), "feel": 0, "calls": 0, "spot": c.spot()}
    until, talked = time.monotonic() + WAIT, _talked(c, npc)
    try:
        people = "\n".join(f"- {n}: {c.name(n)} ({c.cast[n]['role']})" + ("" if n in near else c.d["far"]) for n in to)
        a = _choose(c, npc, llm, d["after"].format(talked=talked, people=people, **w), talked, [
            _tool("tell", d["tell"].format(**w), to={"type": "string", "enum": to}, line=_text, why=_text), _tool("keep", d["keep"], why=_text)], until, memory)
        told = a["line"].strip() if a["move"] == "tell" else None
        eyes = [n for n in c.d["eyes"] or near if n in to and n in near]
        if not told and not eyes:
            health.ok()
            return None
        who = a["to"] if told else eyes[0]
        mine, feel = _talked(c, who), {"feel": {"type": "integer"}} if c.d["feel"] else {}
        about = " " + c.d["feel"].format(most=FEEL) if feel else ""
        b = _choose(c, who, llm, d["heard" if told else "saw"].format(name=c.d.get("call", {}).get(npc) or c.name(npc), line=told, talked=mine or d["never"], **w), (told or "") + mine, [
            *([_tool("go", d["go"].format(**w) + about, line=_text, why=_text, **feel)] if who in near else []), _tool("stay", d["stay"] + about, why=_text, **feel)], until, memory)
        health.ok()
        return {"from": npc, "to": who, "told": told, "line": (b.get("line") or "").strip() or None, "feel": max(-FEEL, min(FEEL, b.get("feel", 0))), "calls": a["calls"] + b["calls"], "spot": c.spot(), "why": [a["why"], b["why"]], "looked": [a["looked"], b["looked"]]}
    except LLMError as e:                                 # 못 정했으면 아무 일도 안 생긴 것이다. 억지로 오지 않는다
        print(f"[moves] {e}", flush=True)
        return None


def take(c, x: dict, memory) -> dict | None:
    """정한 것을 판에 적는다. 다가오기로 했으면 {who, line, mine}"""
    if x["spot"] != c.spot():                             # 그사이 다음 장면으로 넘어갔다
        return None
    at, d, w = _at(c), read("moves"), c.d["words"]
    c.s.flags["ai_calls"] = c.s.flags.get("ai_calls", 0) + x["calls"]
    at["told"].append(x["from"])
    name, who = c.name(x["from"]), c.name(x["to"])
    if x["told"]:
        c.remember(memory, x["from"], d["did"].format(name=who, line=x["told"], **w))
    c.remember(memory, x["to"], d["got" if x["told"] else "spied"].format(name=name, line=x["told"], **w))
    mine = c.feel(x["to"], x["feel"]) if x["feel"] else None
    if not x["line"]:
        return None
    at["came"].append(x["to"])
    talk = c.history(x["to"])
    talk.append({"who": who, "text": x["line"]})
    talk[:] = talk[-12:]
    return {"who": x["to"], "line": x["line"], "mine": mine}
