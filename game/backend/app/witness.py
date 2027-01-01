"""「기억을 잃은 목격자」: 떠오르는 말을 치면 기억이 돌아온다. 진실과 대본은 content/witness/ 에 사람이 써 둔 것이다.

벡터DB가 하는 일
- 내 기억 (컬렉션 w_me): 기억마다 떠올리는 말 여러 개를 넣어 두고, 친 말과 뜻이 가장 가까운 기억을 찾는다.
  글자가 겹치면 더 쳐준다. 아직 때가 아닌 기억이 가장 가까우면 '손이 안 닿는다'고만 알려 준다.
- 인물의 기억 (mem_<id>): 상장 전야와 같은 NPC Agent 가 쓴다 (app/npc_agent.py).

화제 단추와 정해진 증거는 대본으로, 직접 친 말과 나머지 증거는 AI 가 답한다. 단서는 전부 대본에서 나오므로 AI 가 없어도 끝까지 간다.
직접 친 말로도 거짓말이 깨진다: 가진 증거의 내용을 말로 대거나(present 의 say), 남에게 들은 말을 옮기면(cites) 증거를 내민 것과 같다.
범인을 짚을 때는 '거기 있었다'와 '왜 숨겼나'를 따로 증명한다 (final.json 의 grounds). 누구를 짚든 똑같이 묻는다.
상태는 GameState 를 같이 쓴다: clues = 증거와 되찾은 기억(M1~M8), flags = 장(ch1~ch4), 들은 화제, 결말.
"""
import re
import threading
import uuid
from dataclasses import replace
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from . import closing, days, detective, dig, lives, lookback, moves, weave
from .content import Content
from .lang import BASE, PerLang, again, fill, packed, tr
from .hear import fits
from .llm import Health
from .suspect import says
from .memory import Memory, cosine, grams, tag
from .npc_agent import Player
from .rules import add_clue
from .state import GameState, NpcState, Store, Testimony
from .witness_minds import Friend, FriendAgent

WORD_MODEL = "minishlab/potion-multilingual-128M"   # 짧은 한국어 낱말에 강한 모델. 상장 전야의 모델은 'ㅋㅋㅋ'도 '놓쳤다'와 0.96 이라고 한다
HIT, NEAR = 0.52, 0.4             # 떠올랐다 / 흐릿하다 (0~1)
SAME_TOPIC = 0.6                  # 직접 친 말이 화제와 이만큼 가까우면 대본으로 답한다
MEMORY_IDS = ("M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8")
PLAYER = Player("witness")
# 4장에서 지금 마음에 걸리는 것. 안 끝난 첫 줄이 나온다 (글은 server.json 의 lead.4.<무엇>). 1~3장은 must.json: 장마다 늘 같은 한 줄이고, 남은 것은 힌트로만 나간다
LEADS = {4: ("FIGHT", "NWA", "M6", "M7", "BRUISE", "bare", "M8", "RESTORE", "FOOT", "end")}


def _read(name: str, lang: str = BASE):
    return fill(f"witness/{name}", lang)


# 기억 속 옥상의 자리와, 그 자리를 밝히는 기억 (frontend/js/witness/roof.js 의 SPOTS 와 같다)
ROOF = {"rail": "M1", "puddle": "M1", "quarrel": "M2", "laundry": "M2", "button": "M5", "edge": "M3", "below": "M6", "lay": "M7", "door": "M8"}


class Sid(BaseModel):
    sid: str


class LookReq(Sid):
    spot: str
    fit: bool = False       # 화면에서 직접 대 보고 맞춘 뒤 (js/witness/match.js)


class TalkReq(Sid):
    npc: str
    topic: str | None = None
    text: str | None = None
    present: str | None = None
    reply: int | None = None          # 이어지는 대화(weave.py)에서 고른 내 말. topic 과 같이 온다
    odd: str | None = None            # 이상하게 들린 말을 더 묻는 중이면 그 말 (odd.json). text 와 같이 온다


class MoveReq(Sid):
    npc: str
    near: list[str] = []


class RecallReq(Sid):
    text: str
    proof: str | None = None          # 기억이 되물었을 때 수첩에서 고른 것
    piece: str | None = None          # 어느 조각을 보고 떠올렸나 (pieces.json)


class FinishReq(Sid):
    answers: dict[str, str] = {}
    culprit: str | None = None
    proof: str | None = None          # 그 사람이 거기 있었다
    motive: str | None = None         # 왜 숨겼나
    confess: bool = False


class NextReq(Sid):
    n: int                            # 화면이 지금 있다고 아는 장. 끊겼다가 두 번 온 부름으로 두 장 가지 않게


class SettleReq(Sid):
    how: Literal["stand", "fix", "silent"]


# 아니라는 말. "안 밟았다"가 "밟았다"로 통하지 않게, 쓴 말을 토막 내고 토막마다 아니라는 말인지 본다
NOT_KO = re.compile(r"(?:^|\s)(?:안|못)\s*(?=밟|놓|놨|밀|잡|붙|떨|싸|다[퉜투]|때|만[났나]|웃|보[냈내]|쓰|썼|했|하|눌|소리|울|그랬|넘|봤)|지\s*(?:는|도|를)?\s*(?:않|못|안\s*았)|(?:^|\s)없|아니(?!면)|아닌(?!가)|아닙")
CUT_KO = re.compile(r"[,.!…]+|(?<=으려고)\s|(?<=[않았었였]고)\s|(?<=[지]만)\s|(?<=[는은]데)\s|(?<=니라)\s|(?<=아니고)\s")
NOT_EN = re.compile(r"\b(?:not|never|no|nobody|nothing|without|cannot)\b|n['’]?t\b", re.I)
CUT_EN = re.compile(r"[,.!;…]+|\b(?:but|and|because|so)\b", re.I)


def denied(text: str, lang: str) -> bool:
    return not text.rstrip().endswith("?") and bool((NOT_KO if packed(lang) else NOT_EN).search(text))


class WitnessMemory(Memory):
    """상장 전야와 같은 DB, 다른 서랍. 임베딩 모델은 짧은 낱말에 강한 것으로 따로 쓴다."""

    guests = ()

    def __init__(self, base: Memory, content: Content, mine: dict, scraps: list, embedder):
        self.content, self.embedder, self.client = content, embedder, base.client
        self.cues = [(k, c) for k, m in mine.items() for c in m["cues"]] + [(s["id"], c) for s in scraps for c in s["cues"]]
        self.faint = {(k, c) for k, m in mine.items() for c in m.get("faint", {}).get("cues", [])}      # 이름이나 물건. 이것만으로는 안 열린다
        self._seed_people()                  # 상장 전야의 순자와 서랍이 섞이지 않게 이름 앞에 w_ 를 붙인다 (_col)
        self.shelf = "w_me" + tag(content.lang)
        if self.shelf in [c.name for c in self.client.list_collections()]:
            self.client.delete_collection(self.shelf)
        self.client.get_or_create_collection(self.shelf, metadata={"hnsw:space": "cosine"}, embedding_function=None).add(
            ids=[str(i) for i in range(len(self.cues))], documents=[c for _, c in self.cues],
            embeddings=self.embedder.embed([c for _, c in self.cues]), metadatas=[{"mem": k} for k, _ in self.cues])

    def _col(self, name: str):
        return super()._col(f"w_{name}")

    def parts(self, text: str) -> list[tuple[str, bool]]:
        """쓴 말을 [(토막, 아니라는 말인지)] 로. 아니라는 말이 없으면 통째로 본다"""
        lang = self.content.lang
        if not denied(text, lang):
            return [(text, False)]
        rows = [t.strip() for t in (CUT_KO if packed(lang) else CUT_EN).split(text) if t.strip()]
        return [(t, denied(t, lang)) for t in rows] or [(text, True)]

    def feel(self, text: str) -> list[tuple[str, float]]:
        """친 말과 가까운 기억들 [(id, 0~1)], 가까운 순. 뜻(벡터)과 글자가 겹치는 정도 중 큰 쪽을 쓴다. 아니라고 한 말은 아니라는 말끼리만 견준다."""
        return [(k, v) for k, v, _ in self.felt(text)]

    def felt(self, text: str) -> list[tuple[str, float, float]]:
        """feel 에, 이름이나 물건을 뺀 말과는 얼마나 가까운지를 더한 것 [(id, 0~1, 0~1)]"""
        col = self.client.get_collection(self.shelf, embedding_function=None)
        parts = self.parts(text)
        res = col.query(query_embeddings=self.embedder.embed([t for t, _ in parts]), n_results=len(self.cues))
        best: dict[str, list[float]] = {}
        for i, (part, no) in enumerate(parts):
            for doc, meta, dist in zip(res["documents"][i], res["metadatas"][i], res["distances"][i]):
                v = max(self.alike(part, doc), 1.0 - dist) * (1.0 if no == denied(doc, self.content.lang) else 0.5)
                row = best.setdefault(meta["mem"], [0.0, 0.0])
                row[0] = max(row[0], v)
                if (meta["mem"], doc) not in self.faint:
                    row[1] = max(row[1], v)
        return sorted(((k, round(min(1.0, v), 3), round(min(1.0, told), 3)) for k, (v, told) in best.items()), key=lambda r: -r[1])

    def alike(self, text: str, doc: str) -> float:
        return (self._same_letters if packed(self.content.lang) else self._same_words)(text, doc)

    def closest(self, text: str, rows: list[str]) -> list[float]:
        """text 가 rows 의 말과 저마다 얼마나 가까운지"""
        me, *them = self.embedder.embed([text, *rows])
        no = denied(text, self.content.lang)
        return [max(self.alike(text, t), cosine(me, v)) * (1.0 if no == denied(t, self.content.lang) else 0.5) for t, v in zip(rows, them)]

    def _same_letters(self, text: str, doc: str) -> float:
        flat, cue = text.replace(" ", ""), doc.replace(" ", "")
        if cue == flat:
            return 1.0
        if len(cue) >= 2 and cue in flat:
            return 0.7 + 0.25 * len(cue) / len(flat)
        if len(cue) == 1 and any(w[:1] == cue and len(w) <= 2 for w in text.split()):
            return 0.8                        # '비가', '손이' 처럼 조사만 붙은 한 글자
        a, b = grams(text, "ko"), grams(doc, "ko")
        return 0.55 * len(a & b) / max(1, len(b))

    def _same_words(self, text: str, doc: str) -> float:
        """영어처럼 낱말로 나뉘는 말. 끝소리(-ing, -s)와 the, my 같은 말은 빼고 견준다"""
        def plain(t):
            return " ".join(re.findall(r"[^\W_]+", t.lower().replace("’", "").replace("'", "")))
        flat, cue = plain(text), plain(doc)
        a, b = grams(text, self.content.lang), grams(doc, self.content.lang)
        if flat == cue or (a and a == b):
            return 1.0
        if f" {cue} " in f" {flat} ":
            return 0.7 + 0.25 * len(cue) / len(flat)
        if len(b) == 1 and b <= a and len(a) <= 2:
            return 0.8                        # 'the rain fell' 처럼 한 낱말에 말이 조금 붙은 것
        return 0.55 * len(a & b) / max(1, len(b))


class Witness:
    def __init__(self, store: Store, base: Memory, llm, embedder=None, health=None, lang: str = BASE, trace=None):
        self.cast, self.clues, self.mine = weave.graft(_read("cast", lang), "witness/talks", lang), _read("clues", lang), _read("memories", lang)
        self.scraps, self.spots, self.scenes, self.final = (_read(n, lang) for n in ("scraps", "spots", "scenes", "final"))
        self.pieces = _read("pieces", lang)                        # 떠올리기에 떠 있는 조각: 내가 들은 말과 본 물건에서 기억을 더듬는다
        self.odd = _read("odd", lang)                              # 이상하게 들리는 말. 거짓말도 있고 진짜도 있어서, 떴다고 거짓말은 아니다
        self.rookie = _read("rookie", lang)                        # 문 앞을 지키는 신입 형사 맹기우. 웃기기만 한다. 4장에 처음 만났을 때만, 밤에 누가 들어왔는지 말해 준다
        self.must = _read("must", lang)                            # 장마다 꼭 할 것
        self.eve = _read("close", lang)                            # 2장과 3장 사이의 하루 마감과, 결말 뒤의 되돌아보기 (대본/목격자_하루마감과_되돌아보기.md)
        both = self.clues | {k: {"name": tr("w.memory", lang, name=m["name"]), "text": m["text"]} for k, m in self.mine.items()}
        self.content = Content(characters=self.cast, clues=both, objects={}, docs=[], scenes=self.scenes, lang=lang)
        self.memory = WitnessMemory(base, self.content, self.mine, self.scraps, embedder or base.embedder)
        self.store, self.case = store, _read("detective", lang)
        health = health or Health(llm)
        self.tools = hasattr(llm, "investigate")                   # 도구를 쓸 줄 아는 AI 면 네 사람이 스스로 찾아서 답한다 (app/witness_minds.py)
        self.agent = FriendAgent(self.content, self.memory, llm, PLAYER, health, desk=Friend if self.tools else None, trace=trace)
        self.det = detective.Detective(self, llm, health)          # 혼자 나를 수사하는 형사

    # ------------------------------------------------------------------ 규칙
    def new(self) -> GameState:
        npc = {k: NpcState(trust=c["init"]["trust"], suspicion=c["init"]["suspicion"]) for k, c in self.cast.items()}
        s = GameState(sid=uuid.uuid4().hex[:12], phase="day", npc=npc, flags={"case": "witness", "chapter": 1, "ch1": True, "heard": {}, "stats": {}})
        lives.morning(s)
        return s

    def _wrong(self, s: GameState) -> None:
        """기억의 물음이나 마지막 진술에서 틀렸다"""
        self._count(s, "wrong")
        lives.lose(s)

    @staticmethod
    def _count(s: GameState, what: str) -> None:
        """플레이 기록: 직접 물은 말, 보여 준 증거, 깬 거짓말, 빗나간 추리. 끝 화면과 시험 플레이 비교에 쓴다"""
        st = s.flags.setdefault("stats", {})
        st[what] = st.get(what, 0) + 1

    def _past(self, s: GameState, key: str) -> bool:
        """그 거짓말이 깨졌거나, 그 단서를 얻었나"""
        return any(key in n.contradicted for n in s.npc.values()) or self.has(s, key)

    @staticmethod
    def has(s: GameState, key: str) -> bool:
        if key.startswith("flag:"):                       # 이어지는 대화가 켠 깃발
            return bool(s.flags.get(key[5:]))
        if key.startswith("said:"):                       # 누구에게 무엇을 물어 들었다 (said:mansu.rail)
            who, topic = key[5:].split(".")
            return topic in s.flags["heard"].get(who, [])
        if key == "bare":                                 # 손등의 멍이 그대로 보인다: 파스를 떼었거나 붙은 적이 없다
            return "PATCH" not in s.clues or bool(s.flags.get("peeled"))
        return bool(s.flags.get(key)) if key.startswith("ch") else key in s.clues

    def topics(self, s: GameState, npc: str, past: bool = False) -> list[dict]:
        """고를 수 있는 화제. 지난날 들은 얘기는 뺀다. 그새 거짓말이 깨져 대답이 달라졌으면 남긴다. past: 뺀 것까지 다"""
        heard = s.flags["heard"].get(npc, [])
        return [{"id": t["id"], "label": t["label"], "heard": t["id"] in heard, "new": bool(t.get("when")) and t["id"] not in heard}
                for t in self.cast[npc]["topics"] if all(self._past(s, k) for k in t.get("when", []))
                and (past or t["id"] not in s.flags.get("bygone", {}).get("heard", {}).get(npc, []) or "then" in t and self._past(s, t["then"]["after"]))]

    def calls(self, s: GameState, npc: str) -> bool:
        """머리 위에 말풍선을 띄울 사람인가: 아직 안 누른 물음이 남았다. 무엇인지는 안 알려 준다"""
        return any(not t["heard"] for t in self.topics(s, npc)) or npc == "det" and self.ready(s)

    def ready(self, s: GameState) -> bool:
        """마지막 진술을 할 수 있나"""
        return "M8" in s.clues

    def _holds(self, s: GameState):
        """이어지는 대화의 조건: 여기서는 가지고 있어야 하는 것의 목록 (["ch2", "M1"])"""
        return lambda when: all(self._past(s, k) for k in when or [])

    def _musing(self, s: GameState, npc: str, knew: set) -> str | None:
        """방금 처음 들은 화제를 듣고 드는 내 생각"""
        new = set(s.flags["heard"].get(npc, [])) - knew
        return next((t["mine"] for t in self.cast[npc]["topics"] if "mine" in t and t["id"] in new and not ("then" in t and self._past(s, t["then"]["after"]))), None)

    def trade(self, s: GameState, npc: str, topic: str, woven, reply: int | None) -> dict:
        """고른 화제를 주고받는 말로 (weave.py). {"told": true} 자리에서 원래 하던 대답을 그대로 한다"""
        got, knew = {"contradiction": False, "clue": None, "panel": None}, set(s.flags["heard"].get(npc, []))

        def do(_):
            out = self._answer(s, npc, topic, None, None, None)
            got.update({k: out[k] for k in got})
            return [{"who": npc, "text": l["text"], "face": l["face"]} for l in out["lines"]]
        rows, ask = woven.step(reply, do)
        if ask is None and topic not in (heard := s.flags["heard"].setdefault(npc, [])):
            heard.append(topic)
        if mine := self._musing(s, npc, knew):
            got["mine"] = mine
        return {"lines": [], "weave": rows, "ask": ask, **got}

    def ask(self, s: GameState, npc: str, topic: str) -> dict:
        """고른 화제: 내가 묻고 이 사람이 대답한다"""
        mine = weave.asked("witness/asks", s, npc, [topic], self._holds(s), topic in s.flags["heard"].get(npc, []))
        lead = [] if topic in s.flags["heard"].get(npc, []) else weave.recall("witness/asks", s, npc, topic, self._holds(s))
        out = self.talk(s, npc, topic, None, None)
        if mine:
            s.npc[npc].history[-2]["text"] = mine[0]
        return out | {"lines": [], "weave": lead + weave.between(mine, [{"who": npc, **l} for l in out["lines"]])}

    def present_here(self, s: GameState) -> list[str]:
        return ["det", "sunja"] if s.flags["chapter"] == 1 else list(self.cast)

    def _here(self, s: GameState) -> dict | None:
        """이 장에서 꼭 할 것이 적힌 자리. 4장은 형사에게 말하면 끝나므로 없다"""
        return self.must.get(str(s.flags["chapter"]))

    def lead(self, s: GameState) -> str:
        if here := self._here(s):
            return here["lead"]
        return next((tr(f"lead.{s.flags['chapter']}.{key}") for key in LEADS[s.flags["chapter"]] if not self.has(s, key)), "")

    def left(self, s: GameState) -> list[dict]:
        """이 장에서 꼭 할 것 가운데 남은 것. 「눈을 감는다」는 늘 누를 수 있고, 남았으면 막는다"""
        return days.left((self._here(s) or {}).get("must", []), s)

    def hint(self, s: GameState) -> str:
        """「힌트를 본다」를 눌렀다. 지금 할 것 하나만. 꼭 할 것이 적혀 있지 않은 마지막 날은 안내(lead)와 같은 차례를 따른다"""
        if self._here(s):
            return next((m["hint"] for m in self.left(s)), tr("hint.done"))
        return next((tr(f"hint.{s.flags['chapter']}.{k}") for k in LEADS[s.flags["chapter"]] if not self.has(s, k)), "")

    def enough(self, s: GameState) -> str:
        """이 장에서 얼마나 했나 (상장 전야는 main.py 의 enough). '' 꼭 할 것이 남았다 · 'ready' 꼭 할 것은 다 했다 · 'all' 물을 것과 얻을 것까지 다 했다.
        4장에는 없다: 마지막 진술은 내가 형사에게 말을 걸어서 한다. 무엇이 남았는지는 화면에 안 보낸다"""
        if not self._here(s) or self.left(s):
            return ""
        more = (any(not t["heard"] for n in self.present_here(s) for t in self.topics(s, n))
                or any("clue" in o and s.flags["chapter"] >= o.get("from", 1) and o["clue"] not in s.clues for o in self.spots.values())
                or any(k not in s.clues and all(self.has(s, x) for x in m["need"]) for k, m in self.mine.items())
                or any(l["id"] not in s.npc[n].contradicted and set(l["contradicted_by"]) & set(s.clues) for n in self.present_here(s) for l in self.cast[n]["lies"])      # 깰 수 있는 거짓말
                or self._scene_due(s))
        return "ready" if more else "all"

    def advance(self, s: GameState) -> dict:
        """다음 장으로"""
        n = s.flags["chapter"]
        s.flags["chapter"] = n + 1
        days.bygone(s)
        s.flags[f"ch{n + 1}"] = True
        if n + 1 == 2:
            add_clue(s, "PATCH")                         # 눈을 감은 사이에 누가 붙여 놓았다
        if n + 1 == 3:
            for c in ("BUTTON", "MSG", "GATE"):
                add_clue(s, c)
        lives.morning(s, self.store.casefile(s.sid))
        return {"type": "chapter", "n": n + 1}

    def public(self, s: GameState) -> dict:
        def row(c):
            if c in self.mine:
                m = self.mine[c]
                return {"id": c, "kind": "memory", "name": m["name"], "text": m["text"], "art": m["art"], "order": m["order"], "lines": m["lines"]}
            return {"id": c, "kind": "clue", **self.clues[c]}
        case = self.det.public(s)
        return {"sid": s.sid, "case": "witness", "detective": case, "rookie": self._scene_due(s) is not None, "folk": {"rookie": {"name": self.rookie["name"], "role": self.rookie["role"], "met": self.rookie_met(s)}}, "chapter": s.flags["chapter"], "clues": [row(c) for c in s.clues], "memories_total": len(self.mine),
                "testimonies": [t.model_dump() | {"text": again(t.text)} for t in s.testimonies], "lead": self.lead(s), "pieces": self.bits(s), "roof": s.flags.get("roof", []), "lives": s.lives, "leave": self._here(s) is not None, "enough": self.enough(s), "final": self.ready(s), "ending": s.flags.get("ending"),
                "stated": bool(s.flags.get("stated")), "stats": {**s.flags.get("stats", {}), "lies": sum(len(c["lies"]) for c in self.cast.values())},
                "people": {k: {"name": c["name"], "role": c["role"], "here": k in self.present_here(s), "call": self.calls(s, k), "met": bool(s.flags["heard"].get(k)), "topics": self.topics(s, k),
                               "greeting": self.case["again"][case["stance"]] if k == "det" and case["runs"] else c["again"] if s.flags["heard"].get(k) else c["scripted"]["greeting"],
                               "contradicted": s.npc[k].contradicted} for k, c in self.cast.items()}}

    # ------------------------------------------------------------------ 하는 일
    def look(self, s: GameState, spot: str, fit: bool = False) -> dict:
        o = self.spots[spot]
        ch = s.flags["chapter"]
        clue = o.get("clue") if ch >= o.get("from", 1) else None
        if clue and clue not in s.clues and "before" in o and not fit:      # 보기만 해서는 단서가 안 된다. 멍을 대 봐야 안다
            return {"name": o["name"], "lines": o["before"], "clue": None, "aside": [], "match": "BRUISE" in s.clues and self.has(s, "bare")}
        lines = o["found"] if clue and "found" in o else o["late"] if ch == 4 and "late" in o else o["lines"]
        if "peel" in o and "PATCH" in s.clues:              # 파스는 4장에서, 누가 왜 붙였는지가 궁금해진 다음에 뗀다
            lines = o["peeled"] if s.flags.get("peeled") else o["peel"] if ch == 4 else o["patched"]
            if ch == 4:
                s.flags["peeled"] = True
        new = add_clue(s, clue)
        return {"name": o["name"], "lines": lines, "clue": {"id": clue, **self.clues[clue]} if new else None, "aside": self._aside(s, spot, new)}

    # ------------------------------------------------------------------ 맹기우 (대본/목격자_맹기우.md 6장)
    def _maeng(self, rows: list[dict]) -> list[dict]:
        return [{**r, "who": self.rookie["me"] if "me" in r else self.rookie["name"] if "face" in r else ""} | ({"id": "rookie"} if "face" in r else {}) for r in rows]

    def _scene_due(self, s: GameState) -> str | None:
        """처음 복도로 나갔을 때 한 번 나올 장면"""
        name = {2: "meet", 4: "hall4"}.get(s.flags["chapter"])
        return name if name and name not in s.flags.get("rookie", []) else None

    def corridor(self, s: GameState) -> list[dict]:
        name = self._scene_due(s)
        if not name:
            return []
        s.flags.setdefault("rookie", []).append(name)
        s.flags["hush"] = True
        if name == "hall4":
            s.flags["guard"] = True                      # 밤에 누가 다녀갔는지 맹기우에게 들었다
        return self._maeng(self.rookie["scenes"][name])

    def chat(self, s: GameState) -> list[dict]:
        """맹기우에게 말을 걸었다. 이 장에 적힌 것을 차례로 하나씩, 다 들었으면 마지막 것만 되풀이한다"""
        if not self.rookie_met(s):
            return []
        rows = [r for r in self.rookie["chat"] if s.flags["chapter"] in r["ch"]]
        said = s.flags.setdefault("rookie_chat", [])
        row = next((r for r in rows if r["id"] not in said), rows[-1])
        if row["id"] not in said:
            said.append(row["id"])
        return self._maeng(row["lines"])

    def rooftop(self, s: GameState, spot: str) -> None:
        """기억 속 옥상에서 한 자리를 살펴봤다. 본 것이 수첩에 적힌다. 단서가 아니고, 안 봐도 끝까지 간다"""
        if ROOF.get(spot) not in s.clues:
            raise HTTPException(404, tr("err.no_thing"))
        if spot not in (seen := s.flags.setdefault("roof", [])):
            seen.append(spot)

    def rookie_met(self, s: GameState) -> bool:
        return "meet" in s.flags.get("rookie", [])

    def _aside(self, s: GameState, spot: str, new: bool) -> list[dict]:
        """물건을 본 뒤에 붙는 한마디. 같은 말은 한 번만. 그가 말했거나 기억이 떠오른 다음 물건 하나와, 단서를 얻은 순간에는 조용하다"""
        said = s.flags.get("rookie", [])
        if s.flags.pop("hush", False) or new or not said:
            return []
        row = next((r for r in self.rookie["say"] if r["spot"] == spot and s.flags["chapter"] in r["ch"] and r["id"] not in said and r.get("after") in (None, *said)), None)
        if not row:
            return []
        said.append(row["id"])
        s.flags["hush"] = True
        return self._maeng(row["lines"])

    def _testify(self, s: GameState, npc: str, key: str, text: str | None, lie: str | None = None) -> None:
        tid = f"w_{npc}_{key}"
        if text and not any(t.id == tid or lie and t.lie_id == lie for t in s.testimonies):
            s.testimonies.append(Testimony(id=tid, npc=npc, text=text, lie_id=lie))

    def sounds_odd(self, s: GameState, npc: str, lines: list[dict]) -> dict | None:
        """방금 한 말에 이상하게 들리는 데가 있나. 무엇이 이상한지는 안 알려 준다. 파고들어 들은 말은 다시 안 뜨고, 넘긴 말은 한 번 더 뜬다"""
        seen = s.flags.setdefault("odd", {})
        if s.flags.pop("odd_rest", None):                      # 방금 떴으면 바로 다음 대답에는 안 뜬다. 같은 질문을 돌아가며 할 때마다 뜨면 뻔해진다
            return None
        for o in self.odd.get(npc, []):
            said = next((l["text"] for l in lines if re.search(o["key"], l["text"], re.I)), None)
            if said and seen.get(o["id"], 0) < 2 and o.get("lie") not in s.npc[npc].contradicted:
                seen[o["id"]] = seen.get(o["id"], 0) + 1
                s.flags["odd_rest"] = True
                return {"id": o["id"], "text": said}           # text: 묻는 동안 화면에 남겨 둘 그 말
        return None

    def _odd(self, s: GameState, npc: str, odd: str | None) -> dict | None:
        return next((o for o in self.odd.get(npc, []) if o["id"] == odd and s.flags.get("odd", {}).get(odd)), None)

    def _dug(self, s: GameState, npc: str, o: dict, text: str) -> dict:
        """이상한 데를 제대로 짚었다. 정해 둔 말이 조금 더 새어 나온다"""
        s.flags["odd"][o["id"]] = 9
        self._testify(s, npc, f"odd_{o['id']}", o["testimony"])
        s.npc[npc].history += [{"who": PLAYER.me, "text": text}, {"who": self.cast[npc]["name"], "text": " ".join(t for _, t in o["lines"])}]
        s.npc[npc].history[:] = s.npc[npc].history[-12:]
        return {"contradiction": False, "clue": None, "panel": None, "hit": True, "lines": [{"face": f, "text": t} for f, t in o["lines"]]}

    def talk(self, s: GameState, npc: str, topic: str | None, text: str | None, present: str | None, odd: str | None = None) -> dict:
        """한 마디. 직접 한 말과 보여 준 것은 적어 둔다 (형사가 나중에 되짚는다). 형사가 따져 물은 뒤라면 그 대답이기도 하다"""
        asked, had, knew = npc == "det" and not topic and self.det.file(s.sid)["ask"], len(s.testimonies), set(s.flags["heard"].get(npc, []))
        out = self._answer(s, npc, topic, text, present, asked, self._odd(s, npc, odd) if text and not topic and not present else None)
        out["noted"] = [t.id for t in s.testimonies[had:]]
        if mine := self._musing(s, npc, knew):
            out["mine"] = mine
        if not topic and not out.get("failed"):
            detective.hear(s, npc, text, present)
            if npc == "det" and present:
                self.det.weigh(s, present)
            if asked:
                self.det.settle(s, "told")
        return out

    def _answer(self, s: GameState, npc: str, topic: str | None, text: str | None, present: str | None, asked, odd: dict | None = None) -> dict:
        ch = self.cast[npc]
        out = {"contradiction": False, "clue": None, "panel": None}
        script = None
        if text and not topic and not present:
            self._count(s, "asked")
            script = self._cited(s, npc, text)
            if not script and not (present := self._spoken(s, npc, text)) and not asked:
                if odd and not self.agent.health.on and re.search(odd["say"], text, re.I):      # AI 가 켜져 있으면 짚었는지는 AI 가 본다
                    return self._dug(s, npc, odd, text)
                topic = None if odd else self._same_topic(s, npc, text)
        elif present:
            self._count(s, "shown")
        if present:
            script = ch["present"].get(present)
            shown = s.flags.setdefault("showed", {}).setdefault(npc, [])
            if present in shown and self.agent.health.on and script and script.get("breaks") in (None, *s.npc[npc].contradicted):
                script = None                              # 같은 것을 또 내밀면 같은 말을 되풀이하지 않고 AI 가 이어서 답한다
            elif present not in shown:
                shown.append(present)
        if script and (lie := script.get("breaks")) and lie not in s.npc[npc].contradicted:
            s.npc[npc].contradicted.append(lie)
            s.npc[npc].psych["press"] = 0
            self._count(s, "broke")
            out["contradiction"] = True
        if topic:
            script = next(t for t in ch["topics"] if t["id"] == topic)
            heard = s.flags["heard"].setdefault(npc, [])
            if (then := script.get("then")) and self._past(s, then["after"]):
                script = {"label": script["label"], "lines": then["lines"]}       # 들통난 뒤에는 옛말을 다시 하지 않는다
            elif topic in heard and "re" in script:
                script = {"label": script["label"], "lines": script["re"]}        # 또 물으면 짧게
            if topic not in heard:
                heard.append(topic)
            if script.get("note"):
                days.note(s, script["note"], npc)
        if script:
            out["lines"] = [{"face": f, "text": t} for f, t in script["lines"]]
            self._testify(s, npc, topic or f"p_{present or 'said'}", script.get("testimony"), script.get("lie"))
            if add_clue(s, script.get("clue")):
                out["clue"] = {"id": script["clue"], **self.clues[script["clue"]]}
            s.npc[npc].history += [{"who": PLAYER.me, "text": text or (tr("w.showed", name=self.content.clues[present]["name"]) if present else tr("w.asked", label=script["label"]))},
                                   {"who": ch["name"], "text": " ".join(t for _, t in script["lines"])}]
            s.npc[npc].history[:] = s.npc[npc].history[-12:]
            return out
        if asked and not self.agent.health.on:             # AI 가 없으면 따져 물은 데 대한 대답을 적어 두기만 한다
            return out | {"lines": [{"face": 0, "text": self.case["reply"]["told"]}]}
        agentic = self.tools and self.agent.health.on and npc != "det"
        rows, tales = self.knows(s, npc, search=agentic)
        extra, think = rows, None
        if npc == "det":
            s.npc["det"].trust = self.det.file(s.sid)["belief"]
            extra += self.det.mind(s)
            if self.agent.health.on:                       # 바로 답하지 않고, 도구로 확인하고 나서 답한다
                think = self.det.talk(s, text, present)
                extra += think.brief()
        also = self.unsaid(s, npc) if text and self.agent.health.on and not asked else []
        if odd and self.agent.health.on:
            extra.append(tr("w.odd", id=odd["id"], about=odd["about"], me=PLAYER.me, me_ga=PLAYER.me_ga))
            also = [*also, odd["id"]]
            if think:
                think.odd = {odd["id"]}
        r = self.agent.run(s, npc, player_text=text or "", present={"clue": present, "lie_id": None} if present else None, extra=extra, think=think, blank=bool(text) and not self.agent.health.on, also=also, tales=tales)
        if r.get("failed"):
            return out | {"failed": True, "lines": []}
        if odd and odd["id"] in r.get("told", []):         # 제대로 짚었다. AI 의 답은 없던 말로 하고 정해 둔 말이 나온다
            del s.npc[npc].history[-2:]
            return self._dug(s, npc, odd, text)
        told = {*r.get("told", []), *(t["id"] for t in ch["topics"] if t["id"] in also and "leak" in t and re.search(t["leak"], r["line"]))}      # leak: AI 가 이 말을 해 버렸으면 그 화제를 들은 것이다
        for t in (t for t in ch["topics"] if t["id"] in told):      # 직접 친 말로 화제를 물었다
            if "mark" in t and not re.search(t["mark"], r["line"], re.I):      # 들려줬다면서 그 얘기를 안 했다. 안 들은 것으로 두어 나중에 물을 수 있다
                continue
            if t.get("clue") and t["clue"] not in s.clues:       # 증거가 걸린 얘기는 대본이 한다. AI 의 답은 없던 말로 한다
                del s.npc[npc].history[-2:]
                return self._answer(s, npc, t["id"], text, None, None)
            s.flags["heard"].setdefault(npc, []).append(t["id"])
            if t.get("note"):
                days.note(s, t["note"], npc)
            if not ("then" in t and self._past(s, t["then"]["after"])):
                self._testify(s, npc, t["id"], t.get("testimony"), t.get("lie"))
        for h in ch.get("hidden", []):                     # 잘 물어서 나온 얘기. 안 들어도 끝까지 간다
            if re.search(h["key"], r["line"], re.I):
                self._testify(s, npc, h["id"], h["testimony"])
        if think:
            think.keep(r["line"])
            out["steps"] = think.steps
        elif r.get("steps"):
            out["steps"] = r["steps"]
        face = {"normal": 0, "nervous": 1, "sad": 2}.get(r["emotion"], 3)
        if text and re.search(r"보여|꺼내|내놔|show|hand (it|that)|let me see", text, re.I) and says("stowed", r["line"]):      # 보여 달라는 것을 치워 버렸다. 더 묻지 않기로 한다
            out["mine"] = tr("w.put_away")
        return out | {"lines": [{"face": face, "text": r["line"]}], "panel": r["panel"]}

    def _spoken(self, s: GameState, npc: str, text: str) -> str | None:
        """가진 증거의 내용을 말로 댔으면 그 증거. 아직 안 깨진 거짓말에만 통한다. 없는 증거를 넘겨짚는 건 AI 가 받아넘긴다"""
        for clue, p in self.cast[npc]["present"].items():
            if p.get("say") and clue in s.clues and p.get("breaks") not in s.npc[npc].contradicted \
                    and re.search(p["say"], text, re.I) and not (p.get("not") and re.search(p["not"], text, re.I)):
                return clue
        return None

    def _cited(self, s: GameState, npc: str, text: str) -> dict | None:
        """다른 사람에게 들은 말을 옮겼나"""
        return next((c for c in self.cast[npc].get("cites", []) if c["breaks"] not in s.npc[npc].contradicted
                     and self._past(s, c["after"]) and re.search(c["say"], text, re.I)), None)

    def unsaid(self, s: GameState, npc: str) -> list[str]:
        """지금 물을 수 있는데 아직 안 들은 화제"""
        return [t["id"] for t in self.topics(s, npc) if not t["heard"]]

    def knows(self, s: GameState, npc: str, search: bool = False) -> tuple[list[str], list[dict]]:
        """AI 가 답할 때 더 보는 것: 이럴 때 이 사람은 이렇게 받는다, 지금 물으면 들려줄 화제의 대사, 잘 물어야 나오는 얘기.
        아직 안 준 단서가 걸린 화제는 이름만 준다. 그걸 물었다고 AI 가 알려 오면 대본이 답한다 (_answer).
        (그냥 주는 글, 도구로 찾아야 나오는 얘기). search 가 아니면 다 그냥 준다"""
        ch, rows, kept, tales = self.cast[npc], [], [], []
        open_, new = {t["id"] for t in self.topics(s, npc, past=True)}, self.unsaid(s, npc)
        for t in ch["topics"]:
            if t["id"] not in open_ or not t["lines"]:
                continue
            name = f"({t['id']}) " if t["id"] in new else ""
            if not t.get("clue") or t["clue"] in s.clues:
                then = t.get("then")
                line = f"{t['label']}: " + " ".join(x for _, x in (then if then and self._past(s, then["after"]) else t)["lines"])
                rows.append(f"- {name}{line}")
                tales.append({"id": t["id"] if name else None, "kind": "w.knows", "about": f"{t['prompt']} {line}", "text": line})
            elif name:
                kept.append(f"- {name}{t['prompt']}")
        deep = [f"- {h['text']}" for h in ch.get("hidden", []) if self._holds(s)(h["when"]) and not any(x.id == f"w_{npc}_{h['id']}" for x in s.testimonies)]
        tales += [{"id": None, "kind": "w.deep", "about": r[2:], "text": r[2:]} for r in deep]
        given = (("w.kept", kept),) if search else (("w.knows", rows), ("w.kept", kept), ("w.deep", deep))
        return [tr("npc.ways", list="\n".join(f"- {w}" for w in ch["ways"]))] + [tr(k, list="\n".join(r)) for k, r in given if r], tales if search else []

    def _same_topic(self, s: GameState, npc: str, text: str) -> str | None:
        """직접 친 말이 아직 안 들은 화제를 묻는 것이면 그 화제. 이미 들은 얘기는 AI 가 이어서 답한다"""
        fresh = {t["id"] for t in self.topics(s, npc) if not t["heard"]}
        rows = [t for t in self.cast[npc]["topics"] if t["id"] in fresh]
        if not self.agent.health.on:                       # AI 가 없으면 평소를 묻는 말에 그날 밤 얘기로 답하지 않는다
            rows = fits(text, rows)
        if not rows:
            return None
        flat = text.replace(" ", "").lower()
        for t in rows:
            if t["label"].replace(" ", "").lower() in flat or (t.get("say") and re.search(t["say"], text, re.I)):
                return t["id"]
        if self.agent.health.on:                           # 무엇을 묻는 말인지는 AI 가 안다 (knows). 글자와 뜻이 비슷한 것만으로 고르면 엉뚱한 대본이 나온다
            return None
        vecs = self.memory.embedder.embed([text] + [t["prompt"] for t in rows])
        best = max(range(len(rows)), key=lambda i: cosine(vecs[0], vecs[i + 1]))
        return rows[best]["id"] if cosine(vecs[0], vecs[best + 1]) >= SAME_TOPIC else None

    def bits(self, s: GameState) -> list[dict]:
        """지금 떠 있는 조각. 이미 기억으로 이어진 것은 뺀다. 무엇이라고 쓰면 이어지는지는 안 보낸다"""
        ok = self._holds(s)
        return [{"id": p["id"], "name": p["name"], "mull": p["mull"]}
                for p in self.pieces if ok(p["when"]) and not (p.get("until") and self.has(s, p["until"]))]

    def recall(self, s: GameState, text: str, proof: str | None = None, piece: str | None = None) -> dict:
        felt = self.memory.felt(text)
        ranked = [(k, v) for k, v, _ in felt]
        out = {"kind": "none", "lines": [], "trace": [
            {"name": self.mine[k]["name"] if k in s.clues else "???" if k in self.mine else tr("w.scrap"), "score": v} for k, v in ranked[:4]]}
        top, score = ranked[0]
        only = {k for k, v, told in felt if told < HIT or v >= 0.95 > told}      # 이름이나 물건만 걸린 기억. 무슨 일이었는지까지 말한 기억에 자리를 내준다
        if no := self._denies(s, text, piece, max((v for k, v in ranked if k not in only), default=0)):      # 그 조각에서 떠올릴 일이 아니었다. 내가 스스로 아니라고 한다
            return out | {"kind": "none", "lines": [no]}
        # 한 낱말이 여러 기억에 걸리면 (손, 떨어지다) 지금 되찾을 수 있는 것부터
        ready = [(k, v) for k, v in ranked if k in self.mine and k not in s.clues and v >= HIT and all(self.has(s, n) for n in self.mine[k]["need"])]
        ready = [(k, v) for k, v in ready if v >= score - 0.25]
        if ready:
            k = next((k for k, _ in ready if k not in only), ready[0][0])
            if (no := self.mine[k].get("not")) and re.search(no["say"], text, re.I):      # 아직 떠오를 수 없는 것까지 넘겨짚었다
                return out | {"kind": "miss", "lines": no["lines"]}
            if k in only and "faint" in self.mine[k] and not proof:      # 물건이나 느낌만 말했다. 무슨 일이었는지까지 말해야 열린다
                return out | {"kind": "near", "lines": [self.mine[k]["faint"]["line"]]}
            if why := self.mine[k].get("why"):          # 낱말만으로는 안 열린다. 왜 그런지 증거로 먼저 짚어야 한다
                if piece in why["proof"] and any(b["id"] == piece for b in self.bits(s)):      # 그 증거를 보다가 떠올렸으면 또 묻지 않는다
                    proof = proof or piece
                if not proof:
                    return out | {"kind": "ask", "lines": why["q"]}
                if proof not in why["proof"]:
                    self._wrong(s)
                    days.note(s, "show", proof, ok=False, beat="")
                    return out | {"kind": "miss", "lines": [why.get("near", {}).get(proof, tr("w.wrong"))]}
                out["because"] = why["proof"][proof]
            add_clue(s, k)
            s.flags["blank"] = 0
            s.flags["hush"] = True
            if k in ("M3", "M7"):
                days.note(s, k.lower(), text, text=text)
            lines = self.mine[k]["lines"]
            if k == "M5" and any("hold" in s.flags["heard"].get(n, []) for n in ("sera", "doyun", "mansu")):      # 들은 말이 기억에 섞인다. 수첩에 남는 글은 그대로다
                s.flags["mixed"] = True
                lines = [*lines, self.eve["mixed"]]
            return out | {"kind": "memory", "id": k, "name": self.mine[k]["name"], "art": self.mine[k]["art"], "lines": lines}
        if score >= HIT and top in self.mine:
            m = self.mine[top]
            if top in s.clues:
                return out | {"kind": "known", "id": top, "name": m["name"], "lines": [tr("w.known", name=m["name"])]}
            if (early := m.get("early")) and not self.has(s, m["need"][0]) and re.search(early["say"], text, re.I):      # 너무 일찍 맞혔다
                return out | {"kind": "locked", "lines": early["lines"]}
            lack = next((n for n in m["need"] if not self.has(s, n)), None)
            if hint := m.get("wait", {}).get(lack):       # 짚은 건 맞는데 순서가 이르다. 틀렸다고 여기지 않게 그렇다고 말해 준다
                return out | {"kind": "locked", "lines": [hint]}
            return out | {"kind": "locked", "lines": [tr("w.locked"), *([m["hint"]] if m.get("after", top) in (top, *s.clues) else [])]}      # after: 이 기억이 먼저 떠올라야 실마리도 말이 된다
        if score >= HIT:
            return out | {"kind": "scrap", "lines": [next(x["text"] for x in self.scraps if x["id"] == top)]}
        s.flags["blank"] = s.flags.get("blank", 0) + 1
        lines = [tr("w.near") if score >= NEAR else tr("w.none")]
        if s.flags["blank"] % 3 == 0 and self.lead(s):
            lines.append(self.lead(s))
        return out | {"kind": "near" if score >= NEAR else "none", "lines": lines}

    def _denies(self, s: GameState, text: str, piece: str | None, score: float) -> str | None:
        """고른 조각에서 흔히 잘못 넘겨짚는 말(no 가 붙은 ways)에 더 가까우면 그 대답. 이어지는 기억 쪽이 더 가까우면 None"""
        ok = self._holds(s)
        ways = [w for p in self.pieces if p["id"] == piece for w in p["ways"] if "no" not in w or ok(w.get("no_when"))]
        if not ways:
            return None
        v, w = max(zip(self.memory.closest(text, [w["t"] for w in ways]), ways), key=lambda x: x[0])
        return w["no"] if "no" in w and v >= max(HIT, score) else None

    def scene(self, name: str, s: GameState | None = None) -> list[dict]:
        """대본 한 장면. 형사가 나를 얼마나 믿느냐에 따라 달라지는 줄이 있다"""
        rows = self.scenes[name]
        file = s and self.det.file(s.sid)
        swap = self.case["scenes"].get(name, {}).get(detective.stance(file["belief"])) if file and file["runs"] else None
        return [r | {"text": swap["text"]} if i == swap["at"] else r for i, r in enumerate(rows)] if swap else rows

    def questions(self, s: GameState) -> list[dict]:
        """마지막 진술의 물음. 뒷받침할 기억이나 증거가 없는 대답은 아직 안 나온다. 무엇이 맞는지는 보내지 않는다"""
        return [{"id": a["id"], "q": a["q"], "options": [{"id": o["id"], "text": o["text"]} for o in a["options"] if all(k in s.clues for k in o.get("need", []))]}
                for a in self.final["ask"]]

    def finish(self, s: GameState, req: FinishReq) -> dict:
        """한 단계씩: 다섯 가지 설명 → 누구 → 거기 있었다는 증거 → 숨긴 까닭. step 은 다음에 물을 것, say 는 받아들이지 않은 까닭.
        다섯 가지를 한 번 맞게 설명하면 다시 묻지 않는다. 이름이 맞는지는 끝까지 알려 주지 않는다"""
        def end(name):
            s.flags["ending"] = name
            s.phase = "end"
            return {"ending": name}

        def weak(step, why):
            self._wrong(s)
            return {"step": step, "say": why}
        f = self.final
        if req.confess:
            days.note(s, "confess", True)
            return end("confess")
        if not s.check:                                          # 진술을 처음 시작하는 때가 대결 바로 앞이다
            lives.before(s, self.store.casefile(s.sid))
        if not s.flags.get("stated"):
            wrong = 0
            for a in f["ask"]:
                right = next(o for o in a["options"] if o.get("right"))
                if not all(k in s.clues for k in right.get("need", [])):
                    return {"step": "answers", "say": f["blank"]}
                got = next((o for o in a["options"] if o["id"] == req.answers.get(a["id"])), None)
                if got:
                    days.note(s, f"say_{a['id']}", got["id"], text=got["text"])
                wrong += got is not right
            if wrong:
                return weak("answers", f["wrong"]["one"] if wrong == 1 else f["wrong"]["many"].format(n=wrong))
            s.flags["stated"] = True
        if req.culprit is None:
            return {"step": "culprit"}
        if req.culprit not in f["suspects"]:
            raise HTTPException(400, tr("err.no_culprit"))
        if req.proof is None:                                    # 짚은 순간에만. 그 뒤의 부름에도 이름이 같이 온다
            days.note(s, "who", req.culprit, text=self.cast[req.culprit]["name"])
        for step in ("proof", "motive"):
            got = getattr(req, step)
            if got is None:
                return {"step": step, "ask": f[f"ask_{step}"]}
            if got not in s.clues or got not in f["grounds"][req.culprit][step]:
                days.note(s, "show", got, ok=False, beat="")
                return weak(step, f["weak"][step].get(got, f["weak"][step][""]))
        return end("hold" if req.culprit == f["culprit"] else "visitor")

    # ------------------------------------------------------------------ 하루 마감과 되돌아보기
    def met(self) -> dict:
        """마감 화면에 나갈 것. 무슨 말을 했는지는 안 보낸다"""
        b, c = self.eve["close"], self.eve["close"]["close"]
        return {"title": b["title"], "remark": b["remark"], "met": {"lead": c["lead"], "tail": c["tail"], "pairs": [[self.cast[n]["name"] for n in days.pair(p)] for p in c["pairs"]]}}

    def look_back(self, s: GameState) -> dict | None:
        return lookback.look(replace(self.content, days={"lookback": self.eve["lookback"]}), s, self._together(s))

    def _together(self, s: GameState) -> dict:
        """되돌아보기 둘째 장에 쓸 것: 내 말로 물은 것, 깬 거짓말, 형사가 나를 어떻게 봤나. 남은 거짓말은 몇 개인지만 센다"""
        name = lambda c: (self.clues.get(c) or self.mine.get(c) or {"name": ""})["name"].replace("「", "『").replace("」", "』")      # noqa: E731
        said, who = s.flags.get("said", []), next((n["value"] for n in reversed(s.notes) if n["key"] == "who"), None)
        typed = [x for x in said if x.get("text")]
        best = max([x for x in typed if x["to"] == who] or typed, key=lambda x: min(len(x["text"]), 40), default=None)
        lies = [l["id"] for c in self.cast.values() for l in c["lies"]]
        broke = sum(len(s.npc[n].contradicted) for n in self.cast)
        out = {"lies": True, "broke_n": broke, "left_n": len(lies) - broke, "saw_me": bool(self._seen_by_det(s)), "trust": detective.stance(self.det.file(s.sid)["belief"])}
        if best:
            out |= {"ask_n": max(s.flags["stats"]["asked"], len(typed)), "ask_who": self.cast[best["to"]]["name"], "ask_text": best["text"]}
        keys = [n["key"] for n in s.notes]
        if bad := next((n for n in s.notes[keys.index("who"):] if n["key"] == "show"), None) if "who" in keys else None:
            out["bad_show"] = name(bad["value"])
        turn = next((x for n in s.flags.get("theory", {}).get("used", [])[:1] for x in said if x["n"] == n), None)      # 다른 사람이 있었다고 보기 시작한 첫 근거
        if turn:
            out |= {"turn_clue": name(turn["clue"])} if turn.get("clue") else {"turn_text": turn["text"]}
        return out

    @staticmethod
    def _seen_by_det(s: GameState) -> list:
        """형사에게 직접 말했거나 보여 준 것. 하나도 없으면 형사 얘기는 안 적는다"""
        return [x for x in s.flags.get("said", []) if x["to"] == "det"]


def witness_routes(w: PerLang) -> APIRouter:
    """w 는 언어마다 하나씩 있는 Witness. 부를 때마다 그 요청의 언어로 된 것이 대답한다."""
    r = APIRouter(prefix="/api/w")

    def load(sid: str, dead: bool = False) -> GameState:
        s = w.store.load(sid)
        if not s or s.flags.get("case") != "witness":
            raise HTTPException(404, tr("err.session"))
        if lives.over(s) and not dead:
            raise HTTPException(409, {"error": "over", "message": tr("err.over")})
        return s

    def done(s: GameState, out: dict) -> dict:
        w.store.save(s)
        return {"event": None, **out, "state": w.public(s)}

    @r.post("/next")
    def forward(req: NextReq):
        """「눈을 감는다」: 다음 장으로"""
        s = load(req.sid)
        if req.n != s.flags["chapter"]:
            return done(s, {})
        if w.left(s) or not w._here(s):
            raise HTTPException(409, {"error": "stuck", "message": w.must["no"] if w._here(s) else tr("err.stuck")})
        return done(s, {"event": w.advance(s)})

    @r.post("/close")
    def close(req: Sid, jobs: BackgroundTasks):
        """「눈을 감는다」, 2장의 끝. 장은 아직 안 넘긴다: 이 화면에서 저장하고 나가도 3장 첫 장면을 안 놓친다. 답을 보낸 다음 인물끼리 이야기한다 (app/closing.py)"""
        s = load(req.sid)
        if s.flags["chapter"] != 2 or w.left(s):
            raise HTTPException(409, {"error": "stuck", "message": w.must["no"] if w._here(s) else tr("err.stuck")})
        b = w.eve["close"]
        days.settle(s, b)
        jobs.add_task(closing.talk, w.store, w.store.load, req.sid, b, w.cast, w.agent.llm, w.agent.health)
        return done(s, {"close": w.met()})

    @r.post("/lookback")
    def look_back(req: Sid):
        """결말을 본 판에만 준다. 보여 줄 것이 없으면 null"""
        s = load(req.sid, dead=True)
        if not s.flags.get("ending"):
            raise HTTPException(409, {"error": "stuck", "message": tr("err.stuck")})
        return {"look": w.look_back(s)}

    @r.post("/hint")
    def hint(req: Sid):
        return {"text": w.hint(load(req.sid))}

    @r.post("/nudge")
    def nudge(req: Sid):
        """오래 헤맸다 (js/nudge.js). 혼잣말 한 줄"""
        s = load(req.sid)
        text = days.nudge(w.left(s), s)
        w.store.save(s)
        return {"text": text}

    @r.post("/new")
    def new():
        s = w.new()
        return done(s, {"sid": s.sid})

    @r.get("/state")
    def state(sid: str):
        return {"state": w.public(load(sid, dead=True))}

    @r.get("/scene/{name}")
    def scene(name: str, sid: str | None = None):
        if name not in w.scenes:
            raise HTTPException(404)
        return {"lines": w.scene(name, load(sid, dead=True) if sid else None)}

    at_work, lock = set(), threading.Lock()

    @r.post("/detective")
    def investigate(req: Sid):
        """형사가 혼자 수사한다. 화면이 뒤에서 부르고, 그동안 나는 계속 돌아다닌다. 판은 안 건드리고 사건철만 적는다"""
        s = load(req.sid)
        with lock:
            if req.sid in at_work:
                raise HTTPException(409)
            at_work.add(req.sid)
        try:
            w.det.work(s)
        finally:
            at_work.discard(req.sid)
        return {"detective": w.det.public(load(req.sid)), "ai": w.agent.health.public()}

    @r.post("/settle")
    def settle(req: SettleReq):
        """형사가 따져 물은 데 대한 대답"""
        s = load(req.sid)
        lines = w.det.settle(s, req.how)
        return done(s, {"lines": lines})

    @r.post("/look")
    def look(req: LookReq):
        s = load(req.sid)
        if req.spot not in w.spots:
            raise HTTPException(404, tr("err.no_thing"))
        return done(s, w.look(s, req.spot, req.fit))

    @r.post("/corridor")
    def corridor(req: Sid):
        """복도로 나갔다. 맹기우가 할 말이 있으면"""
        s = load(req.sid)
        return done(s, {"lines": w.corridor(s)})

    @r.post("/roof")
    def roof(req: LookReq):
        s = load(req.sid)
        w.rooftop(s, req.spot)
        return done(s, {})

    @r.post("/rookie")
    def rookie(req: Sid):
        """맹기우에게 말을 건다. 대본뿐이고 단서도 힌트도 없다"""
        s = load(req.sid)
        return done(s, {"lines": w.chat(s)})

    @r.post("/talk")
    def talk(req: TalkReq):
        s = load(req.sid)
        if req.npc not in w.present_here(s):
            raise HTTPException(404, tr("err.no_person"))
        if req.present and req.present not in s.clues:
            raise HTTPException(400, tr("err.not_clue"))
        if req.topic and req.topic not in {t["id"] for t in w.topics(s, req.npc, past=True)}:
            raise HTTPException(400, tr("err.no_topic"))
        text = (req.text or "").strip()[:200]
        if not (req.topic or req.present or text):
            raise HTTPException(400, tr("err.no_words"))
        woven = weave.Talk("witness/talks", s, req.npc, req.topic, w._holds(s)) if req.topic else None
        if req.reply is not None and not (woven and woven.waits(req.reply)):
            raise HTTPException(409, {"error": "stuck", "message": tr("err.stuck")})
        out = w.trade(s, req.npc, req.topic, woven, req.reply) if woven else w.ask(s, req.npc, req.topic) if req.topic and not (text or req.present) else w.talk(s, req.npc, req.topic, text, req.present, req.odd)
        ai = {"ai": w.agent.health.public()}
        if out.get("failed"):                     # 답을 못 들은 질문은 없던 일로 (저장하지 않는다)
            return {**out, **ai, "event": None, "state": w.public(load(req.sid))}
        if not (req.odd or out.get("ask") or out["clue"] or out["contradiction"]):
            out["odd"] = w.sounds_odd(s, req.npc, [*out["lines"], *(l for l in out.get("weave", []) if l["who"] == req.npc)])
        if req.text and not (out["clue"] or out["contradiction"] or out.get("odd")) and w.agent.health.on:      # 스스로 한 대답에서 걸리는 낱말
            out["dig"] = dig.found("witness", req.npc, " ".join(l["text"] for l in out["lines"]))
        return done(s, out | ai)

    waiting: dict[str, dict] = {}

    @r.post("/move")
    def move(req: MoveReq):
        """방금 얘기한 사람이 뒤에서 무엇을 할지 정한다 (app/moves.py). 오기로 했으면 누가 오는지만 알려 준다"""
        s = load(req.sid)
        if req.npc not in w.present_here(s):
            raise HTTPException(404, tr("err.no_person"))
        waiting.pop(req.sid, None)
        if x := moves.decide(moves.Ward(w, s), req.npc, [n for n in req.near if n in w.present_here(s)], w.det.llm, w.agent.health, w.memory):
            waiting[req.sid] = x
        return {"who": x["to"] if x and x["line"] else None, "some": bool(x)}

    @r.post("/move/take")
    def move_take(req: Sid):
        s, x = load(req.sid), waiting.pop(req.sid, None)
        got = moves.take(moves.Ward(w, s), x, w.memory) if x else None
        return done(s, got or {"who": None}) | {"ai": w.agent.health.public()}

    @r.post("/recall")
    def recall(req: RecallReq):
        s = load(req.sid)
        text = req.text.strip()[:60]
        if not text:
            raise HTTPException(400, tr("err.no_recall"))
        if req.proof and req.proof not in s.clues:
            raise HTTPException(400, tr("err.not_clue"))
        return done(s, w.recall(s, text, req.proof, req.piece))

    @r.get("/questions")
    def questions(sid: str):
        return {"ask": w.questions(load(sid)), "suspects": [{"id": k, "name": w.cast[k]["name"], "role": w.cast[k]["role"]} for k in w.final["suspects"]]}

    @r.post("/finish")
    def finish(req: FinishReq):
        s = load(req.sid)
        if "M8" not in s.clues and not req.confess:
            raise HTTPException(409, tr("err.no_final"))
        return done(s, w.finish(s, req))

    return r
