"""NPC Agent 한 턴 (LangGraph).

appraise  : 심리 규칙(app/psych.py)으로 게이지와 마음 상태 계산 — 체면, 기억 오염도, 권위 압박, 상호성
recall    : VectorDB에서 이 인물의 기억 검색 (신념 가중 점수)
rules     : 사람이 정한 규칙으로 말해도 되는 사실, 이번 턴에 꼭 할 주장/인정 계산
generate  : Claude가 대사·감정·행동·게이지 변화를 정함. 「상장 전야」의 용의자는 여기서 도구를 스스로 골라 쓰고 결과를 본 다음 답한다 (app/suspect.py)
validate  : 공개 기준 안 된 비밀을 흘렸는지, 방금 한 말을 또 하는지 검사 → 실패면 generate 1회 더, 그래도 실패면 대본
commit    : 상태 반영 (게이지, 증언 기록, 모순 플래그, 기억 저장)
"""
import json
import re
import time
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from . import psych, rules
from .content import Content
from .days import at
from .lang import CJK, HAN, every, now, packed, tr, using
from .llm import Health, LLMError, MockLLM, NpcReply, TurnSpec
from .memory import Memory
from .state import GameState, Testimony


@dataclass(frozen=True)
class Player:
    """플레이어가 누구인지. 사건마다 다르다. 글은 server.json 의 player.<사건>.* 에 있다"""
    case: str = "ipo"
    small: bool = False       # 아는 게 몇 줄뿐인 사람과 말한다: 마을 사람들, 상장 전야의 조연 (app/village_minds.py)

    def __getattr__(self, name: str) -> str:
        if name.startswith("_"):
            raise AttributeError(name)
        return tr(f"player.{self.case}.{name}")            # game 게임 이름 · me 형사 · me_ga 형사가 · who 소개 · natural 말하는 자리

    def names(self) -> set[str]:
        return every(f"player.{self.case}.me")


MAX_ATTEMPTS = 2
REPEAT = "repeat"                # 비밀을 흘린 것과 구별한다. 되풀이는 다시 말하게만 하고, 버리지는 않는다
SAME_RUN = {True: 10, False: 28}      # 띄어쓰기 빼고 이만큼 똑같이 이어지면 같은 말로 친다. 영어는 한 낱말에 글자가 많아 더 길어야 한다
BRIEF = 4                             # 도구를 쓰는 용의자에게 그냥 보여 주는 최근 말. 더 앞은 찾아야 안다
SHORT = {True: 4, False: 10}          # 이보다 짧은 말(응, Yes)은 되풀이로 치지 않는다


GAME_CALLS = 300                      # 한 판에 용의자 AI 를 몇 번까지


class Fixed(LLMError):
    """AI 와 이어지기는 했는데 한도를 넘었거나 하면 안 되는 말을 고치지 못했다. 정해 둔 대사로 잇는다"""


class Turn(TypedDict, total=False):
    content: Content      # 이 순간의 내용. 날마다 달라진다 (app/days.py)
    npc: str
    player_text: str
    state: GameState      # 플레이어마다 다르다. 에이전트는 모두가 같이 쓰므로 self에 두면 섞인다
    topic: str | None
    said: str | None      # 그 화제 가운데 꼭 이 사실이나 거짓말 (직접 친 말에 맞는 것: app/hear.py). None 이면 안 한 말부터
    exact: bool           # said 말고 다른 것은 안 한다 (이어지는 대화: app/weave.py)
    also: list[str]       # 사실 말고도 reveals 에 적어도 되는 이름 (목격자: 들려준 화제)
    blank: bool           # AI 없이, 정해 둔 말 가운데 맞는 것이 없는 물음. 그 사람답게 되묻는다
    present: dict | None
    share: dict | None
    nearby: list[str]
    room: str | None
    mind: dict
    memories: list[dict]
    allowed: list[dict]
    hidden: list[dict]
    must_claim: dict | None
    optional_lies: list[dict]
    must_admit: dict | None
    present_result: dict | None
    tales: list[dict]     # 도구로 찾아야 나오는 들려줄 얘기 {id, kind, about, text} (목격자: app/witness_minds.py)
    extra: list[str]      # 이 인물만 더 아는 것 (형사의 수사 판단)
    think: Any            # 답을 정하는 다른 방법 (형사는 먼저 조사한다). TurnSpec → NpcReply
    desk: Any             # 도구를 쓰는 용의자의 이번 턴 (app/suspect.py). 안 쓰면 없다
    spec: TurnSpec
    reply: NpcReply | None
    attempts: int
    errors: list[str]
    ok: bool
    result: dict


def _list(rows) -> str:
    return "\n".join(f"- {r}" for r in rows)


def build_system(ch: dict, player: Player = Player()) -> str:
    return tr("npc.village.system" if player.small else "npc.system", game=player.game, me=player.me, me_ga=player.me_ga, who=player.who, natural=player.natural, name=ch["name"], role=ch["role"], persona=ch["persona"],
              speech_style=ch["speech_style"], tells=_list(ch["tells"]), emotions=", ".join(ch["emotions"]), evade=ch.get("evade") or tr("npc.evade"),
              unknown=tr("npc.unknown", list=_list(ch["unknown"])) if ch.get("unknown") else "")


def _has(word: str, text: str) -> bool:
    """글에 그 말이 들어 있나. 한글은 띄어쓰기를 빼고 보고, 영어는 낱말이 시작하는 자리에서만 본다 ('pump' 는 pumped 에 걸리고 'sold' 는 'old' 에 안 걸린다)"""
    if CJK.search(word):
        return word.replace(" ", "") in text.replace(" ", "")
    return bool(re.search(r"(?<![A-Za-z0-9])" + r"\s+".join(map(re.escape, word.replace("’", "'").split())), text.replace("’", "'"), re.I))


def contains_secret(line: str, hidden: list[dict]) -> str | None:
    return next((f["id"] for f in hidden for kw in f.get("keywords", []) if _has(kw, line)), None)


def plain(text: str) -> str:
    return re.sub(r"[\W_]", "", text).lower()


def named(text: str, me: str, me_ga: str) -> str:
    """플레이어의 말로 적힌 증거를 AI 에게 줄 때 '내가'를 플레이어 이름으로 바꾼다. 그대로 주면 AI 가 제 물건으로 읽는다.
    따옴표 안과 주고받은 메시지(→)는 남의 말이라 그대로 둔다. 영어는 바꿀 말이 없어 그대로다"""
    batchim = me_ga.endswith("이")
    to = {"내가": me_ga, "내": me + "의", "나는": me + ("은" if batchim else "는"), "나를": me + ("을" if batchim else "를"), "나한테": me + "한테", "나에게": me + "에게"}
    def line(row: str) -> str:
        if "→" in row:
            return row
        parts = re.split(r'("[^"]*")', row)
        return "".join(p if i % 2 else re.sub(rf"(?<![가-힣])({'|'.join(to)})(?=\s)", lambda m: to[m[1]], p) for i, p in enumerate(parts))
    return "\n".join(map(line, text.split("\n")))


ASIDE = re.compile(r"[^.!?…]*(?:쓰면 안 되는 (?:말|표현|낱말|단어))[^.!?…]*[.!?…]*")      # AI 가 저에게 주어진 규칙을 입 밖에 낸 문장


def whole(line: str) -> str:
    """따옴표에서 뚝 끊긴 마지막 문장은 뺀다 ("소리가 나고 '놔!'"). 한국어 문장은 따옴표로 끝나지 않는다. 그 문장뿐이면 그대로 둔다"""
    line = re.sub(r"(\S+), 아니,? \1(?=[.!?…]|$)", r"\1", ASIDE.sub("", line).strip() or line)      # '화장실이야, 아니 화장실이야'
    return CJK.search(line) and re.sub(r"(?<=[.!?…])\s+[^.!?…'\"‘“]*['\"‘“][^'\"’”]*['\"’”]$", "", line.strip()) or line


def said_before(line: str, mine: list[str]) -> bool:
    """앞에서 한 말과 거의 같은가. 길게 똑같이 이어지거나, 짧은 말이 통째로 겹치면 그렇다."""
    new, tight = plain(line), packed()
    for old in map(plain, mine):
        run = SequenceMatcher(None, new, old, autojunk=False).find_longest_match().size
        if run >= SAME_RUN[tight] or (len(new) >= SHORT[tight] and run >= 0.8 * len(new)):
            return True
    return False


def refrain(mine: list[str], size: int = 7) -> list[str]:
    """제 말 여러 줄에 거듭 나온 토막 (띄어쓰기 없이). 줄은 달라도 이 토막이 또 나오면 같은 말로 들린다. 한국어만"""
    if packed() is False or not mine:
        return []
    rows, out = [plain(m) for m in mine[-6:]], []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            m = SequenceMatcher(None, a, b, autojunk=False).find_longest_match()
            if m.size >= size and not any(a[m.a:m.a + m.size] in o for o in out):
                out.append(a[m.a:m.a + m.size])
    return out


def alike(a: str, b: str) -> int:
    """두 말에 같이 든 세 글자 토막의 수"""
    cut = lambda t: {t[i:i + 3] for i in range(len(t) - 2)}
    return len(cut(a.lower()) & cut(b.lower()))


def worn(motifs: list[list[str]], mine: list[str], asked: str) -> list[list[str]]:
    """요즘 너무 자주 꺼낸 얘깃거리 (강 씨의 죽, 할머니의 귤). 플레이어가 먼저 꺼냈으면 괜찮다."""
    return [m for m in motifs if any(w.lower() in l.lower() for l in mine for w in m) and not any(w.lower() in asked.lower() for w in m)]


def attitude(ns) -> str | None:
    """앞에서 오간 말이 쌓여서 생긴 태도"""
    if ns.suspicion >= 60:
        return tr("attitude.suspected")
    if ns.trust <= 20:
        return tr("attitude.cold")
    if ns.trust >= 75:
        return tr("attitude.warm")
    return None


class NpcAgent:
    sentences = 3            # 한 대답에 몇 문장까지
    fact_rows = 4                 # 한 번 찾을 때 보여 주는 사실의 수
    tools = None             # 책상에서 쓰는 도구. None 이면 suspect.TOOLS
    strict = False           # 비밀이 나오면 다시 시키지 않고 바로 정해 둔 대사로 (app/village_minds.py)

    def __init__(self, content: Content, memory: Memory, llm, player: Player = Player(), health: Health | None = None, desk=None, trace: Path | None = None):
        """desk: 턴마다 만드는 책상 (app/suspect.py 의 Suspect). 있으면 인물이 도구를 쓴다. trace: 턴 기록을 이어 적는 파일"""
        self.content, self.memory, self.llm, self.player = content, memory, llm, player
        self.desk, self.trace = desk, trace
        self.health = health or Health(llm)
        g = StateGraph(Turn)
        g.add_node("appraise", self.appraise)
        g.add_node("recall", self.recall)
        g.add_node("rules", self.rules)
        g.add_node("generate", self.generate)
        g.add_node("validate", self.validate)
        g.add_node("commit", self.commit)
        g.add_edge(START, "appraise")
        g.add_edge("appraise", "recall")
        g.add_edge("recall", "rules")
        g.add_edge("rules", "generate")
        g.add_edge("generate", "validate")
        g.add_conditional_edges("validate", self._route, {"retry": "generate", "commit": "commit"})
        g.add_edge("commit", END)
        self.graph = g.compile()

    # ------------------------------------------------------------------ nodes
    def appraise(self, t: Turn) -> dict:
        mind = psych.appraise(t["content"], t["state"], t["npc"], t.get("player_text", ""), t.get("present"),
                              t.get("share"), t.get("nearby", []), t.get("room"))
        return {"mind": mind}

    def recall(self, t: Turn) -> dict:
        if self.desk and not t.get("think"):         # 도구로 스스로 찾는다
            return {"memories": []}
        query = t.get("player_text") or (self._player_line(t) if t.get("topic") else "")
        if t.get("present"):
            query += " " + t["content"].clues[t["present"]["clue"]]["text"]
        if not query.strip():
            query = tr("npc.first", me_ga=self.player.me_ga)
        return {"memories": self.remembered(t, query)}

    def remembered(self, t: Turn, query: str) -> list[dict]:
        """지금 떠올려도 되는 기억만 (VectorDB)"""
        ch = t["content"].characters[t["npc"]]
        blocked = {f["id"] for f in rules.hidden_facts(t["content"], t["state"], t["npc"])}
        blocked |= {f["id"] for f in self.memory.content.characters.get(t["npc"], ch)["facts"]} - {f["id"] for f in ch["facts"]}      # 아직 오지 않은 날의 사실에 묶인 기억
        bw = psych.belief_weight(t["content"], t["state"], t["npc"])
        return self.memory.recall(t["npc"], query, t["state"].sid, bw, blocked=blocked, swap=self._recast(t["content"], t["npc"]))

    def _recast(self, content: Content, npc: str) -> dict:
        """날이 지나 고쳐 떠올리는 기억 {처음 글: 지금 글}. None 이면 이제 안 떠올린다 (days.json 의 recall)"""
        first = (content.raw or content).characters[npc]["memories"]
        return {first[int(i)]["text"]: v for i, v in content.characters[npc].get("recall", {}).items()}

    def rules(self, t: Turn) -> dict:
        s, npc = t["state"], t["npc"]
        out: dict[str, Any] = {"allowed": rules.allowed_facts(t["content"], s, npc),
                               "hidden": rules.hidden_facts(t["content"], s, npc),
                               "must_claim": None, "must_admit": None, "present_result": None}
        p = t.get("present")
        if p:
            r = rules.check_present(t["content"], npc, p.get("lie_id"), p["clue"], s)
            out["present_result"] = r
            if r["contradiction"]:
                s.npc[npc].contradicted.append(r["lie_id"])
                out["allowed"] = rules.allowed_facts(t["content"], s, npc)
                out["hidden"] = rules.hidden_facts(t["content"], s, npc)
                out["must_admit"] = t["content"].fact(npc, r["reveals_fact"])
        out["allowed"] = psych.adjust_facts(t["content"], s, npc, out["allowed"], t["mind"]["restrict"])
        out["optional_lies"] = []
        if not out["must_admit"]:
            if t.get("exact") and not t["content"].lie(npc, t["said"]):
                out["allowed"] = [f for f in out["allowed"] if f["id"] == t["said"]]
            elif t.get("topic"):
                out["must_claim"] = rules.active_lie(t["content"], s, npc, t["topic"], t.get("said"))
            elif t.get("player_text"):
                topics = {tp["id"]: tp["label"] for tp in t["content"].characters[npc]["topics"]}
                out["optional_lies"] = [
                    {**rules.lie_wording(l, s), "label": topics.get(l["topic"], l["topic"])}
                    for l in t["content"].characters[npc]["lies"]
                    if l["id"] not in s.npc[npc].contradicted and rules.lie_open(l, s, npc)]
        return out

    def generate(self, t: Turn) -> dict:
        ch = t["content"].characters[t["npc"]]
        ns = t["state"].npc[t["npc"]]
        desk = self.desk(self, t) if self.desk and not t.get("think") else None      # 있으면 기억, 사실, 거짓말, 증거, 옛 말은 도구로 찾아야 나온다
        told = set(ns.revealed)
        topic_facts = sorted((f for f in t["allowed"] if f.get("topic") == t.get("topic")), key=lambda f: (f["id"] != t.get("said"), f["id"] in told))   # 안 한 말부터
        me, me_ga = self.player.me, self.player.me_ga
        lines = [tr("npc.now", me=me, trust=ns.trust, suspicion=ns.suspicion, emotion=ns.emotion)]
        if note := attitude(ns):
            lines[0] += tr("npc.attitude", note=note)
        lines += t.get("extra", [])
        if not desk:
            lines.append(tr("npc.memories", list=_list(m["text"] for m in t["memories"])))
            lines.append(self.sayable(t, t["allowed"]))
        if t["mind"]["notes"]:
            lines.append(tr("npc.mind", list=_list(t["mind"]["notes"])))
        if t.get("must_claim"):
            lines.append(tr("npc.claim", text=(f"({t['must_claim']['id']}) " if desk else "") + t["must_claim"]["statement"], tell=self._tell(t)))
        if desk and t.get("optional_lies"):
            lines.append(tr("npc.prepared", list=", ".join(l["label"] for l in t["optional_lies"])))
        elif not desk:
            lines += self.lies(t)
        topics = {tp["id"]: tp["label"] for tp in ch["topics"]}
        for l in ch["lies"]:
            if l["id"] in ns.contradicted and not t.get("must_admit"):     # 옛 거짓말은 인용하지 않는다. 보여 주면 또 쓴다
                now = l.get("after") or rules.wording(t["content"].fact(t["npc"], l["on_contradiction_reveals"]), t["state"], t["npc"])["text"]
                lines.append(tr("npc.broken", label=topics.get(l["topic"], l["topic"]), me=me, text=now))
        if t.get("player_text"):
            if ch.get("press"):
                n = ns.psych.get("press", 0)      # 피하거나 우긴 횟수. 물을수록 같은 말로는 못 버틴다
                lines.append(tr("npc.press", text=ch["press"][0 if n == 0 else 1 if n < 3 else 2]))
            for m in worn(ch.get("motifs", []), self._mine(t)[-2:], t["player_text"]):
                lines.append(tr("npc.worn", list=", ".join(m)))
        if t.get("must_admit"):
            lines.append(tr("npc.admit", id=t["must_admit"]["id"], text=t["must_admit"]["text"]))
        pr = t.get("present_result")
        if t.get("present"):
            clue = t["content"].clues[t["present"]["clue"]]
            lines.append(tr("npc.held_out", me_ga=me_ga, name=clue["name"]) if desk else tr("npc.shown", me=me, me_ga=me_ga, name=clue["name"], text=named(clue["text"], me, me_ga)))
            if pr and not pr["contradiction"] and not desk:
                lines.append(tr("npc.harmless"))
        if ns.history:                            # 이름은 지금 언어의 것으로. 하던 말은 그때 한 그대로다
            lines.append(tr("npc.history", list="\n".join(f"{me if h['who'] in self.player.names() else ch['name']}: {h['text']}" for h in ns.history[-BRIEF if desk else -8:])))
        if REPEAT in t.get("errors", []):
            lines.append(tr("npc.repeat", line=t["reply"].line, me_ga=me_ga))
        if any(e != REPEAT for e in t.get("errors", [])):
            lines.append(tr("npc.leaked"))
        if desk:
            lines += desk.hints()
        lines.append(tr("npc.says", me=me, text=self._player_line(t)))
        said = ch["scripted"]
        if said.get("again") and any(l["npc"] == t["npc"] and l["line"] == said["greeting"] for l in t["state"].log):
            said = said | {"greeting": said["again"]}      # 이미 들은 인사는 되풀이하지 않는다
        spec = TurnSpec(system=build_system(ch, self.player) + (desk.rules() if desk else ""), prompt="\n\n".join(lines), scripted=said,
                        must_claim=t["must_claim"]["statement"] if t.get("must_claim") else None,
                        must_admit=t.get("must_admit"), topic_facts=topic_facts,
                        is_greeting=not t.get("player_text") and not t.get("present") and not t.get("topic"))
        attempts = t.get("attempts", 0) + 1
        try:
            reply = (t.get("think") or desk or self.llm.reply)(spec)
        except LLMError as e:
            print(f"[npc_agent] LLM 오류 → 대본 대사로 대체: {e}", flush=True)
            fixed = isinstance(e, Fixed)            # 연결은 됐는데 한도나 금지 규칙에 걸렸다
            if not fixed:
                self.health.lost(e)
            told = t.get("topic") and topic_facts or spec.is_greeting       # 고른 화제에는 AI 가 없을 때와 똑같이 대본의 사실로 답한다. 연결이 끊겨도 수사는 이어진다
            return {"spec": spec, "desk": desk, "reply": MockLLM().reply(spec) if told and not spec.must_claim and not spec.must_admit else None,
                    "attempts": MAX_ATTEMPTS, "errors": t.get("errors", []) + [f"{'fixed' if fixed else 'llm'}:{e}"]}
        if t.get("blank") and reply.action == "deflect":
            reply = reply.model_copy(update={"line": self.pick(t, [ch["scripted"]["fallback"], ch["scripted"]["deflect"], *ch.get("deflects", [])])})
        if not self._scripted(t):
            reply = reply.model_copy(update={"line": whole(reply.line)})
            self.health.ok()                       # 정해진 대사는 AI 가 살아 있다는 뜻이 아니다
        return {"spec": spec, "desk": desk, "reply": reply, "attempts": MAX_ATTEMPTS if desk else attempts}      # 책상에서 이미 한 번 고쳐 말하게 했다

    def sayable(self, t: Turn, facts: list[dict]) -> str:
        told = t["state"].npc[t["npc"]].revealed
        return tr("npc.allowed", list=_list(f"({f['id']}) {f['text']}" + (tr("npc.told") if f["id"] in told else "") for f in facts))

    def _tell(self, t: Turn) -> str:
        tell = psych.lie_tell(t["content"], t["npc"])
        return tr("npc.tell", note=tell["note"]) if tell else ""

    def lies(self, t: Turn) -> list[str]:
        return [tr("npc.lie", label=l["label"], text=(f"({l['id']}) " if self.desk else "") + l["statement"], me_ga=self.player.me_ga, tell=self._tell(t)) for l in t.get("optional_lies", [])]

    @staticmethod
    def _scripted(t: Turn) -> bool:
        return isinstance(getattr(t.get("think"), "__self__", None), MockLLM)

    def _mine(self, t: Turn) -> list[str]:
        """최근 대화에서 이 인물이 한 말"""
        return [h["text"] for h in t["state"].npc[t["npc"]].history if h["who"] not in self.player.names()]

    def _player_line(self, t: Turn) -> str:
        if t.get("player_text"):
            return t["player_text"]
        if t.get("present"):
            return tr("npc.line.present", name=t["content"].clues[t["present"]["clue"]]["name"])
        if t.get("share"):
            clue = t["content"].clues[t["share"]["clue"]]
            return tr("npc.line.share", name=clue["name"], text=clue["text"])
        tp = next((x for x in t["content"].characters[t["npc"]]["topics"] if x["id"] == t.get("topic")), None)
        return tr("npc.line.topic", label=tp["label"], prompt=tp["prompt"]) if tp else tr("npc.line.first")

    def validate(self, t: Turn) -> dict:
        reply = t.get("reply")
        if reply is None:
            return {"ok": False}
        leaked = contains_secret(reply.line, t["hidden"])
        if leaked:
            return {"ok": False, "errors": t.get("errors", []) + [leaked]}
        if HAN.search(reply.line):
            return {"ok": False, "errors": t.get("errors", []) + ["foreign"]}
        allowed_ids = {f["id"] for f in t["allowed"]} | set(t.get("also") or [])
        if any(r not in allowed_ids for r in reply.reveals):
            return {"ok": False, "errors": t.get("errors", []) + ["reveals-outside-allowed"]}
        return self._fresh(t, reply)

    def _fresh(self, t: Turn, reply: NpcReply) -> dict:
        """직접 친 말에 앞에서 한 대답을 또 하면 한 번 다시 시킨다. 그래도 같으면 아직 안 쓴 대본 대사로 바꾼다."""
        if t.get("think") or (t.get("desk") and (t["desk"].off or t["desk"].slipped)) or not self.stale(t, reply.line, reply.reveals):
            return {"ok": True}                 # 형사(think)는 답을 정할 때 이미 보았다
        ch, mine = t["content"].characters[t["npc"]], self._mine(t)
        if t.get("attempts", 0) < MAX_ATTEMPTS:
            return {"ok": False, "errors": t.get("errors", []) + [REPEAT]}
        if t["state"].beat:                     # 2일차부터는 두 번째 대답을 그대로 쓴다. 자기 일을 물었는데 "모른다"로 바뀌면 거짓말처럼 들린다
            return {"ok": True, "errors": t.get("errors", []) + [REPEAT]}
        spare = next((l for l in ch.get("deflects", []) if not said_before(l, mine)), None)
        if spare:
            reply = reply.model_copy(update={"line": spare, "action": "deflect", "reveals": []})
        return {"ok": True, "reply": reply, "errors": t.get("errors", []) + [REPEAT]}

    def stale(self, t: Turn, line: str, reveals: list[str]) -> bool:
        """직접 친 말에 앞에서 한 대답을 또 하는가. 새로 알려 주는 사실이 있으면 되풀이가 아니다"""
        if not t.get("player_text") or t.get("topic") or t.get("must_admit") or set(reveals) - set(t["state"].npc[t["npc"]].revealed):
            return False
        mine = self._mine(t)
        tired = worn(t["content"].characters[t["npc"]].get("motifs", []), mine[-2:], t["player_text"])
        return said_before(line, mine) or any(r in plain(line) and r not in plain(t["player_text"]) for r in refrain(mine)) or any(w.lower() in line.lower() for m in tired for w in m)

    def pick(self, t: Turn, lines: list[str]) -> str:
        """정해 둔 대사 가운데 요즘 안 한 것. 다 했으면 가장 오래전에 한 것"""
        mine = self._mine(t)
        return next((l for l in lines if not said_before(l, mine)), None) or min(lines, key=lambda l: max((i for i, m in enumerate(mine) if m == l), default=-1))

    def _route(self, t: Turn) -> str:
        if t.get("ok") or t.get("attempts", 0) >= MAX_ATTEMPTS:
            return "commit"
        return "retry"

    def commit(self, t: Turn) -> dict:
        s, npc = t["state"], t["npc"]
        ch = t["content"].characters[npc]
        ns = s.npc[npc]
        llm_failed = any(e.startswith("llm:") for e in t.get("errors", []))
        fixed = any(e.startswith("fixed:") for e in t.get("errors", []))
        desk, free = t.get("desk"), False
        if llm_failed and t.get("player_text") and not t.get("topic") and not t.get("must_admit"):
            # 직접 친 말에 AI 가 답을 못 했다. 없던 일로 한다: 부르는 쪽이 저장하지 않고, 화면은 친 말을 돌려준다
            return {"result": {"failed": True, "line": ch["scripted"]["fallback"], "emotion": ns.emotion, "panel": None, "new_testimonies": [], "contradiction": False}}
        reply = t.get("reply") if t.get("ok") else None
        if reply is None:  # 대본으로 대체
            if t.get("must_admit"):
                line, action, reveals = t["must_admit"]["text"], "admit", [t["must_admit"]["id"]]
            elif t.get("must_claim"):
                line, action, reveals = t["must_claim"]["statement"], "lie", []
            elif fixed:                             # 물은 사람 탓이 아니다. 부르는 쪽이 질문 횟수를 돌려준다
                line, action, reveals, free = self.pick(t, [ch["scripted"]["deflect"], *ch.get("deflects", []), ch["scripted"]["fallback"]]), "deflect", [], True
            else:
                key = "fallback" if any(e.startswith("llm:") for e in t.get("errors", [])) else "deflect"
                line, action, reveals = ch["scripted"][key], "deflect", []
            reply = NpcReply(action=action, line=line, emotion=ns.emotion, trust_delta=0, suspicion_delta=0,
                             reveals=reveals, thought="(대본 대사로 대체)")
        lied = (t.get("must_claim") and reply.action != "admit") or (reply.action == "lie" and t.get("optional_lies"))
        tell = psych.lie_tell(t["content"], npc)
        emotion = reply.emotion if reply.emotion in ch["emotions"] else "normal"
        if lied and tell:                       # 거짓말 버릇은 코드가 보장한다
            emotion = tell["emotion"]
        elif t["mind"]["force_emotion"] and emotion == "normal":
            emotion = t["mind"]["force_emotion"]
        line = psych.limit_sentences(reply.line, self.sentences) if t.get("ok") else reply.line   # 대본은 그대로
        td = max(-10, min(10, reply.trust_delta))
        sd = max(-10, min(15, reply.suspicion_delta))
        ns.trust = max(0, min(100, ns.trust + td))
        ns.suspicion = max(0, min(100, ns.suspicion + sd))
        ns.emotion = emotion

        reveals = set(reply.reveals) & {f["id"] for f in t["allowed"]}
        if t.get("must_admit"):
            reveals.add(t["must_admit"]["id"])
        new_testimonies = []

        def add_testimony(tid, text, lie_id=None):
            if any(x.id == tid or (lie_id and x.lie_id == lie_id) for x in s.testimonies):
                return
            s.testimonies.append(Testimony(id=tid, npc=npc, text=text, lie_id=lie_id))
            new_testimonies.append(tid)

        if t.get("must_claim") and reply.action != "admit":
            lie = t["must_claim"]
            add_testimony(lie["id"], lie.get("testimony", lie["statement"]), lie["id"])
        elif reply.action == "lie" and t.get("optional_lies"):
            lie = next((l for l in t["optional_lies"] if desk and l["id"] == desk.lie), max(t["optional_lies"], key=lambda l: alike(line, l["statement"])))      # 도구를 쓰는 용의자는 무슨 거짓말인지 id 로 댄다. 아니면 한 말과 가장 닮은 것
            add_testimony(lie["id"], lie.get("testimony", lie["statement"]), lie["id"])
        if desk and desk.slipped and t.get("ok"):
            add_testimony(desk.slipped["id"], line)
        said = {f["id"]: f for f in t["allowed"]}
        for fid in sorted(reveals):
            f = said.get(fid) or t["content"].fact(npc, fid)
            if fid not in ns.revealed:
                ns.revealed.append(fid)
            if f.get("testimony"):
                add_testimony(fid, f["text"], f.get("lie_id"))

        kept = None                             # 끝내 안 보여 준 물건. 처음 한 번만 화면에 알린다
        if desk and t.get("ok") and desk.kept:
            rows = s.flags.setdefault("put_away", {}).setdefault(npc, [])
            if not any(plain(desk.kept) in plain(r) or plain(r) in plain(desk.kept) for r in rows):
                rows.append(kept := desk.kept)

        contradiction = bool(t.get("present_result") and t["present_result"]["contradiction"])
        if contradiction:
            s.flags[f"{npc}_contradicted"] = True
            ns.psych["press"] = 0
        elif t.get("player_text") and not free and reply.action in ("deflect", "lie", "silent"):
            ns.psych["press"] = ns.psych.get("press", 0) + 1
        face_delta = psych.after_turn(t["content"], s, npc, t.get("present"), contradiction)

        player = self._player_line(t)
        ns.history.append({"who": self.player.me, "text": player})
        ns.history.append({"who": ch["name"], "text": line})
        ns.history[:] = ns.history[-12:]
        self.memory.remember(npc, s.sid, tr("npc.remember", me_ga=self.player.me_ga, asked=player, line=line))
        s.log.append({"npc": npc, "action": reply.action, "thought": reply.thought, "asked": player, "line": line} | ({"note": t["desk"].note} if t.get("desk") and t["desk"].note else {}))

        mind_rows = list(t["mind"]["panel"])
        for g in psych.panel_gauges(s, npc):
            if g.get("id") == "face":
                g["d"] = face_delta
            mind_rows.insert(0, g)

        panel = {"npc": ch["name"], "emotion": emotion, "action": tr(f"action.{reply.action}"),
                 "trust": ns.trust, "trust_delta": td, "suspicion": ns.suspicion, "suspicion_delta": sd,
                 "memories_used": len(desk.remembered if desk else t.get("memories", [])), "retries": int(desk.refused) if desk else 0 if llm_failed else max(0, t.get("attempts", 1) - 1),
                 "engine": MockLLM.name if self._scripted(t) else getattr(self.llm, "name", "?") + (tr("npc.script_error") if llm_failed else ""),
                 "mind": mind_rows}
        return {"result": {"line": line, "emotion": emotion, "panel": panel, "new_testimonies": new_testimonies, "contradiction": contradiction, **({"told": sorted(set(reply.reveals) & set(t["also"]))} if t.get("also") else {}),
                           **({"steps": desk.told_steps(), "free": free} if desk else {}), **({"put_away": kept} if kept else {})}}

    def spent(self, s: GameState) -> bool:
        """이 판에서 쓸 AI 횟수를 다 썼나. 그 뒤로는 AI 가 꺼진 것처럼 대본으로 이어진다"""
        return bool(self.desk) and s.flags.get("ai_calls", 0) >= GAME_CALLS

    def _note(self, out: dict, sec: float) -> None:
        """턴 하나를 기록 파일에 한 줄로. 못 적어도 게임은 이어진다. 화면에는 안 나간다"""
        s, r = out["state"], out.get("reply")
        row = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "sid": s.sid, "lang": now.get(), "day": s.day, "npc": out["npc"], "name": out["content"].characters[out["npc"]]["name"], "asked": self._player_line(out), "topic": out.get("topic"),
               "present": (out.get("present") or {}).get("clue"), "share": (out.get("share") or {}).get("clue"), **out["desk"].record(), "line": out["result"]["line"],
               "action": r and r.action, "why": r and r.thought, "errors": out.get("errors", []), "sec": round(sec, 2)}
        try:
            self.trace.parent.mkdir(parents=True, exist_ok=True)
            with self.trace.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError as e:
            print(f"[npc_agent] 기록을 못 적음: {e}", flush=True)

    def can_say(self, state: GameState, npc: str, key: str, nearby: list[str]) -> dict | None:
        """이 사실이나 거짓말을 지금 할 수 있나. 할 수 있으면 그것 (아직 못 밝힐 사실, 이미 깨진 거짓말은 None)"""
        content = at(self.content, state)
        if lie := content.lie(npc, key):
            return lie if key not in state.npc[npc].contradicted and rules.lie_open(lie, state, npc) else None
        by = content.characters[npc].get("psych", {}).get("authority", {}).get("by")
        return next((f for f in psych.adjust_facts(content, state, npc, rules.allowed_facts(content, state, npc), by in nearby) if f["id"] == key), None)

    # ------------------------------------------------------------------ 다른 인물이 물을 때
    def vouch(self, npc: str, question: str, facts: list[str], asker: Player) -> str:
        """플레이어가 아닌 사람(형사)이 물은 데 이 인물로서 한마디 한다. 쓸 수 있는 사실은 부르는 쪽이 정해 준다.
        판을 받지 않으므로 신뢰도도 대화 기록도 못 바꾸고, 인물 설정과 떠오르는 기억도 안 보여 준다"""
        ch = self.content.characters[npc]
        ch = ch | {"persona": ch["role"]}                # 인물 설정에는 아직 안 나온 얘기가 있다. 누구인지만 알려 준다
        prompt = [tr("npc.allowed", list=_list(facts)), tr("npc.asked_by", me_ga=asker.me_ga), tr("npc.says", me=asker.me, text=question)]
        return psych.limit_sentences(self.llm.reply(TurnSpec(system=build_system(ch, asker), prompt="\n\n".join(prompt), scripted=ch["scripted"])).line)

    # ------------------------------------------------------------------ entry
    def run(self, state: GameState, npc: str, player_text: str = "", topic: str | None = None,
            present: dict | None = None, share: dict | None = None, nearby: list[str] | None = None,
            room: str | None = None, extra: list[str] | None = None, think=None, said: str | None = None, exact: bool = False, blank: bool = False, also: list[str] | None = None, tales: list[dict] | None = None) -> dict:
        content = at(self.content, state)
        if present and present.get("lie_id") and topic is None:
            lie = content.lie(npc, present["lie_id"])
            topic = lie["topic"] if lie else None
        start = time.monotonic()
        with using(self.content.lang):
            out = self.graph.invoke({"content": content, "state": state, "npc": npc, "player_text": player_text, "topic": topic, "said": said, "exact": exact, "blank": blank, "also": also or [], "tales": tales or [], "present": present,
                                     "share": share, "nearby": nearby or [], "room": room, "extra": extra or [], "think": think, "attempts": 0, "errors": []})
            if self.trace and out.get("desk"):
                self._note(out, time.monotonic() - start)
        return out["result"]
