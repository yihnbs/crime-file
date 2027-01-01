"""형사 민상혁이 혼자 하는 수사. 내가 기억을 찾는 동안 형사는 나를 수사한다.

말을 걸어야 대답하는 다른 인물과 달리, 형사는 새로 들은 말이 쌓이면 스스로 움직인다 (화면이 뒤에서 /api/w/detective 를 부른다).

1. 무엇을 확인할지 정하고 도구를 쓴다 (Desk): 내가 한 말 찾기 · 증거와 맞춰 보기 · 옆 침대 할머니 같은 사람에게 묻기
2. 결과를 보고 더 찾을지 정한다. 다 봤으면 decide: 얼마나 믿는지, 찾아가서 따질지 그냥 둘지
3. 판단은 사건철(casefile)에 남는다. 말투, 찾아와서 하는 질문, 마지막 진술과 결말의 말이 거기서 달라진다

직접 말을 걸거나 증거를 내밀면 그 자리에서 답한다 (Talk): 필요한 것만 세 번까지 확인하고 대답한다.
이때 가설 점수(거짓말한다 / 정말 기억이 없다 / 다른 사람이 있었다)와 남은 질문이 판(s.flags 의 theory, left, asks, pointed)에 남아 다음 턴으로 이어진다.
뒤에서 하는 수사는 판을 저장하지 않으므로 이것들을 읽기만 한다.

AI 가 켜져 있으면 Claude 가 정하고, 꺼졌거나 끊기면 같은 도구를 규칙(content/witness/detective.json)대로 쓴다.
코드가 지키는 것: 형사는 내가 이미 아는 증거만 안다 (답을 흘릴 수 없다) · 실제로 한 말을 찾았을 때만 따진다 · 용의자 이름을 먼저 꺼내지 않는다 ·
한 번에 믿음은 STEP, 가설 점수는 MOVE 만큼만 바뀐다 · '다른 사람이 있었다'는 내가 말했거나 보여 준 근거가 있어야 오른다 · 한 판에 RUNS 번, 한 번에 TURNS 번만 AI 를 부른다. 범인과 결말의 조건은 여기서 못 바꾼다.
"""
import re
import time
from difflib import SequenceMatcher

from . import rules
from .lang import every, now, packed, tr
from .llm import LLMError, NpcReply, TurnSpec
from .memory import cosine
from .npc_agent import Player, contains_secret, plain, said_before
from .psych import limit_sentences
from .state import GameState

RUNS, TURNS = 6, 4                 # 한 판에 수사 몇 번, 수사 한 번에 AI 를 몇 번까지
STEP = 15                          # 한 번에 바뀌는 믿음의 한도
KEEP = 80                          # 적어 두는 내 말
PEOPLE = ("sunja", "doyun", "sera", "mansu")
LOOKS, TRIES, SLOW = 3, 5, 15      # 대답하기 전에 조사 몇 번, AI 를 몇 번까지, 몇 초가 지나면 그만 찾나
MOVE = 20                          # 한 턴에 바뀌는 가설 점수의 한도
ASKS = 2                           # 같은 질문은 몇 번까지
THEORY = {"lie": 50, "blank": 50, "other": 10, "why": None, "seen": 0, "used": [], "lang": "ko"}    # 옛 저장에는 없다. 그때는 여기서 시작한다
# 장마다 누가 누구와 한 방에 있나. game/frontend/js/witness/places.js 의 SEATS 와 같아야 한다 (tests/test_detective.py 가 견준다)
ROOMS = {1: (("det", "sunja"),), 2: (("sera", "mansu", "sunja"), ("det", "doyun")), 3: (("sera", "mansu", "sunja"), ("det", "doyun")), 4: (("det", "mansu", "sunja"), ("sera", "doyun"))}
ASKER = Player("witness_det")      # 할머니에게 묻는 사람은 한여름이 아니라 형사다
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
_int, _ints, _texts = {"type": "integer"}, {"type": "array", "items": {"type": "integer"}}, {"type": "array", "items": _text}
_reply = {"action": {"type": "string", "enum": ["answer", "deflect", "silent"]}, "line": _text, "emotion": {"type": "string", "enum": ["normal", "nervous", "sad", "angry"]},
          "trust_delta": _int, "suspicion_delta": _int, "reveals": _texts, "clash_words": _ints, "clash_with": _texts,
          "lie_change": _int, "blank_change": _int, "other_change": _int, "other_from": _ints, "why": _text,
          "question": _text, "question_again": {"type": "boolean"}, "left_answered": {"type": "boolean"}}
TALK_TOOLS = TOOLS[:2] + [
    {"name": "ask_witness", "strict": True,
     "description": "Ask one person who is in this room right now, in front of Yeoreum. They answer you directly, only with what they are free to say or have already told. Once per turn.",
     "input_schema": {"type": "object", "properties": {"npc": {"type": "string", "enum": list(PEOPLE)}, "question": _text}, "required": ["npc", "question"], "additionalProperties": False}},
    {"name": "reply", "strict": True,
     "description": "Answer Yeoreum and finish this turn. line is exactly what you say to her.",
     "input_schema": {"type": "object", "properties": _reply, "required": list(_reply), "additionalProperties": False}},
]


def note(s: GameState, npc: str, text: str | None = None, clue: str | None = None) -> dict:
    """말 한마디나 보여 준 것 한 줄. 번호는 이어진다"""
    said = s.flags.get("said")
    return {"n": said[-1]["n"] + 1 if said else 1, "to": npc, "ch": s.flags["chapter"], **({"clue": clue} if clue else {}), **({"text": text} if text or not clue else {})}


def hear(s: GameState, npc: str, text: str | None = None, clue: str | None = None) -> None:
    """내가 누구에게 한 말, 보여 준 것을 적어 둔다"""
    said = s.flags.setdefault("said", [])
    said.append(note(s, npc, text, clue))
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
        return " ".join([*([tr("w.showed", name=self.w.content.clues[x["clue"]]["name"])] if "clue" in x else []), *([x["text"]] if x.get("text") else [])])

    def _near(self, query: str, rows: list, text, k: int) -> list:
        return self.w.memory.near(query, rows, text, k)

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

    def told(self, who: str) -> list[str]:
        """그 사람이 나에게 이미 한 말 (화제마다). 들통난 거짓말은 바뀐 말로"""
        heard = self.s.flags["heard"].get(who, [])
        return [" ".join(t for _, t in (x["then"]["lines"] if x.get("then") and self.w._past(self.s, x["then"]["after"]) else x["lines"])) for x in self.w.cast[who]["topics"] if x["id"] in heard]

    def ask_person(self, who: str, question: str) -> str:
        """그 사람이 나에게 이미 한 말까지만 형사에게도 한다. 거짓말도 그대로 한다"""
        if who not in PEOPLE or who not in self.w.present_here(self.s):
            return tr("det.not_here")
        ch = self.w.cast[who]
        told = self._near(question, self.told(who), str, 2)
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
        return bool(contains_secret(line, hidden + [n for n in self.names() if not contains_secret(mine, [n])]))

    def names(self) -> list[dict]:
        return [{"id": who, **h} for who, h in self.w.case["hush"].items()]

    def use(self, name: str, args: dict) -> tuple[str, bool]:
        """AI 가 부른 도구 하나. (결과, 잘못 불렀나)"""
        if name == "decide":
            why = self.decide(**args)
            return why or "ok", bool(why)
        if name not in ("search_statements", "check_evidence", "ask_person"):
            return "unknown tool", True
        return getattr(self, name)(**args), False


class Talk(Desk):
    """직접 말을 걸었을 때의 책상. 확인할 것만 확인하고 reply 로 답한다. 판에는 답이 정해진 뒤에 keep 이 적는다"""

    def __init__(self, w, s: GameState, text: str | None, clue: str | None, asked: bool):
        super().__init__(w, s, {})
        self.cur = note(s, "det", text, clue)
        self.said[self.cur["n"]] = self.cur
        self.theory = THEORY | s.flags.get("theory", {})
        self.asks = [q for q in s.flags.get("asks", []) if q["lang"] == now.get()]
        left = s.flags.get("left")
        self.left = left if left and left["lang"] == now.get() and not asked else None       # 방금 따져 물은 게 있으면 그게 먼저다
        self.looks, self.heard, self.picky, self.refused = 0, [], True, False
        self.start = time.monotonic()
        self.out: NpcReply | None = None
        self.odd: set[str] = set()                           # 내가 더 묻고 있는 이상한 말 (witness.py _answer)
        self.mark: dict = {}

    # ---------------- 프롬프트에 더할 것
    def brief(self) -> list[str]:
        s, t = self.s, self.theory
        fresh = [x for x in self.said.values() if x["to"] == "det" and t["seen"] < x["n"] < self.cur["n"]][-6:]
        self.seen.add(self.cur["n"])
        here = self.here()
        out = [tr("det.theory", lie=t["lie"], blank=t["blank"], other=t["other"], why=(t["lang"] == now.get() and t["why"]) or tr("det.nothing")),
               tr("det.here", people=", ".join(f"{p} ({self.w.cast[p]['name']}, {self.w.cast[p]['role']})" for p in here) or tr("det.nothing"))]
        if fresh:
            out.append(tr("det.fresh", list="\n".join(self._list(fresh))))
        if old := sum(x["to"] == "det" and x["n"] <= t["seen"] for x in self.said.values()):
            out.append(tr("det.older", n=old))
        if self.left:
            out.append(tr("det.left", q=self.left["q"]))
        if done := [q["q"] for q in self.asks if q["n"] >= ASKS]:
            out.append(tr("det.twice", list="\n".join(f"- {q}" for q in done)))
        return out + [tr("det.this", n=self.cur["n"])]

    def here(self) -> list[str]:
        """형사와 같은 방에 있는 사람"""
        room = next(r for r in ROOMS[self.s.flags["chapter"]] if "det" in r)
        return [p for p in room if p != "det" and p in self.w.present_here(self.s)]

    # ---------------- AI 가 답을 정한다 (NpcAgent 가 spec 을 만들어 부른다)
    def __call__(self, spec: TurnSpec) -> NpcReply:
        system = [{"type": "text", "text": spec.system + tr("det.talk"), "cache_control": {"type": "ephemeral"}}]
        try:
            self.w.det.llm.investigate(system, spec.prompt, TALK_TOOLS, self.use, lambda: self.out is not None, TRIES, tr("det.enough"), tr("det.enough"))
        except LLMError as e:
            if not (self.refused and str(e) == "no decision"):
                raise
            self.mark = {}                               # 끝내 지킬 것을 못 지켰다. 대본의 말로 넘기고 점수는 그대로 둔다
            return NpcReply(action="deflect", line=spec.scripted["deflect"], emotion="normal", trust_delta=0, suspicion_delta=0, reveals=[], thought="")
        return self.out

    def use(self, name: str, args: dict) -> tuple[str, bool]:
        if name == "reply":
            why = self.reply(**args)
            self.refused = bool(why)
            return why or "ok", bool(why)
        if name not in ("search_statements", "check_evidence", "ask_witness"):
            return "unknown tool", True
        if self.looks >= LOOKS or time.monotonic() - self.start > SLOW:
            return tr("det.enough"), True
        self.looks += 1
        text, wrong = self.ask_witness(**args) if name == "ask_witness" else (getattr(self, name)(**args), False)
        return text + "\n" + (tr("det.looks_left", n=LOOKS - self.looks) if self.looks < LOOKS else tr("det.enough")), wrong

    def search_statements(self, query: str) -> str:
        cur = self.said.pop(self.cur["n"])               # 방금 한 말은 찾을 것이 아니다
        try:
            return super().search_statements(query)
        finally:
            self.said[cur["n"]] = cur

    def ask_witness(self, npc: str, question: str) -> tuple[str, bool]:
        """같은 방에 있는 사람에게 그 자리에서 묻는다. 늘 말해도 되는 사실과 이미 나온 증언만 쓴다. (답, 못 물었나)"""
        if npc not in self.here():
            return tr("det.not_here"), True
        if self.heard:
            return tr("det.once"), True
        if self.bares(question):
            return tr("det.fix_leak"), True
        ch, ns, told = self.w.cast[npc], self.s.npc[npc], self.told(npc)
        free = [f for f in rules.allowed_facts(self.w.content, self.s, npc) if f["reveal"].get("always") or f["id"] in ns.revealed]
        said = [t.text for t in self.s.testimonies if t.npc == npc]
        spare = " ".join(self._near(question, told, str, 1)) or ch["scripted"]["deflect"]
        line = spare                                     # 거짓말을 품은 사람은 이미 한 말만 그대로 한다. 새로 말하게 하면 샐 수 있다
        if not ch["lies"]:
            facts = [*(f["text"] for f in free), *told, *said]
            try:
                line = self.w.agent.vouch(npc, question, facts, ASKER)
            except LLMError as e:
                print(f"[detective] {npc} 의 대답을 못 받음 → 이미 한 말로 대체: {e}", flush=True)
            hidden = [f for n in self.w.cast for f in rules.hidden_facts(self.w.content, self.s, n)]
            known = " ".join([question, *facts])
            if not line or contains_secret(line, hidden + [n for n in self.names() if not contains_secret(known, [n])]):
                line = spare
        self.heard = [line]
        self._log("ask_witness", question, [line], npc)
        return tr("det.witness_says", name=ch["name"], text=line), False

    # ---------------- 대답 검사
    def mine(self) -> str:
        """내가 형사에게 한 말 전부"""
        return " ".join(x["text"] for x in self.said.values() if x["to"] == "det" and x.get("text"))

    def proof(self) -> str:
        return " ".join(f"{self.w.clues[c]['name']} {self.w.clues[c]['text']}" for c in self.evidence())

    def bares(self, line: str) -> bool:
        """흘리는 말인가: 내가 모르는 비밀, 아직 안 나온 사람 이름, 누가 했다는 말. 내가 먼저 한 말과 형사가 가진 증거에 있는 말은 옮겨도 된다"""
        c, known = self.w.content, f"{self.mine()} {self.proof()}"
        def mine(k):                                     # 내가 '밟은' 이라고 했으면 '밟았' 도 내가 꺼낸 말이다
            return contains_secret(known, [{"id": k, "keywords": [k]}]) or (k[-1] in "았었" and re.search(re.escape(k[:-1]) + "[았었은는을고힌혔아어]", self.mine()))
        hidden = [f if n == "det" else f | {"keywords": [k for k in f.get("keywords", []) if not mine(k)]}
                  for n in self.w.cast for f in rules.hidden_facts(c, self.s, n)]
        out = " ".join([known, *self.heard, *(h["text"] for h in self.s.npc["det"].history)])
        return bool(contains_secret(line, hidden + [n for n in self.names() if not contains_secret(out, [n])])
                    or (contains_secret(line, self.names()) and re.search(self.w.case["blame"]["say"], line, re.I)))

    def misquotes(self, line: str) -> bool:
        """따옴표 안의 말이 내 말이나 증거에 그대로 없나"""
        marks = r"「([^」]+)」|『([^』]+)』|“([^”]+)”|\"([^\"]+)\"|‘([^’]+)’" + (r"|'([^']+)'" if packed() else "")
        real = plain(" ".join([self.mine(), self.proof(), *self.heard]))
        return any(len(q) >= 4 and q not in real for m in re.findall(marks, line) for q in [plain("".join(m))])

    def blank(self, x: dict) -> bool:
        """기억이 안 난다는 말뿐인가"""
        say, t = self.w.case["blank"]["say"], x.get("text") or ""
        return "clue" not in x and bool(re.search(say, t, re.I)) and not [p for p in re.split(r"[.!?…,\n]+", t) if len(plain(p)) >= 5 and not re.search(say, p, re.I)]

    def clashes(self, line: str, words: list[int], against: list[str]) -> bool:
        """정말 어긋났나: 찾아본 내 말이 다른 말이나 증거와 부딪히고, 그 말을 원문대로 옮겼다. 이번 말(내민 증거)은 번호를 안 적었어도 한쪽으로 친다"""
        rows = [self.said[n] for n in dict.fromkeys([*words, self.cur["n"]]) if n in self.seen and self.said[n]["to"] == "det" and not self.blank(self.said[n])]
        sure = [a for a in set(against) if a in self.evidence() or a == "scene" or (a == "witness" and self.heard)]
        new, short = plain(line), 5 if packed() else 10
        quoted = any(SequenceMatcher(None, new, old, autojunk=False).find_longest_match().size >= min(short, len(old)) for x in rows if x.get("text") for old in [plain(x["text"])])
        return quoted and len(rows) + len(sure) >= 2

    def grounds(self, numbers: list[int]) -> list[int]:
        """'다른 사람이 있었다'의 근거가 되는 내 말과 보여 준 증거. 한 번 쓴 근거로는 또 못 올린다"""
        o = self.w.case["other"]
        return [n for n in dict.fromkeys(numbers) if n in self.seen and n not in self.theory["used"] for x in [self.said[n]] if x["to"] == "det" and
                (x.get("clue") in o["clues"] or (x.get("text") and re.search(o["say"], x["text"], re.I) and not re.search(o["not"], x["text"], re.I)))]

    def _same(self, a: str, b: str) -> bool:
        return said_before(a, [b]) or cosine(*self.w.memory.embedder.embed([a, b])) >= 0.85

    def reply(self, line: str, clash_words: list[int], clash_with: list[str], lie_change: int, blank_change: int, other_change: int, other_from: list[int], why: str,
              question: str, question_again: bool, left_answered: bool, **say) -> str | None:
        """대답을 받아들인다. 받아들일 수 없으면 까닭을 돌려준다"""
        line, why, question = limit_sentences(line), why.strip()[:160], question.strip()
        if not line or self.bares(line):
            return tr("det.fix_leak")
        if re.search(self.w.case["inner"]["say"], line, re.I):
            return tr("det.fix_inner")
        if self.misquotes(line):
            return tr("det.fix_quote")
        clash = self.clashes(line, clash_words, clash_with)
        if (clash_words or clash_with) and not clash and self.picky:
            self.picky = False                           # 한 번만 고쳐 보게 한다. 그래도 안 맞으면 어긋난 말로 치지 않는다
            return tr("det.fix_clash")
        if any(q["n"] >= ASKS and self._same(x, q["q"]) for q in self.asks for x in re.findall(r"[^.!?…]+\?", line)):
            return tr("det.fix_again")
        again = self.left["q"] if self.left else ""
        if self.picky and said_before(line.replace(again, ""), [h["text"].replace(again, "") for h in self.s.npc["det"].history if h["who"] not in every("player.witness.me")]):
            self.picky = False                           # 남은 질문을 이어서 묻는 것은 되풀이가 아니다
            return tr("det.fix_repeat")
        for k in sorted((k for n in self.names() for k in n["keywords"]), key=len, reverse=True):       # 근거에 사람 이름은 안 남긴다
            why = re.sub(re.escape(k), tr("det.someone"), why, flags=re.I)
        if self.bares(why):                              # 근거 없이는 안 움직인다
            why = ""
        ground = self.grounds(other_from)
        move = {"lie": lie_change if clash or lie_change < 0 else 0, "blank": blank_change, "other": other_change if ground or other_change < 0 else 0}
        move = {k: max(-MOVE, min(MOVE, v)) if why else 0 for k, v in move.items()}
        ok = {f["id"] for f in rules.allowed_facts(self.w.content, self.s, "det")} | set(self.w.unsaid(self.s, "det")) | self.odd
        self.out = NpcReply(**say | {"reveals": [i for i in say["reveals"] if i in ok]}, line=line, thought=why)
        self.mark = {"line": line, "move": move, "why": why if any(move.values()) else None, "used": ground if move["other"] > 0 else [], "clash": [n for n in clash_words if n in self.seen] if clash else [],
                     "question": question if len(plain(question)) >= 4 and plain(question) in plain(line) else "", "again": question_again, "answered": left_answered}
        return None

    def keep(self, line: str) -> None:
        """실제로 나간 대답이 이것이면 점수, 짚은 말, 남은 질문을 판에 적는다"""
        m, t, f, lang = self.mark, self.theory, self.s.flags, now.get()
        if not m or m["line"] != line:                   # 대본의 말로 바뀌었다
            return
        f["theory"] = {**t, **{k: max(0, min(100, t[k] + v)) for k, v in m["move"].items()}, "seen": self.cur["n"], "used": (t["used"] + m["used"])[-KEEP:],
                       **({"why": m["why"], "lang": lang} if m["why"] else {})}
        f["pointed"] = [*f.get("pointed", []), *m["clash"]][-KEEP:]
        if m["answered"] and self.left:
            f["left"] = None
        if q := m["question"]:
            asks = f.setdefault("asks", [])
            old = next((a for a in asks if a["lang"] == lang and (self._same(q, a["q"]) or (m["again"] and self.left and a["q"] == self.left["q"]))), None)
            if old:
                old["n"] += 1
            else:
                asks.append(old := {"q": q[:160], "n": 1, "lang": lang})
                asks[:] = asks[-12:]
            f["left"] = {"q": old["q"], "lang": lang} if old["n"] < ASKS else None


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
        said = [x for x in s.flags.get("said", []) if x["to"] == "det" and x["n"] not in s.flags.get("pointed", [])]      # 그 자리에서 이미 짚은 말은 또 안 따진다
        return [(c, x) for c in self.w.case["claims"] if c["id"] not in f["asked"] and all(self.w.has(s, k) for k in c["needs"])
                for x in [next((x for x in reversed(said) if self._match(x, c)), None)] if x]

    def due(self, s: GameState, f: dict) -> bool:
        """움직일 때인가: 새로 들은 말이 두 마디 넘게 쌓였거나, 앞뒤가 안 맞는 말을 들었거나, 상황이 바뀌었다"""
        if s.flags["chapter"] < 2 or s.flags.get("ending") or f["ask"] or f["runs"] + f.get("gone", 0) >= RUNS:      # gone: 생명칸이 0 이 되어 없던 일이 된 수사. AI 를 부른 것은 부른 것이다
            return False
        new = [x for x in s.flags.get("said", []) if x["n"] > f["seen"]]
        return bool(new) and (len(new) >= 2 or s.flags["chapter"] != f["chapter"] or any(x["n"] > f["seen"] for _, x in self._claims(s, f)))

    def public(self, s: GameState) -> dict:
        f = self.file(s.sid)
        mine = f["lang"] == now.get()               # 다른 언어로 적은 것은 보여 주지 않는다. 규칙대로 한 질문은 지금 언어로 다시 쓴다
        ask = f["ask"] and (f["ask"]["text"] if mine else self._again(s, f["ask"]))
        return {"due": self.due(s, f), "ask": ask, "belief": f["belief"], "delta": f["delta"], "stance": stance(f["belief"]), "runs": f["runs"], "theory": self.theory(s),
                "note": f["note"] if mine else None, "steps": f["steps"] if mine else []}

    @staticmethod
    def theory(s: GameState) -> dict:
        t = THEORY | s.flags.get("theory", {})
        return {k: t[k] for k in ("lie", "blank", "other")} | {"why": t["why"] if t["lang"] == now.get() else None}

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
        t = self.theory(s)
        return tr("det.brief", n=s.flags["chapter"], belief=f["belief"], note=f["note"] or tr("det.nothing"),
                  theory=tr("det.theory", **t | {"why": t["why"] or tr("det.nothing")}), pointed=", ".join(f"#{n}" for n in s.flags.get("pointed", [])) or tr("det.nothing"),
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
        gain = min(10, 3 * sum("text" in x for x in open_))      # 내민 것의 무게는 그 자리에서 쟀다 (weigh)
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

    def weigh(self, s: GameState, clue: str) -> None:
        """내가 내민 것이 나에게 불리하면 의심이 깊어지고, 내 말을 받쳐 주면 믿는다 (detective.json 의 weigh). 같은 것은 한 번만. 막히는 것은 없고 형사의 태도만 바뀐다"""
        had = s.flags.setdefault("weighed", [])
        if clue in had or not (d := self.w.case["weigh"].get(clue)):
            return
        had.append(clue)
        f = self.file(s.sid)
        belief = max(0, min(100, f["belief"] + d))
        self.w.store.put_casefile(s.sid, f | {"belief": belief, "delta": belief - f["belief"]})

    def mind(self, s: GameState) -> list[str]:
        """형사와 직접 얘기할 때 AI 에게 더 알려 주는 것: 지금 판단, 방금 따져 물은 것"""
        f = self.file(s.sid)
        out = [tr("det.mind", stance=self.w.case["stance"][stance(f["belief"])], note=f["note"] or tr("det.nothing"))]
        return out + ([tr("det.asked", text=f["ask"]["text"])] if f["ask"] else [])

    def talk(self, s: GameState, text: str | None, clue: str | None) -> Talk:
        return Talk(self.w, s, text, clue, bool(self.file(s.sid)["ask"]))
