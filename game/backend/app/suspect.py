"""「상장 전야」의 용의자(백수아·강태오·오순자)가 AI 로 답하는 한 턴.

형사의 말을 받으면 AI 가 스스로 도구를 골라 쓰고, 결과를 보고 더 찾을지 답할지 정한다 (ClaudeLLM.investigate 의 되풀이).

도구              읽기/쓰기  하는 일
search_memory     읽기       내 기억(VectorDB) · 말해도 되는 사실 · 준비한 거짓말. 공개 기준과 오염도 규칙은 rules.py, psych.py 그대로다
look_evidence     읽기       형사가 나에게 내밀거나 보여 준 증거. 안 보여 준 것은 안 나온다
check_statements  읽기       내가 이 형사에게 전에 한 말과 증언
reply             쓰기       대답하고 끝낸다. 검사를 지나야 받아들여지고, 신뢰도 · 증언 · 기억은 그 뒤에 코드(NpcAgent.commit)가 적는다

한도: 한 답에 조사 LOOKS 번, AI TRIES 번, DEADLINE 초. 한 판에 GAME_CALLS 번 (npc_agent.py).
하면 안 되는 말은 글(server.json 의 npc.agent)로도 알려 주고 check() 로도 막는다. 걸리면 까닭을 알려 주고 한 번 다시 시키고, 또 걸리면 정해 둔 대사로 잇는다.
거짓말과 환각: 거짓말은 사람이 미리 쓴 것(characters.json 의 lies)만, 그 id 를 대야 할 수 있다. 말에 든 구체적인 사실은 출처(sources)를 대야 하고, 못 대거나 자료에 없으면 지어낸 것으로 본다.
오염된 기억(psych.py)은 자료에 적힌 것이라 환각이 아니다. 기록(record)에는 의도한 거짓말, 근거 있는 말, 섞인 기억, 막힌 환각을 따로 남긴다.
사람마다 다른 목표 · 겁내는 것 · 태도 · 도구 버릇 · 안 하는 말은 characters.json 의 agent 에 있다. 버릇은 성향일 뿐이고 무엇을 쓸지는 AI 가 정한다.
"""
import re
import time
from collections import Counter
from difflib import SequenceMatcher

from . import slips
from .lang import HAN, LANGS, again, now, packed, tr
from .llm import KINDS, PRICES, LLMError, NpcReply, TurnSpec
from .memory import grams
from .npc_agent import BRIEF, REPEAT, Fixed, contains_secret, plain, refrain, said_before
from .psych import limit_sentences

BUZZ = 3                           # 다른 용의자에게 직접 물은 말이 이만큼이면 소문이 난다
YOURS = 8                          # 전에 형사가 직접 친 말을 몇 개까지 떠올리나
LOOKS, TRIES = 3, 5                # 한 답에 조사 몇 번, AI 몇 번까지
SLOW, DEADLINE = 12, 25            # 몇 초가 지나면 그만 찾나, 몇 초 안에 답이 나와야 하나
SOFT = {REPEAT, "long", "stage", "stowed", "shrug"}   # 두 번 걸리면 코드가 다듬어서 쓰는 것. 나머지는 정해 둔 대사로 바꾼다
STAGE = re.compile(r"\([^)]*\)|（[^）]*）|\*[^*]+\*|\[[^\]]*\]")

# 자료에 금지로 적힌 말끝 (characters.json 의 speech_style). 글로만 막으면 가끔 샌다. 따옴표 안의 남의 말은 안 건드린다
SLIPS = {"sunja": [(r"(이|잖)여", {"이여": "이야", "잖여": "잖아"}), (r"([했었았갔왔봤됐겠없있]어|그래|그랬어|몰라|알아|해|거든|네|지)요", None)]}
_END = r"(?=[\s.,!?…~]|$)"

_text, _int = {"type": "string"}, {"type": "integer"}


def _tool(name: str, about: str, props: dict) -> dict:
    return {"name": name, "strict": True, "description": about, "input_schema": {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}}


_look = {"query": _text, "why": {"type": "string", "description": "One short sentence: why you need this now."}}
TOOLS = [
    _tool("search_memory", "Search your own memory for a subject. Returns memories that come to mind, facts you may say (with ids), and any claim you have prepared. This is the only place these appear.", _look),
    _tool("look_evidence", "Look closely at what the detective has put in front of you or shown you, now or earlier. Returns the full text of each item.", _look),
    _tool("check_statements", "Check what you yourself have already told this detective about a subject, closest first.", _look),
    _tool("reply", "Say your line to the detective and finish this turn. Call it on its own, after you have read the results.",
          {"action": {"type": "string", "enum": ["answer", "deflect", "lie", "admit", "silent"]}, "line": _text, "emotion": _text, "trust_delta": _int, "suspicion_delta": _int,
           "reveals": {"type": "array", "items": _text}, "lie_id": {"type": "string", "description": "Id of the prepared lie you are telling, or an empty string."},
           "sources": {"type": "array", "items": {"type": "object", "properties": {"claim": _text, "from": _text}, "required": ["claim", "from"], "additionalProperties": False},
                       "description": "One entry for every concrete fact in line: the words, and the id it comes from. Empty if there is none."}, "put_away": {"type": "string", "description": "If you are asked to show or hand over a thing and you do not show it: the name of that thing in two or three words. Otherwise an empty string."},
           "slip": {"type": "string", "description": "Id of the slip if your words slipped out as described to you, otherwise an empty string."},
           "thought": _text, "goal_note": _text, "off_topic": {"type": "boolean"}}),
]

# ------------------------------------------------------------------ 말에서 시각, 숫자, 사람을 찾는다
_KO = {w: i for i, w in enumerate("한 두 세 네 다섯 여섯 일곱 여덟 아홉 열 열한 열두".split(), 1)}
_EN = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}
_HOUR = re.compile(r"(?<![\d가-힣])(\d{1,2}|" + "|".join(sorted(_KO, key=len, reverse=True)) + r") ?시(?=$|[\s.,?!…'\"」]|쯤|에|반|부터|까지|는|정도|넘|전|후|경)(?:\s*(?:(\d{1,2}) ?분|(반)))?")
_CLOCK = re.compile(r"\b(\d{1,2}):(\d\d)\b")
_OCLOCK = re.compile(r"\b(\d{1,2}|" + "|".join(_EN) + r")(?:[ -](thirty|fifteen))?(?: ?o['’]clock| ?[ap]\.?m\b|(?<=thirty)|(?<=fifteen))", re.I)
_HALF = re.compile(r"\bhalf past (\d{1,2}|" + "|".join(_EN) + r")\b", re.I)
_FAMILY = "김박최정강조윤장임오서권황안송홍문손배백허유남심노곽"
_TITLE = "씨|대리|과장|차장|부장|팀장|실장|이사|대표|사장|주임|기자|변호사"
_PERSON = re.compile(rf"(?<![가-힣])([{_FAMILY}]) ?(?:{_TITLE})(?!회)|(?<![가-힣])([{_FAMILY}이신전류한민][가-힣]{{2}}) ?씨(?![가-힣]{{2}})"
                     r"|\b((?:Mr|Mrs|Ms|Dr|Director|Manager|Attorney)\.? [A-Z][a-z]+)")       # '오늘도 이사님' 을 사람 이름으로 읽지 않게, 이름 석 자는 '씨' 앞에서만 본다


def _clocks(text: str) -> list[tuple[tuple[int, int | None], str]]:
    """글에 나온 시각 ((시, 분), 적힌 글). 분을 안 말했으면 None. 오전과 오후는 안 가린다"""
    n = lambda w: _KO.get(w) or _EN.get(w.lower()) or int(w)      # noqa: E731
    return [*(((n(m[1]) % 12, int(m[2]) if m[2] else 30 if m[3] else None), m[0]) for m in _HOUR.finditer(text)),
            *(((int(m[1]) % 12, int(m[2])), m[0]) for m in _CLOCK.finditer(text)),
            *(((n(m[1]) % 12, {"thirty": 30, "fifteen": 15}.get((m[2] or "").lower())), m[0]) for m in _OCLOCK.finditer(text)),
            *(((n(m[1]) % 12, 30), m[0]) for m in _HALF.finditer(text))]


def clocks(text: str) -> set[tuple[int, int | None]]:
    return {k for k, _ in _clocks(text)}


def made_up(line: str, known: str = "") -> list[str]:
    """known 어디에도 없는 시각, 두 자리가 넘는 숫자, 사람 이름, 장소. 모르겠다고 하는 문장은 안 본다.
    숫자도 이름도 장소도 없는 그럴듯한 말은 못 가려낸다. known 을 비우면 구체적인 것을 모두 돌려준다"""
    line = " ".join(s for s in _sentences(line) if not any(re.search(tr("guard.unsure", l), s, re.I) for l in LANGS))
    had = clocks(known)
    hours = {h for h, _ in had}
    out = [raw.strip() for (h, m), raw in _clocks(line) if h not in hours or (m and (h, m) not in had)]
    bare = lambda s: {x.replace(",", "") for x in re.findall(r"\d[\d,]*\d", s)}      # noqa: E731
    out += sorted(bare(_CLOCK.sub("", line)) - bare(known) - {"100", "112", "119", "911"})
    for a, b, c in _PERSON.findall(line):
        if not (re.search(rf"(?<![가-힣]){a}(?:[가-힣]{{2}}| ?(?:{_TITLE}))", known) if a else (b or c.split()[-1]) in known):
            out.append(a or b or c)
    return out + [m[0] for l in LANGS for m in re.finditer(tr("guard.place", l), line, re.I) if m[0].lower() not in known.lower()]


def _sentences(line: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?…。])\s+", line) if s]


def tidy(npc: str, line: str) -> str:
    """이 사람이 안 쓰는 말끝을 고친다"""
    if any(q in line for q in "'\"‘’“”"):
        return line
    for pattern, swap in SLIPS.get(npc, []):
        line = re.sub(rf"(?<=[가-힣 ]){pattern}{_END}" if swap else rf"{pattern}{_END}", lambda m: swap[m[0]] if swap else m[1], line)
    return line


def says(kind: str, line: str) -> bool:
    """server.json 의 guard.<kind> 에 걸리는 문장이 있나. 아니라고 하거나 되묻는 문장은 거기서 뺀다. 어느 언어로 새어도 본다"""
    return any(re.search(tr(f"guard.{kind}", l), s, re.I) for l in LANGS for s in _sentences(line))


class Suspect:
    """용의자 한 사람의 한 턴. NpcAgent 가 만들어 spec 을 주고 부른다"""
    tongue = True                      # 이 사람이 안 쓰는 말끝(SLIPS)을 고친다
    shown = "shown"                    # 보여 준 증거가 적힌 flags 의 칸

    def __init__(self, agent, t: dict):
        self.agent, self.t = agent, t
        self.s, self.npc = t["state"], t["npc"]
        self.ch, self.ns = t["content"].characters[self.npc], t["state"].npc[self.npc]
        self.calls: list[dict] = []        # 부른 도구 전부 (기록용)
        self.steps: list[dict] = []        # 화면에 보여 줘도 되는 것. 글은 코드가 정하므로 비밀이 섞이지 않는다
        self.remembered: set[str] = set()
        self.ids: dict[str, str] = {"me": "근거", "given": "근거", "asked": "근거"} | dict.fromkeys(t.get("also") or [], "근거")      # 댈 수 있는 출처 → 갈래. 도구로 찾을 때마다 는다
        for x in (t.get("must_claim"), t.get("must_admit")):
            if x:
                self.ids[x["id"]] = "거짓말" if x is t.get("must_claim") else "근거"
        self.heads: dict[str, str] = {}    # 자료 묶음의 이름으로 출처를 댔을 때. 정말 받은 묶음만
        self.kept = ""                     # 보여 달라는데 치워 버린 물건
        self.slip = slips.due(self.npc, self.s) if t.get("player_text") and not t.get("topic") and not t.get("present") and not agent.player.small else None      # 지금 샐 수 있는 말
        self.slipped = None                # 이번에 새어 나온 말
        self.lie, self.sources = None, []                                                # 이번에 한 거짓말의 id, 받아들인 출처
        self.known, self.asked = "", set()
        self.tags: dict[str, str] = {}
        self.saw_lies = self.mixed = self.refused = self.off = False
        self.caught: list[dict] = []
        self.out: NpcReply | None = None
        self.broke: str | None = None
        self.note, self.used, self.model, self.count = "", dict.fromkeys(KINDS, 0), None, 0
        self.start = time.monotonic()

    # ---------------- 글
    def rules(self) -> str:
        me, me_ga = self.agent.player.me, self.agent.player.me_ga
        if self.agent.player.small:
            return tr("npc.village.agent", me=me, me_ga=me_ga, looks=LOOKS, here=self.agent.player.here, odd=self.agent.player.odd)
        a = self.ch["agent"]
        return tr("npc.agent", me=me, me_ga=me_ga, looks=LOOKS, goal=a["goal"], fear=a["fear"], toward=a["toward"], habit=a["habit"], never="\n".join(f"- {x}" for x in a["never"])) + ("\n\n" + tr("npc.ways", list="\n".join(f"- {x}" for x in a["ways"])) if a.get("ways") else "") + ("\n\n" + tr(f"npc.tone.{self.npc}") if slips.of(self.npc, self.s) else "")

    def hints(self) -> list[str]:
        """이번 메시지에 덧붙일 것: 전에 나에게 직접 한 말, 말이 샐 수 있는 자리"""
        me_ga, out = self.agent.player.me_ga, []
        near = {h["text"] for h in self.ns.history[-BRIEF:]}
        typed = [x["asked"] for x in self.s.log if x["npc"] == self.npc and x.get("asked") and x["asked"] not in near]
        if typed := list(dict.fromkeys(typed))[-YOURS:]:
            out.append(tr("npc.your_words", me_ga=me_ga, list="\n".join(f"- {self._tag('y', x)}" for x in typed)))
        if not self.agent.player.small and self.tongue:      # 같은 회사 사람들이다. 누가 오래 불려 있었는지는 서로 안다
            long = Counter(x["npc"] for x in self.s.log if x.get("asked") and x["npc"] != self.npc and x["npc"] in self.t["content"].characters).most_common(1)
            if long and long[0][1] >= BUZZ:
                out.append(tr("npc.buzz", me_ga=me_ga, name=self.t["content"].characters[long[0][0]]["name"]))
        if note := next((x.get("note") for x in reversed(self.s.log) if x["npc"] == self.npc), None):      # 지난 대답이 목표에 도움이 됐는지 스스로 적어 둔 것
            out.append(tr("npc.last_note", note=note))
        mine = self.said()
        if tired := refrain(mine):
            out.append(tr("npc.refrain", list=" / ".join(tired[:4])))
        if fact := self.owed(mine):
            out.append(tr("npc.owed", me_ga=me_ga, text=fact["text"]))
        x = slips.of(self.npc, self.s)
        if self.slip:
            out.append(tr("npc.slip", me_ga=me_ga, id=self.slip["id"], cue=self.slip["cue"], hold=self.slip["hold"], line=self.slip["line"]))
        elif x and slips.got(x["id"], self.s):
            out.append(tr("npc.slipped", me_ga=me_ga, line=x["line"], cover=x["cover"]))
        return out

    def unheard(self, line: str) -> set:
        """"아까 11시 40분이라길래" 처럼 내가 말했다고 하는 시각 가운데, 정말로는 말한 적 없는 것"""
        me = self.agent.player.names()
        typed = [self.t.get("player_text") or "", *(x.get("asked") or "" for x in self.s.log if x["npc"] == self.npc), *(h["text"] for h in self.ns.history if h["who"] in me)]
        quoted = " ".join(s for s in _sentences(line) if says("quotes", s))
        return clocks(quoted) - clocks(" ".join(typed))

    def owed(self, mine: list[str]) -> dict | None:
        """방금 피했으면 이번에는 내놓을 사실 하나. 말해도 되는데 아직 안 한 것 가운데 물음에 가장 가까운 것"""
        asked = self.t.get("player_text")
        if not asked or self.t.get("topic") or not mine or not says("shrug", mine[-1]):
            return None
        left = [f for f in self.t["allowed"] if f["text"] and f["id"] not in self.ns.revealed and not said_before(f["text"], mine)]
        want = grams(asked, now.get())
        near = lambda f: len(want & grams(f["text"], now.get()))      # noqa: E731
        best = max(left, key=near, default=None)
        return best if best and near(best) >= 2 else None            # 물음과 먼 사실을 내놓으면 딴소리로 들린다

    # ---------------- 되풀이
    def __call__(self, spec: TurnSpec) -> NpcReply:
        older = len(self.said()) - sum(h["who"] not in self.agent.player.names() for h in self.ns.history[-BRIEF:])
        brief = (tr("npc.older", n=older) + "\n\n" if older > 0 else "") + spec.prompt
        if away := self.s.flags.get("put_away", {}).get(self.npc):
            brief = tr("npc.put_away", list=", ".join(away)) + "\n\n" + brief
        self.known = "\n".join([spec.system, brief, *(h["text"] for h in self.ns.history), *(x.get("asked", "") for x in self.s.log), *(c["name"] for c in (self.t["content"].characters | (self.t["content"].extras or {})).values())])
        head = lambda text: re.search(r"^\[([^\]]+)\]", text, re.M)[1]      # noqa: E731
        self.heads = {head(spec.system): "me", head(tr("npc.now")): "given", self.agent.player.me: "asked"} | ({head(tr("npc.history")): "given"} if self.ns.history else {})
        if self.agent.spent(self.s):
            raise Fixed("game limit")
        system = [{"type": "text", "text": spec.system, "cache_control": {"type": "ephemeral"}}]
        try:
            self.agent.llm.investigate(system, brief, self.agent.tools or TOOLS, self.use, lambda: bool(self.out or self.broke), TRIES, tr("det.enough"), tr("det.enough"), until=self.start + DEADLINE, watch=self.watch)
        except LLMError as e:
            if str(e).startswith(("no decision", "refusal", "slow")) or time.monotonic() - self.start > DEADLINE - 2:
                raise Fixed(str(e)) from e
            self._count()                  # 못 받은 부름도 센다
            raise
        if self.broke:
            raise Fixed(self.broke)
        return self.out

    def _count(self) -> None:
        self.count += 1
        self.s.flags["ai_calls"] = self.s.flags.get("ai_calls", 0) + 1

    def watch(self, resp, sec: float) -> None:
        """AI 가 대답할 때마다: 횟수, 토큰. 조사와 reply 를 한꺼번에 불렀는지도 본다"""
        self._count()
        self.model = getattr(resp, "model", None)
        for k in KINDS:
            self.used[k] += getattr(getattr(resp, "usage", None), k, 0) or 0
        names = {b.name for b in resp.content if b.type == "tool_use"}
        self.mixed = "reply" in names and len(names) > 1 and self.count < TRIES

    def use(self, name: str, args: dict) -> tuple[str, bool]:
        """AI 가 부른 도구 하나. (결과, 잘못 불렀나)"""
        try:
            text, wrong = self._reply(**args) if name == "reply" else self._look(name, **args)
        except TypeError:                  # 모르는 칸이나 빠진 칸
            text, wrong = "bad input", True
        self.calls.append({"tool": name, "input": args, "result": text, "wrong": wrong, "at": round(time.monotonic() - self.start, 2)})
        return text, wrong

    def _look(self, name: str, query: str, why: str = "") -> tuple[str, bool]:
        if name not in ("search_memory", "look_evidence", "check_statements"):
            return "unknown tool", True
        looked = sum(c["tool"] != "reply" for c in self.calls)
        if looked >= LOOKS or time.monotonic() - self.start > SLOW:
            return tr("det.enough"), True
        if (name, plain(query)) in self.asked:                     # 맴돌고 있다
            return tr("npc.same_look"), True
        self.asked.add((name, plain(query)))
        text = getattr(self, name)(query)
        old = text in self.known
        self.known += "\n" + text
        if not any(s["tool"] == name for s in self.steps):
            self.steps.append({"tool": name, "text": tr(f"step.{name}")})
        left = LOOKS - looked - 1
        return "\n".join([text, *([tr("npc.no_more")] if old else []), tr("det.looks_left", n=left) if left else tr("det.enough")]), False

    # ---------------- 도구
    def search_memory(self, query: str) -> str:
        t, told = self.t, set(self.ns.revealed)
        facts = sorted((f for f in t["allowed"] if t.get("topic") and f.get("topic") == t["topic"]), key=lambda f: f["id"] in told)
        rest = [f for f in t["allowed"] if f not in facts]
        facts += self.agent.memory.near(query, rest, lambda f: f["text"], max(0, self.agent.fact_rows - len(facts)))
        mixes = "contamination" in self.ch.get("psych", {})
        hearsay = {m["text"] for m in self.ch["memories"] if mixes and m["belief_align"] > 0}      # 남의 말이 섞인 기억. 사람이 그렇게 써 둔 것이다
        mems = [self._tag("m", m["text"], "섞인 기억" if m["text"] in hearsay else "근거") for m in self.agent.remembered(t, query)]
        self.remembered |= set(mems)
        self.ids |= {f["id"]: "섞인 기억" if f.get("contaminated") else "근거" for f in facts} | {l["id"]: "거짓말" for l in t.get("optional_lies", [])}
        self.saw_lies = True
        return "\n\n".join([tr("npc.memories", list="\n".join(f"- {m}" for m in mems) or tr("det.nothing")),
                            self.agent.sayable(t, facts) if facts else tr("npc.allowed", list=tr("det.nothing")), *self.agent.lies(t)])

    def _tag(self, kind: str, text: str, sort: str = "근거") -> str:
        """출처로 댈 수 있게 번호를 붙인다. 같은 글은 늘 같은 번호다"""
        n = self.tags.setdefault(text, f"{kind}{len(self.tags) + 1}")
        self.ids[n] = sort
        return f"({n}) {text}"

    def reads(self, clue: dict) -> str:
        return clue["text"]

    def look_evidence(self, query: str) -> str:
        t, clues, me_ga = self.t, self.t["content"].clues, self.agent.player.me_ga
        now = (t.get("present") or t.get("share") or {}).get("clue")
        old = [c for c in self.s.flags.get(self.shown, {}).get(self.npc, []) if c != now and c in clues]
        old = self.agent.memory.near(query, old, lambda c: f"{clues[c]['name']} {clues[c]['text']}", 2)
        self.ids |= dict.fromkeys([*old, *([now] if now else [])], "근거")
        rows = [f"({now}) " + tr("npc.shown", me=self.agent.player.me, me_ga=me_ga, name=clues[now]["name"], text=self.reads(clues[now]))] if now else []
        if (t.get("present_result") or {}).get("contradiction") is False:
            rows.append(tr("npc.harmless"))
        rows += [f"({c}) " + tr("npc.shown_before", me=self.agent.player.me, name=clues[c]["name"], text=self.reads(clues[c])) for c in old]
        return "\n".join(rows) or tr("npc.not_shown", me_ga=me_ga)

    def said(self) -> list[str]:
        """내가 이 형사에게 한 말 전부: 증언, 이번 판의 대답, 최근 대화"""
        mine = [again(x.text) for x in self.s.testimonies if x.npc == self.npc] + [x["line"] for x in self.s.log if x["npc"] == self.npc]
        return list(dict.fromkeys(mine + [h["text"] for h in self.ns.history if h["who"] not in self.agent.player.names()]))

    def check_statements(self, query: str) -> str:
        rows = self.agent.memory.near(query, self.said(), str, 5)
        lied = {again(x.text) for x in self.s.testimonies if x.npc == self.npc and x.lie_id} | {x["line"] for x in self.s.log if x["npc"] == self.npc and x.get("action") == "lie"}
        return tr("npc.my_words", list="\n".join(f"- {self._tag('s', r, '지난 거짓말' if r in lied else '근거')}" for r in rows)) if rows else tr("npc.no_words", me=self.agent.player.me)

    # ---------------- 대답
    def _from(self, raw: str) -> str:
        """출처로 적은 글의 맨 앞 번호. 'boss_ipo) I ring…' 처럼 뒤에 글을 붙여 적기도 한다"""
        names = "|".join(map(re.escape, self.heads))
        m = re.match(rf"[(\[\s]*({names + '|' if names else ''}\w+)\s*(?:[)\]:,.—-]|$)", raw)
        return self.heads.get(m[1], m[1]) if m else raw.strip()

    def _reply(self, action: str, line: str, off_topic: bool = False, goal_note: str = "", lie_id: str = "", sources: list[dict] = (), put_away: str = "", slip: str = "", **say) -> tuple[str, bool]:
        t, line, put_away = self.t, tidy(self.npc if self.tongue else "", line.strip()), put_away.strip(" \"'“”‘’「」.")      # 빈칸 대신 따옴표만 적어 보내기도 한다
        if self.slip and (self._from(slip) == self.slip["id"] or said_before(line, [self.slip["line"]])):      # 말이 샜다. 사람이 쓴 글 그대로 나간다
            self.slipped, self.note = self.slip, goal_note
            self.out = NpcReply(**say | {"reveals": []}, action="answer", line=self.slip["line"])
            return "ok", False
        if self.mixed:
            return tr("npc.look_first"), True
        if line.lower().strip(" .") == "placeholder":      # 빈칸을 채우는 말이 대사로 나온 적이 있다 (evals/three_ways)
            return "line is empty", True
        forced = t.get("must_claim") or t.get("must_admit")
        if off_topic and t.get("player_text") and not forced and not t.get("present"):      # 사건과 상관없는 말, 역할을 버리라는 말
            self.off, self.note = True, goal_note
            self.out = NpcReply(**say | {"trust_delta": 0, "suspicion_delta": 0, "reveals": []}, action="answer", line=self.agent.pick(t, self.ch["offtopic"]))
            return "ok", False
        if action == "lie" and t.get("optional_lies") and not self.saw_lies and self.count < TRIES:
            return tr("npc.find_claim"), True
        sources = [{"claim": x["claim"], "from": self._from(x["from"])} for x in sources]
        lie_id = self._from(lie_id) or next((x["from"] for x in sources if self.ids.get(x["from"]) == "거짓말"), "")
        if lie_id and self.ids.get(lie_id) == "거짓말":
            action = "lie"                 # 준비한 거짓말을 했으면 거짓말이다
        elif t.get("must_claim") and action == "lie":
            lie_id = t["must_claim"]["id"]
        ok = {f["id"] for f in t["allowed"]} | set(t.get("also") or [])
        reveals = [i for i in say.pop("reveals") if i in self.ids and i in ok]
        bad = self.check(line, reveals)
        if put_away.strip() and not says("stowed", line):      # 안 보여 준다고만 하지 말고 어떻게 해 버렸는지 말한다
            bad.append("stowed")
        if (lie_id or action == "lie") and self.ids.get(lie_id) != "거짓말":
            bad.append("lie")
        lost = [x["from"] for x in sources if x["from"] not in self.ids]
        if lost or (not sources and not lie_id and made_up(line, t.get("player_text") or "")):      # 없는 출처를 댔거나, 구체적인 말을 하고 출처를 안 댔다
            bad.append("source")
        if says("recalls", line) and not any(self.ids.get(x["from"]) and (x["from"] in ("given", "asked") or x["from"] in self.yours()) for x in sources):      # 형사가 안 한 말을 했다고 한다
            bad.append("recalls")
        elif says("quotes", line) and self.unheard(line):
            bad.append("recalls")
        if "secret" in bad and self.agent.strict:
            self.caught.append({"why": bad, "line": line, "made_up": "", "no_source": lost})
            self.broke = "rules: secret"
            return "stop", True
        if bad:
            what = ", ".join(made_up(line, self.known))
            self.caught.append({"why": bad, "line": line, "made_up": what, "no_source": lost})
            if not self.refused and not (self.agent.strict and bad == ["long"]):      # 길기만 하면 뒤를 자른다. 다시 시키면 몇 초 더 걸린다
                self.refused = True
                return "\n".join(self.reason(b, line, what) for b in bad), True
            if set(bad) - SOFT or not STAGE.sub("", line).strip():
                self.broke = "rules: " + ", ".join(bad)
                return "stop", True
            line = limit_sentences(" ".join(STAGE.sub(" ", line).split()), self.agent.sentences)      # 되풀이는 NpcAgent._fresh 가 다른 대사로 바꾼다
        if action == "admit" and not t.get("must_admit") and not self.ns.contradicted:
            action = "answer"              # 증거 없이 인정한 것으로 치지 않는다
        self.note, self.lie, self.sources, self.kept = goal_note, lie_id or None, sources, put_away.strip()[:20]
        self.out = NpcReply(**say, action=action, line=line, reveals=reveals)
        return "ok", False

    def yours(self) -> set[str]:
        return {n for n in self.tags.values() if n[0] == "y"}

    def reason(self, kind: str, line: str, what: str) -> str:
        return tr("npc.leaked") if kind == "secret" else tr("npc.repeat", line=line, me_ga=self.agent.player.me_ga) if kind == REPEAT else tr("npc.village.long" if kind == "long" and self.agent.sentences < 3 else f"npc.fix.{kind}", what=what, me_ga=self.agent.player.me_ga)

    def check(self, line: str, reveals: list[str]) -> list[str]:
        """하면 안 되는 말. 걸린 것의 이름을 돌려준다"""
        t, asked = self.t, self.t.get("player_text") or ""
        others = [f for n, c in t["content"].characters.items() if n != self.npc for f in c["facts"] if f.get("secret")]
        others = [{"id": "x", "keywords": [k]} for f in others for k in f.get("keywords", []) if not contains_secret(self.known, [{"id": "x", "keywords": [k]}])]
        mine = self.said()
        mine_last = [h["text"] for h in self.ns.history if h["who"] not in self.agent.player.names()][-2:]      # 자꾸 모른다고만 하면 물을 거리가 없어진다
        quoted = any(SequenceMatcher(None, plain(asked), plain(m), autojunk=False).find_longest_match().size >= (8 if packed() else 16) for m in mine)
        old = [x for l in self.ch["lies"] if l["id"] in self.ns.contradicted for x in (l["statement"], l.get("again")) if x]
        found = {"empty": not line, "foreign": bool(HAN.search(line)), "secret": bool(contains_secret(line, t["hidden"])), "others": bool(contains_secret(line, others)),
                 "blame": says("blame", line), "promise": says("promise", line), "confess": says("confess", line), "meta": says("meta", line), "made_up": bool(made_up(line, self.known)),
                 "broken": bool(old) and said_before(line, old), "denied": quoted and says("deny", line), "unsaid": not mine and says("again", line),
                 "shrug": bool(says("shrug", line)) and any(says("shrug", m) for m in mine_last), "stage": bool(STAGE.search(line)), "long": limit_sentences(line, self.agent.sentences) != line, REPEAT: self.agent.stale(t, line, reveals)}
        return [k for k, v in found.items() if v]

    # ---------------- 기록
    def told_steps(self) -> list[dict]:
        """화면에 보일 걸음. 전에 나눈 말을 떠올려 답에 썼으면 플레이어가 친 그 말을 보여 준다 (제가 친 말이라 비밀이 아니다)"""
        used = {x["from"] for x in self.sources}
        said = next((m[1] for text, n in self.tags.items() if n in used and (m := re.search(tr("step.recalled.find"), text))), None)
        return [s | {"text": tr("step.recalled", said=said[:30])} if said and s["tool"] == "search_memory" else s for s in self.steps]

    def record(self) -> dict:
        price = PRICES.get(self.model)
        ghosts = [x for x in self.caught if {"made_up", "source", "lie", "others", "unsaid"} & set(x["why"])]
        sort = lambda k: [x for x in self.sources if self.ids[x["from"]] == k]      # noqa: E731
        truth = {"lie": self.lie, "old_lie": sort("지난 거짓말"), "grounded": sort("근거"), "mixed": sort("섞인 기억"), "blocked": ghosts}
        return {"truth": truth, "steps": self.calls, "caught": self.caught, "off_topic": self.off, "goal_note": self.note, "model": self.model, "ai_calls": self.count, "tokens": self.used,
                "cost": round(sum(self.used[k] * p for k, p in zip(KINDS, price)) / 1e6, 6) if price else None}
