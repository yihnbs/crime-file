"""NPC Agent 한 턴 (LangGraph).

appraise  : 심리 규칙(app/psych.py)으로 게이지와 마음 상태 계산 — 체면, 기억 오염도, 권위 압박, 상호성
recall    : VectorDB에서 이 인물의 기억 검색 (신념 가중 점수)
rules     : 사람이 정한 규칙으로 말해도 되는 사실, 이번 턴에 꼭 할 주장/인정 계산
generate  : Claude가 대사·감정·행동·게이지 변화를 정함
validate  : 공개 기준 안 된 비밀을 흘렸는지, 방금 한 말을 또 하는지 검사 → 실패면 generate 1회 더, 그래도 실패면 대본
commit    : 상태 반영 (게이지, 증언 기록, 모순 플래그, 기억 저장)
"""
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from . import psych, rules
from .content import Content
from .llm import Health, LLMError, MockLLM, NpcReply, TurnSpec
from .memory import Memory
from .state import GameState, Testimony


@dataclass(frozen=True)
class Player:
    """플레이어가 누구인지. 사건마다 다르다"""
    game: str = "상장 전야"
    me: str = "형사"
    me_ga: str = "형사가"
    who: str = "플레이어는 이 사건을 수사하는 형사다."
    natural: str = "실제 사람이 취조받을 때처럼"


ACTION_LABEL = {"answer": "답함", "deflect": "둘러댐", "lie": "답함", "admit": "인정", "silent": "침묵"}
MAX_ATTEMPTS = 2
REPEAT = "repeat"                # 비밀을 흘린 것과 구별한다. 되풀이는 다시 말하게만 하고, 버리지는 않는다
SAME_RUN = 10                    # 띄어쓰기 빼고 이만큼 똑같이 이어지면 같은 말로 친다
EVADE = "피하고 싶은 질문이면 피하는 티가 나게 성격대로 둘러댄다."   # 인물에 evade가 있으면 그걸 쓴다

SYSTEM_TEMPLATE = """너는 추리 게임 「{game}」 속 인물 '{name}'({role})이다. {who}

[너는 누구인가]
{persona}

[말투]
{speech_style}

[너의 버릇]
{tells}
버릇은 한 대사에 많아야 하나만, 세 번에 한 번 정도만 드러낸다. 여러 버릇을 한꺼번에 몰아 쓰면 연기처럼 보인다.
{unknown}
[규칙]
0. {me_ga} 방금 한 질문에 먼저 답한다. 묻지 않은 이야기(자기 알리바이 등)로 화제를 돌리지 않는다. {evade}
1. 한국어로, 3문장 이하로 말한다. 지문이나 괄호 행동 묘사는 쓰지 않는다. {natural} 자연스러운 구어체로 말하고, 번역투나 어색하게 공손한 표현('여쭤봐도 될까요' 같은)은 쓰지 않는다.
1-1. 대사 끝에 굳이 질문을 붙여 되묻지 않는다. 되묻기는 대화 흐름상 정말 궁금할 때만 짧게 한다.
2. 사용자 메시지의 '말해도 되는 사실'에 없는 비밀은 절대 직접 말하지 않는다. 아는 척, 모르는 척은 성격대로 해도 된다.
3. '반드시 할 주장'이 있으면 그 내용을 네 말투로 그대로 주장한다.
4. '반드시 인정할 사실'이 있으면 그 사실을 인정한다. 어떻게 인정할지(변명하며, 화내며, 체념하며)는 성격대로 고른다.
5. 새로 지어낸 사실(시간, 장소, 사람)을 덧붙이지 않는다.
6. '떠오르는 기억'은 머릿속 생각이다. 말투와 감정에만 쓰고, '말해도 되는 사실'에 없는 내용은 입 밖에 내지 않는다.
7. '최근 대화'에서 네가 이미 한 문장, 핑계, 비유를 또 쓰지 않는다. 같은 걸 또 물으면 "아까 말했잖아"처럼 짧게 받고, 이번 질문에만 맞는 말을 한다. {me}의 질문을 그대로 따라 말하지 않는다.
8. {me_ga} 앞에서 한 말(의심, 위로, 거짓말, 보여 준 증거)을 기억하고 태도에 드러낸다. 몰아붙였으면 거리를 두고, 믿어 줬으면 조금 풀린다.

[출력 필드]
- action: answer(사실대로 답함) / deflect(둘러댐) / lie(준비한 주장을 함) / admit(인정) / silent(대답 거부)
- line: {me}에게 하는 대사
- emotion: {emotions} 중 하나
- trust_delta: 이번 대화로 {me}에 대한 신뢰 변화 (-10~10)
- suspicion_delta: {me_ga} 너를 의심한다고 느끼는 정도의 변화 (-10~15)
- reveals: 이번 대사에서 말한 '말해도 되는 사실'의 id 목록
- thought: 왜 이렇게 대답했는지 한 문장 (게임이 끝난 뒤 공개된다)
"""


class Turn(TypedDict, total=False):
    npc: str
    player_text: str
    state: GameState      # 플레이어마다 다르다. 에이전트는 모두가 같이 쓰므로 self에 두면 섞인다
    topic: str | None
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
    spec: TurnSpec
    reply: NpcReply | None
    attempts: int
    errors: list[str]
    ok: bool
    result: dict


def build_system(ch: dict, player: Player = Player()) -> str:
    unknown = "\n[너는 모르는 것]\n" + "\n".join(f"- {u}" for u in ch["unknown"]) + "\n물으면 모른다고 한다. 짐작으로 지어내지 않는다.\n" if ch.get("unknown") else ""
    return SYSTEM_TEMPLATE.format(game=player.game, me=player.me, me_ga=player.me_ga, who=player.who, natural=player.natural, name=ch["name"], role=ch["role"], persona=ch["persona"],
                                  speech_style=ch["speech_style"], tells="\n".join(f"- {t}" for t in ch["tells"]),
                                  emotions=", ".join(ch["emotions"]), evade=ch.get("evade", EVADE), unknown=unknown)


def contains_secret(line: str, hidden: list[dict]) -> str | None:
    compact = line.replace(" ", "")
    for f in hidden:
        for kw in f.get("keywords", []):
            if kw.replace(" ", "") in compact:
                return f["id"]
    return None


def _plain(text: str) -> str:
    return re.sub(r"[^0-9A-Za-z가-힣]", "", text)


def said_before(line: str, mine: list[str]) -> bool:
    """앞에서 한 말과 거의 같은가. 길게 똑같이 이어지거나, 짧은 말이 통째로 겹치면 그렇다."""
    new = _plain(line)
    for old in map(_plain, mine):
        run = SequenceMatcher(None, new, old, autojunk=False).find_longest_match().size
        if run >= SAME_RUN or (len(new) >= 4 and run >= 0.8 * len(new)):
            return True
    return False


def worn(motifs: list[list[str]], mine: list[str], asked: str) -> list[list[str]]:
    """요즘 너무 자주 꺼낸 얘깃거리 (강 씨의 죽, 할머니의 귤). 플레이어가 먼저 꺼냈으면 괜찮다."""
    return [m for m in motifs if any(w in l for l in mine for w in m) and not any(w in asked for w in m)]


def attitude(ns) -> str | None:
    """앞에서 오간 말이 쌓여서 생긴 태도"""
    if ns.suspicion >= 60:
        return "의심받는 걸 안다. 말을 고르고, 먼저 꺼내는 얘기가 없다."
    if ns.trust <= 20:
        return "말을 섞기 싫다. 한 문장으로 끊는다."
    if ns.trust >= 75:
        return "마음을 열었다. 말해도 되는 사실이라면 묻지 않은 것도 하나쯤 덧붙인다."
    return None


class NpcAgent:
    def __init__(self, content: Content, memory: Memory, llm, player: Player = Player(), health: Health | None = None):
        self.content, self.memory, self.llm, self.player = content, memory, llm, player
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
        mind = psych.appraise(self.content, t["state"], t["npc"], t.get("player_text", ""), t.get("present"),
                              t.get("share"), t.get("nearby", []), t.get("room"))
        return {"mind": mind}

    def recall(self, t: Turn) -> dict:
        ch = self.content.characters[t["npc"]]
        query = t.get("player_text") or (self._player_line(t) if t.get("topic") else "")
        if t.get("present"):
            query += " " + self.content.clues[t["present"]["clue"]]["text"]
        if not query.strip():
            query = f"{self.player.me_ga} 처음 말을 걸었다"
        blocked = {f["id"] for f in rules.hidden_facts(self.content, t["state"], t["npc"])}
        bw = psych.belief_weight(self.content, t["state"], t["npc"])
        mems = self.memory.recall(t["npc"], query, t["state"].sid, bw, blocked=blocked)
        return {"memories": mems}

    def rules(self, t: Turn) -> dict:
        s, npc = t["state"], t["npc"]
        out: dict[str, Any] = {"allowed": rules.allowed_facts(self.content, s, npc),
                               "hidden": rules.hidden_facts(self.content, s, npc),
                               "must_claim": None, "must_admit": None, "present_result": None}
        p = t.get("present")
        if p:
            r = rules.check_present(self.content, npc, p.get("lie_id"), p["clue"], s)
            out["present_result"] = r
            if r["contradiction"]:
                s.npc[npc].contradicted.append(r["lie_id"])
                out["allowed"] = rules.allowed_facts(self.content, s, npc)
                out["hidden"] = rules.hidden_facts(self.content, s, npc)
                out["must_admit"] = self.content.fact(npc, r["reveals_fact"])
        out["allowed"] = psych.adjust_facts(self.content, s, npc, out["allowed"], t["mind"]["restrict"])
        out["optional_lies"] = []
        if not out["must_admit"]:
            if t.get("topic"):
                out["must_claim"] = rules.active_lie(self.content, s, npc, t["topic"])
            elif t.get("player_text"):
                topics = {tp["id"]: tp["label"] for tp in self.content.characters[npc]["topics"]}
                out["optional_lies"] = [
                    {**rules.lie_wording(l, s), "label": topics.get(l["topic"], l["topic"])}
                    for l in self.content.characters[npc]["lies"]
                    if l["id"] not in s.npc[npc].contradicted and rules.lie_open(l, s, npc)]
        return out

    def generate(self, t: Turn) -> dict:
        ch = self.content.characters[t["npc"]]
        ns = t["state"].npc[t["npc"]]
        told = set(ns.revealed)
        topic_facts = sorted((f for f in t["allowed"] if f.get("topic") == t.get("topic")), key=lambda f: f["id"] in told)   # 안 한 말부터
        lines = [f"[현재 상태] {self.player.me}에 대한 신뢰 {ns.trust}/100, 의심받는 느낌 {ns.suspicion}/100, 지금 감정 {ns.emotion}"]
        if note := attitude(ns):
            lines[0] += f"\n태도: {note}"
        lines.append("[떠오르는 기억]\n" + "\n".join(f"- {m['text']}" for m in t["memories"]))
        lines.append("[말해도 되는 사실]\n" + "\n".join(
            f"- ({f['id']}) {f['text']}" + (" (이미 한 말. 또 물으면 이만큼만 짧게)" if f["id"] in told else "") for f in t["allowed"]))
        if t["mind"]["notes"]:
            lines.append("[지금 마음 상태]\n" + "\n".join(f"- {n}" for n in t["mind"]["notes"]))
        tell = psych.lie_tell(self.content, t["npc"])
        tell_note = f"\n거짓말할 때의 버릇 — {tell['note']}" if tell else ""
        if t.get("must_claim"):
            lines.append(f"[반드시 할 주장] {t['must_claim']['statement']}{tell_note}")
        for l in t.get("optional_lies", []):
            lines.append(f"[준비한 거짓말 · 주제: {l['label']}] {l['statement']}\n"
                         f"{self.player.me_ga} 바로 이 주제를 물을 때만 이 내용으로 주장하고 action을 lie로 한다. "
                         f"다른 걸 물으면 꺼내지 않는다.{tell_note}")
        topics = {tp["id"]: tp["label"] for tp in ch["topics"]}
        for l in ch["lies"]:
            if l["id"] in ns.contradicted and not t.get("must_admit"):     # 옛 거짓말은 인용하지 않는다. 보여 주면 또 쓴다
                now = l.get("after") or rules.wording(self.content.fact(t["npc"], l["on_contradiction_reveals"]), t["state"], t["npc"])["text"]
                lines.append(f"[들통난 거짓말 · 주제: {topics.get(l['topic'], l['topic'])}] 앞서 한 말이 증거로 깨졌고 {self.player.me}도 안다. "
                             f"이제 할 수 있는 말: {now}\n전에 하던 말로 돌아가지 않는다.")
        if t.get("player_text"):
            if ch.get("press"):
                n = ns.psych.get("press", 0)      # 피하거나 우긴 횟수. 물을수록 같은 말로는 못 버틴다
                lines.append(f"[이번 대답의 태도] {ch['press'][0 if n == 0 else 1 if n < 3 else 2]}")
            for m in worn(ch.get("motifs", []), self._mine(t)[-2:], t["player_text"]):
                lines.append(f"[이번에는 꺼내지 말 것] {', '.join(m)} — 방금 꺼냈다.")
        if t.get("must_admit"):
            lines.append(f"[반드시 인정할 사실] ({t['must_admit']['id']}) {t['must_admit']['text']}")
        pr = t.get("present_result")
        if t.get("present"):
            clue = self.content.clues[t["present"]["clue"]]
            lines.append(f"[{self.player.me_ga} 들이민 증거] {clue['name']}: {clue['text']}")
            if pr and not pr["contradiction"]:
                lines.append("[판단] 이 증거는 네 진술과 직접 모순되지 않는다. 당황할 필요 없다.")
        if ns.history:
            lines.append("[최근 대화]\n" + "\n".join(f"{h['who']}: {h['text']}" for h in ns.history[-8:]))
        if REPEAT in t.get("errors", []):
            lines.append(f"[주의] 직전에 쓴 대사가 앞에서 한 말과 같았다: \"{t['reply'].line}\" 그 문장과 핑계를 버리고, {self.player.me_ga} 방금 한 말에만 맞는 다른 대답을 해라.")
        if any(e != REPEAT for e in t.get("errors", [])):
            lines.append("[주의] 직전 대사에 '말해도 되는 사실'에 없는 내용이 있었다. 그 내용을 빼고 다시 말해라.")
        lines.append(f"[{self.player.me}] {self._player_line(t)}")
        spec = TurnSpec(system=build_system(ch, self.player), prompt="\n\n".join(lines), scripted=ch["scripted"],
                        must_claim=t["must_claim"]["statement"] if t.get("must_claim") else None,
                        must_admit=t.get("must_admit"), topic_facts=topic_facts,
                        is_greeting=not t.get("player_text") and not t.get("present") and not t.get("topic"))
        attempts = t.get("attempts", 0) + 1
        try:
            reply = self.llm.reply(spec)
        except LLMError as e:
            print(f"[npc_agent] LLM 오류 → 대본 대사로 대체: {e}", flush=True)
            self.health.lost(e)
            told = t.get("topic") and topic_facts or spec.is_greeting       # 고른 화제에는 AI 가 없을 때와 똑같이 대본의 사실로 답한다. 연결이 끊겨도 수사는 이어진다
            return {"spec": spec, "reply": MockLLM().reply(spec) if told and not spec.must_claim and not spec.must_admit else None,
                    "attempts": MAX_ATTEMPTS, "errors": t.get("errors", []) + [f"llm:{e}"]}
        self.health.ok()
        return {"spec": spec, "reply": reply, "attempts": attempts}

    def _mine(self, t: Turn) -> list[str]:
        """최근 대화에서 이 인물이 한 말"""
        name = self.content.characters[t["npc"]]["name"]
        return [h["text"] for h in t["state"].npc[t["npc"]].history if h["who"] == name]

    def _player_line(self, t: Turn) -> str:
        if t.get("player_text"):
            return t["player_text"]
        if t.get("present"):
            return "(증거를 내밀며 말없이 바라본다)"
        if t.get("share"):
            clue = self.content.clues[t["share"]["clue"]]
            return f"(먼저 정보를 알려준다) {clue['name']}: {clue['text']}"
        tp = next((x for x in self.content.characters[t["npc"]]["topics"] if x["id"] == t.get("topic")), None)
        return f"({tp['label']}에 대해 묻는다: {tp['prompt']})" if tp else "(처음 말을 건다)"

    def validate(self, t: Turn) -> dict:
        reply = t.get("reply")
        if reply is None:
            return {"ok": False}
        leaked = contains_secret(reply.line, t["hidden"])
        if leaked:
            return {"ok": False, "errors": t.get("errors", []) + [leaked]}
        allowed_ids = {f["id"] for f in t["allowed"]}
        if any(r not in allowed_ids for r in reply.reveals):
            return {"ok": False, "errors": t.get("errors", []) + ["reveals-outside-allowed"]}
        return self._fresh(t, reply)

    def _fresh(self, t: Turn, reply: NpcReply) -> dict:
        """직접 친 말에 앞에서 한 대답을 또 하면 한 번 다시 시킨다. 그래도 같으면 아직 안 쓴 대본 대사로 바꾼다."""
        ch, ns = self.content.characters[t["npc"]], t["state"].npc[t["npc"]]
        if not t.get("player_text") or t.get("topic") or t.get("must_admit") or set(reply.reveals) - set(ns.revealed):
            return {"ok": True}                 # 새로 알려 주는 사실이 있으면 되풀이가 아니다
        mine = self._mine(t)
        stale = worn(ch.get("motifs", []), mine[-2:], t["player_text"])
        if not said_before(reply.line, mine) and not any(w in reply.line for m in stale for w in m):
            return {"ok": True}
        if t.get("attempts", 0) < MAX_ATTEMPTS:
            return {"ok": False, "errors": t.get("errors", []) + [REPEAT]}
        spare = next((l for l in ch.get("deflects", []) if not said_before(l, mine)), None)
        if spare:
            reply = reply.model_copy(update={"line": spare, "action": "deflect", "reveals": []})
        return {"ok": True, "reply": reply, "errors": t.get("errors", []) + [REPEAT]}

    def _route(self, t: Turn) -> str:
        if t.get("ok") or t.get("attempts", 0) >= MAX_ATTEMPTS:
            return "commit"
        return "retry"

    def commit(self, t: Turn) -> dict:
        s, npc = t["state"], t["npc"]
        ch = self.content.characters[npc]
        ns = s.npc[npc]
        llm_failed = any(e.startswith("llm:") for e in t.get("errors", []))
        if llm_failed and t.get("player_text") and not t.get("topic") and not t.get("must_admit"):
            # 직접 친 말에 AI 가 답을 못 했다. 없던 일로 한다: 부르는 쪽이 저장하지 않고, 화면은 친 말을 돌려준다
            return {"result": {"failed": True, "line": ch["scripted"]["fallback"], "emotion": ns.emotion, "panel": None, "new_testimonies": [], "contradiction": False}}
        reply = t.get("reply") if t.get("ok") else None
        if reply is None:  # 대본으로 대체
            if t.get("must_admit"):
                line, action, reveals = t["must_admit"]["text"], "admit", [t["must_admit"]["id"]]
            elif t.get("must_claim"):
                line, action, reveals = t["must_claim"]["statement"], "lie", []
            else:
                key = "fallback" if any(e.startswith("llm:") for e in t.get("errors", [])) else "deflect"
                line, action, reveals = ch["scripted"][key], "deflect", []
            reply = NpcReply(action=action, line=line, emotion=ns.emotion, trust_delta=0, suspicion_delta=0,
                             reveals=reveals, thought="(대본 대사로 대체)")
        lied = (t.get("must_claim") and reply.action != "admit") or (reply.action == "lie" and t.get("optional_lies"))
        tell = psych.lie_tell(self.content, npc)
        emotion = reply.emotion if reply.emotion in ch["emotions"] else "normal"
        if lied and tell:                       # 거짓말 버릇은 코드가 보장한다
            emotion = tell["emotion"]
        elif t["mind"]["force_emotion"] and emotion == "normal":
            emotion = t["mind"]["force_emotion"]
        line = psych.limit_sentences(reply.line) if t.get("ok") else reply.line   # 대본은 그대로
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
            add_testimony(lie["id"], lie["statement"], lie["id"])
        elif reply.action == "lie" and t.get("optional_lies"):
            lie = t["optional_lies"][0]
            add_testimony(lie["id"], lie["statement"], lie["id"])
        said = {f["id"]: f for f in t["allowed"]}
        for fid in sorted(reveals):
            f = said.get(fid) or self.content.fact(npc, fid)
            if fid not in ns.revealed:
                ns.revealed.append(fid)
            if f.get("testimony"):
                add_testimony(fid, f["text"], f.get("lie_id"))

        contradiction = bool(t.get("present_result") and t["present_result"]["contradiction"])
        if contradiction:
            s.flags[f"{npc}_contradicted"] = True
            ns.psych["press"] = 0
        elif t.get("player_text") and reply.action in ("deflect", "lie", "silent"):
            ns.psych["press"] = ns.psych.get("press", 0) + 1
        face_delta = psych.after_turn(self.content, s, npc, t.get("present"), contradiction)

        player = self._player_line(t)
        ns.history.append({"who": self.player.me, "text": player})
        ns.history.append({"who": ch["name"], "text": line})
        ns.history[:] = ns.history[-12:]
        self.memory.remember(npc, s.sid, f"{self.player.me_ga} '{player}'라고 했고, 나는 '{line}'라고 답했다.")
        s.log.append({"npc": npc, "action": reply.action, "thought": reply.thought, "line": line})

        mind_rows = list(t["mind"]["panel"])
        for g in psych.panel_gauges(s, npc):
            if g["k"] == "체면":
                g["d"] = face_delta
            mind_rows.insert(0, g)

        panel = {"npc": ch["name"], "emotion": emotion, "action": ACTION_LABEL[reply.action],
                 "trust": ns.trust, "trust_delta": td, "suspicion": ns.suspicion, "suspicion_delta": sd,
                 "memories_used": len(t.get("memories", [])), "retries": 0 if llm_failed else max(0, t.get("attempts", 1) - 1),
                 "engine": getattr(self.llm, "name", "?") + (" → 대본 (API 오류)" if llm_failed else ""),
                 "mind": mind_rows}
        return {"result": {"line": line, "emotion": emotion, "panel": panel,
                           "new_testimonies": new_testimonies, "contradiction": contradiction}}

    # ------------------------------------------------------------------ entry
    def run(self, state: GameState, npc: str, player_text: str = "", topic: str | None = None,
            present: dict | None = None, share: dict | None = None, nearby: list[str] | None = None,
            room: str | None = None) -> dict:
        if present and present.get("lie_id") and topic is None:
            lie = self.content.lie(npc, present["lie_id"])
            topic = lie["topic"] if lie else None
        out = self.graph.invoke({"state": state, "npc": npc, "player_text": player_text, "topic": topic, "present": present,
                                 "share": share, "nearby": nearby or [], "room": room, "attempts": 0, "errors": []})
        return out["result"]
