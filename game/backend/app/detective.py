"""형사 민상혁이 혼자 하는 수사. 내가 기억을 찾는 동안 형사는 나를 수사한다.

말을 걸어야 대답하는 다른 인물과 달리, 형사는 새로 들은 말이 쌓이면 스스로 움직인다 (화면이 뒤에서 /api/w/detective 를 부른다).

1. 무엇을 확인할지 정하고 도구를 쓴다 (Desk): 내가 한 말 찾기 · 증거와 맞춰 보기 · 옆 침대 할머니 같은 사람에게 묻기
2. 결과를 보고 더 찾을지 정한다. 다 봤으면 decide: 얼마나 믿는지, 찾아가서 따질지 그냥 둘지
3. 판단은 사건철(casefile)에 남는다. 말투, 찾아와서 하는 질문, 마지막 진술과 결말의 말이 거기서 달라진다

AI 가 켜져 있으면 Claude 가 정하고, 꺼졌거나 끊기면 같은 도구를 규칙(content/witness/detective.json)대로 쓴다.
코드가 지키는 것: 형사는 내가 이미 아는 증거만 안다 (답을 흘릴 수 없다) · 실제로 한 말을 찾았을 때만 따진다 · 용의자 이름을 먼저 꺼내지 않는다 ·
한 번에 믿음은 STEP 만큼만 바뀐다 · 한 판에 RUNS 번, 한 번에 TURNS 번만 AI 를 부른다. 범인과 결말의 조건은 여기서 못 바꾼다.
"""
import re

from . import rules
from .lang import now, tr
from .llm import LLMError
from .memory import cosine
from .npc_agent import contains_secret
from .state import GameState

RUNS, TURNS = 6, 4                 # 한 판에 수사 몇 번, 수사 한 번에 AI 를 몇 번까지
STEP = 15                          # 한 번에 바뀌는 믿음의 한도
KEEP = 80                          # 적어 두는 내 말
PEOPLE = ("sunja", "doyun", "sera", "mansu")
FRESH = {"seen": 0, "runs": 0, "chapter": 2, "belief": 50, "delta": 0, "note": None, "steps": [], "ask": None, "asked": [], "lang": "ko"}

_text = {"type": "string"}
TOOLS = [
    {"name": "search_statements", "strict": True,
     "description": "Search your notebook for what Han Yeoreum has said to you or shown you. Returns numbered statements, closest in meaning first.",
     "input_schema": {"type": "object", "properties": {"query": _text}, "required": ["query"], "additionalProperties": False}},
    {"name": "check_evidence", "strict": True,
     "description": "Look through the evidence you hold. Returns the items closest to the query, with their full text.",
     "input_schema": {"type": "object", "properties": {"query": _text}, "required": ["query"], "additionalProperties": False}},
    {"name": "ask_person", "strict": True,
     "description": "Ask someone at the hospital: sunja (the old lady in the next bed), doyun, sera or mansu. Returns what they are willing to say, and what Yeoreum told them (numbered). They may lie.",
     "input_schema": {"type": "object", "properties": {"who": {"type": "string", "enum": list(PEOPLE)}, "question": _text}, "required": ["who", "question"], "additionalProperties": False}},
    {"name": "decide", "strict": True,
     "description": "Finish the investigation. Call this once, when you have checked enough. quotes: numbers of the statements your judgment rests on. note: one sentence for your notebook. "
                    "move: confront (go and question her, needs quotes) or wait. line: exactly what you say to her if you confront, otherwise an empty string.",
     "input_schema": {"type": "object", "properties": {"quotes": {"type": "array", "items": {"type": "integer"}}, "belief_change": {"type": "integer"}, "note": _text,
                                                       "move": {"type": "string", "enum": ["confront", "wait"]}, "line": _text},
                      "required": ["quotes", "belief_change", "note", "move", "line"], "additionalProperties": False}},
]


def hear(s: GameState, npc: str, text: str | None = None, clue: str | None = None) -> None:
    """내가 누구에게 한 말, 보여 준 것을 적어 둔다"""
    said = s.flags.setdefault("said", [])
    said.append({"n": said[-1]["n"] + 1 if said else 1, "to": npc, "ch": s.flags["chapter"], **({"clue": clue} if clue else {"text": text})})
    said[:] = said[-KEEP:]


def stance(belief: int) -> str:
    return "doubt" if belief < 40 else "believe" if belief >= 65 else "unsure"


class Desk:
    """수사 한 번의 책상. 도구를 쓰고, 무엇을 봤는지 적는다"""

    def __init__(self, w, s: GameState, file: dict):
        self.w, self.s, self.file = w, s, file
        self.said = {x["n"]: x for x in s.flags.get("said", [])}
        self.seen: set[int] = set()              # 도구로 실제로 찾아본 말. 여기 있는 것만 근거가 된다
        self.steps: list[dict] = []
        self.verdict: dict | None = None

    def words(self, x: dict) -> str:
        return tr("w.showed", name=self.w.content.clues[x["clue"]]["name"]) if "clue" in x else x["text"]

    def _near(self, query: str, rows: list, text, k: int) -> list:
        """뜻이 가까운 순으로 k 개"""
        if not rows:
            return []
        q, *vecs = self.w.memory.embedder.embed([query] + [text(r) for r in rows])
        return [r for _, r in sorted(zip((-cosine(q, v) for v in vecs), rows), key=lambda p: p[0])[:k]]

    def _log(self, tool: str, query: str, found: list[str], who: str | None = None) -> None:
        self.steps.append({"tool": tool, "query": query[:60], "found": [f[:70] for f in found[:3]], "count": len(found), **({"who": self.w.cast[who]["name"]} if who else {})})

    def _list(self, rows: list[dict]) -> list[str]:
        self.seen |= {r["n"] for r in rows}
        return [f"#{r['n']} ({tr('det.when', n=r['ch'])}) {self.words(r)}" for r in rows]

    def search_statements(self, query: str) -> str:
        rows = self._near(query, [x for x in self.said.values() if x["to"] == "det"], self.words, 5)
        self._log("search_statements", query, [self.words(r) for r in rows])
        return "\n".join(self._list(rows)) or tr("det.nothing")

    def evidence(self) -> list[str]:
        """형사가 가진 증거: 내가 이미 아는 것 가운데 경찰이 준 것과 형사에게 보여 준 것. 내가 모르는 건 형사도 안 꺼낸다"""
        own = {t["clue"] for t in self.w.cast["det"]["topics"] if t.get("clue")} | {"BUTTON", "MSG"}
        shown = {x["clue"] for x in self.said.values() if x["to"] == "det" and "clue" in x}
        return [c for c in self.s.clues if c in own | shown and c not in self.w.mine]

    def check_evidence(self, query: str) -> str:
        c = self.w.clues
        rows = self._near(query, self.evidence(), lambda k: f"{c[k]['name']} {c[k]['text']}", 3)
        self._log("check_evidence", query, [c[k]["name"] for k in rows])
        return "\n\n".join(f"[{k}] {c[k]['name']}\n{c[k]['text']}" for k in rows) or tr("det.nothing")

    def ask_person(self, who: str, question: str) -> str:
        """그 사람이 나에게 이미 한 말까지만 형사에게도 한다. 거짓말도 그대로 한다"""
        if who not in PEOPLE or who not in self.w.present_here(self.s):
            return tr("det.not_here")
        ch, heard = self.w.cast[who], self.s.flags["heard"].get(who, [])
        told = [" ".join(t for _, t in (x["then"]["lines"] if x.get("then") and self.w._past(self.s, x["then"]["after"]) else x["lines"])) for x in ch["topics"] if x["id"] in heard]
        told = self._near(question, told, str, 2)
        rows = self._near(question, [x for x in self.said.values() if x["to"] == who], self.words, 4)
        self._log("ask_person", question, [*told, *(self.words(r) for r in rows)], who)
        self.w.memory.remember(who, self.s.sid, tr("det.remember", question=question, line=" ".join(told) or ch["scripted"]["deflect"]))   # 나중에 이 사람이 형사가 다녀갔다고 말할 수 있다
        return "\n".join([tr("det.says", name=ch["name"], text=" / ".join(told) or ch["scripted"]["deflect"]),
                          tr("det.told", name=ch["name"], list="\n".join(self._list(rows)) or tr("det.nothing"))])

    def decide(self, quotes: list[int], belief_change: int, note: str, move: str, line: str, key: str | None = None) -> str | None:
        """판단을 받아들인다. 받아들일 수 없으면 까닭을 돌려준다"""
        quotes = [n for n in quotes if n in self.seen]
        line = line.strip()
        if move == "confront":
            if not quotes or not line:
                return tr("det.no_quote")
            if self.leaks(line, quotes):
                return tr("det.no_leak")
        if self.leaks(note, quotes):
            note = ""
        self.verdict = {"delta": max(-STEP, min(STEP, belief_change)), "note": note.strip()[:160] or None,
                        "ask": {"text": line[:240], "quotes": quotes, "key": key} if move == "confront" else None}
        return None

    def leaks(self, line: str, quotes: list[int]) -> bool:
        """아직 내가 모르는 비밀이거나, 내가 꺼내지 않은 용의자 이름인가"""
        hidden = [f for n in self.w.cast for f in rules.hidden_facts(self.w.content, self.s, n)]
        mine = " ".join(self.words(self.said[n]) for n in quotes)
        names = [{"id": who, **h} for who, h in self.w.case["hush"].items()]
        return bool(contains_secret(line, hidden + [n for n in names if not contains_secret(mine, [n])]))

    def use(self, name: str, args: dict) -> tuple[str, bool]:
        """AI 가 부른 도구 하나. (결과, 잘못 불렀나)"""
        if name == "decide":
            why = self.decide(**args)
            return why or "ok", bool(why)
        if name not in ("search_statements", "check_evidence", "ask_person"):
            return "unknown tool", True
        return getattr(self, name)(**args), False


class Detective:
    def __init__(self, w, llm, health):
        self.w, self.llm, self.health = w, llm, health

    # ------------------------------------------------------------------ 사건철
    def file(self, sid: str) -> dict:
        return FRESH | (self.w.store.casefile(sid) or {})

    def _match(self, x: dict, rule: dict) -> bool:
        t = x.get("text")
        return bool(t and re.search(rule["say"], t, re.I) and not (rule.get("not") and re.search(rule["not"], t, re.I)))

    def _claims(self, s: GameState, f: dict) -> list[tuple[dict, dict]]:
        """아직 안 따진 것: (규칙, 내 말). 부딪히는 증거를 나도 알 때만"""
        said = [x for x in s.flags.get("said", []) if x["to"] == "det"]
        return [(c, x) for c in self.w.case["claims"] if c["id"] not in f["asked"] and all(self.w.has(s, k) for k in c["needs"])
                for x in [next((x for x in reversed(said) if self._match(x, c)), None)] if x]

    def due(self, s: GameState, f: dict) -> bool:
        """움직일 때인가: 새로 들은 말이 두 마디 넘게 쌓였거나, 앞뒤가 안 맞는 말을 들었거나, 상황이 바뀌었다"""
        if s.flags["chapter"] < 2 or s.flags.get("ending") or f["ask"] or f["runs"] >= RUNS:
            return False
        new = [x for x in s.flags.get("said", []) if x["n"] > f["seen"]]
        return bool(new) and (len(new) >= 2 or s.flags["chapter"] != f["chapter"] or any(x["n"] > f["seen"] for _, x in self._claims(s, f)))

    def public(self, s: GameState) -> dict:
        f = self.file(s.sid)
        mine = f["lang"] == now.get()               # 다른 언어로 적은 것은 보여 주지 않는다. 규칙대로 한 질문은 지금 언어로 다시 쓴다
        ask = f["ask"] and (f["ask"]["text"] if mine else self._again(s, f["ask"]))
        return {"due": self.due(s, f), "ask": ask, "belief": f["belief"], "delta": f["delta"], "stance": stance(f["belief"]), "runs": f["runs"],
                "note": f["note"] if mine else None, "steps": f["steps"] if mine else []}

    def _again(self, s: GameState, ask: dict) -> str:
        rule = next((c for c in self.w.case["claims"] if c["id"] == ask["key"]), None)
        return rule["ask"] if rule else self.w.case["ask_again"]

    # ------------------------------------------------------------------ 수사 한 번
    def work(self, s: GameState) -> None:
        f = self.file(s.sid)
        if not self.due(s, f):
            return
        desk = Desk(self.w, s, f)
        if self.health.on:
            try:
                self.llm.investigate(tr("det.system"), self._brief(s, f, desk), TOOLS, desk.use, lambda: desk.verdict is not None, TURNS, tr("det.last"))
                self.health.ok()
            except LLMError as e:
                print(f"[detective] LLM 오류 → 규칙으로 대체: {e}", flush=True)
                self.health.lost(e)
        if desk.verdict is None:
            desk = Desk(self.w, s, f)
            self._by_rule(s, f, desk)
        v, said = desk.verdict, s.flags.get("said", [])
        belief = max(0, min(100, f["belief"] + v["delta"]))
        self.w.store.put_casefile(s.sid, f | {
            "seen": said[-1]["n"], "runs": f["runs"] + 1, "chapter": s.flags["chapter"], "belief": belief, "delta": belief - f["belief"], "note": v["note"], "steps": desk.steps,
            "ask": v["ask"], "asked": f["asked"] + ([v["ask"]["key"]] if v["ask"] and v["ask"]["key"] else []), "lang": now.get()})

    def _brief(self, s: GameState, f: dict, desk: Desk) -> str:
        new = [x for x in desk.said.values() if x["n"] > f["seen"] and x["to"] == "det"]
        return tr("det.brief", n=s.flags["chapter"], belief=f["belief"], note=f["note"] or tr("det.nothing"),
                  evidence=", ".join(self.w.clues[c]["name"] for c in desk.evidence()) or tr("det.nothing"),
                  new="\n".join(desk._list(new)) or tr("det.nothing"),
                  people=", ".join(f"{p} ({self.w.cast[p]['name']}, {self.w.cast[p]['role']})" for p in PEOPLE if p in self.w.present_here(s)))

    def _by_rule(self, s: GameState, f: dict, desk: Desk) -> None:
        """AI 없이: 같은 도구를 정해진 차례로 쓴다"""
        c = self.w.case
        found = next(iter(self._claims(s, f)), None)
        new = [x for x in desk.said.values() if x["n"] > f["seen"]]
        topic = found[0]["about"] if found else desk.words(next((x for x in reversed(new) if x["to"] == "det"), new[-1]))
        desk.search_statements(topic)
        desk.check_evidence(topic)
        desk.ask_person("sunja", topic)
        if found:
            rule, x = found
            desk.seen.add(x["n"])
            desk.decide([x["n"]], rule["change"], rule["note"], "confront", rule["ask"], rule["id"])
            return
        for t in c["untold"]:                         # 할머니에게는 하고 형사에게는 안 한 말
            if t["id"] in f["asked"]:
                continue
            other = next((x for x in desk.said.values() if x["n"] in desk.seen and x["to"] == "sunja" and self._match(x, t)), None)
            if other and not any(x["to"] == "det" and self._match(x, t) for x in desk.said.values()):
                desk.decide([other["n"]], t["change"], t["note"], "confront", t["ask"].format(quote=other["text"][:40]), t["id"])
                return
        open_ = [x for x in new if x["to"] == "det"]
        gain = min(10, 6 * sum("clue" in x for x in open_) + 3 * sum("text" in x for x in open_))
        desk.decide([], gain, c["note_open"] if gain else c["note_quiet"], "wait", "")

    # ------------------------------------------------------------------ 따져 물은 뒤
    def settle(self, s: GameState, how: str) -> list[dict]:
        """stand 그대로다 · fix 고쳐 말한다 · silent 입을 다문다 · told 직접 말하거나 증거를 보여 줬다"""
        f = self.file(s.sid)
        if not f["ask"]:
            return []
        belief = max(0, min(100, f["belief"] + {"stand": -4, "fix": 6, "silent": -6, "told": 3}[how]))
        self.w.store.put_casefile(s.sid, f | {"ask": None, "belief": belief, "delta": belief - f["belief"]})
        return [{"face": 1 if how in ("stand", "silent") else 0, "text": self.w.case["reply"][how]}]

    def mind(self, s: GameState, text: str) -> list[str]:
        """형사와 직접 얘기할 때 AI 에게 더 알려 주는 것: 지금 판단, 방금 따져 물은 것, 이 말과 관련된 예전 말"""
        f, desk = self.file(s.sid), Desk(self.w, s, {})
        out = [tr("det.mind", stance=self.w.case["stance"][stance(f["belief"])], note=f["note"] or tr("det.nothing"))]
        if f["ask"]:
            out.append(tr("det.asked", text=f["ask"]["text"]))
        rows = desk._near(text, [x for x in desk.said.values() if x["to"] == "det"], desk.words, 3)
        return out + ([tr("det.before", list="\n".join(desk._list(rows)))] if rows else [])
