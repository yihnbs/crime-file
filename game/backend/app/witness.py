"""「기억을 잃은 목격자」: 떠오르는 말을 치면 기억이 돌아온다. 진실과 대본은 content/witness/ 에 사람이 써 둔 것이다.

벡터DB가 하는 일
- 내 기억 (컬렉션 w_me): 기억마다 떠올리는 말 여러 개를 넣어 두고, 친 말과 뜻이 가장 가까운 기억을 찾는다.
  글자가 겹치면 더 쳐준다. 아직 때가 아닌 기억이 가장 가까우면 '손이 안 닿는다'고만 알려 준다.
- 인물의 기억 (mem_<id>): 상장 전야와 같은 NPC Agent 가 쓴다 (app/npc_agent.py).

화제 단추와 정해진 증거는 대본으로, 직접 친 말과 나머지 증거는 AI 가 답한다. 단서는 전부 대본에서 나오므로 AI 가 없어도 끝까지 간다.
상태는 GameState 를 같이 쓴다: clues = 증거와 되찾은 기억(M1~M8), flags = 장(ch1~ch4), 들은 화제, 결말.
"""
import json
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .content import CONTENT_DIR, Content
from .memory import Memory, _bigrams, cosine
from .npc_agent import NpcAgent, Player
from .rules import add_clue
from .state import GameState, NpcState, Store, Testimony

DIR = CONTENT_DIR / "witness"
WORD_MODEL = "minishlab/potion-multilingual-128M"   # 짧은 한국어 낱말에 강한 모델. 상장 전야의 모델은 'ㅋㅋㅋ'도 '놓쳤다'와 0.96 이라고 한다
HIT, NEAR = 0.52, 0.4             # 떠올랐다 / 흐릿하다 (0~1)
SAME_TOPIC = 0.6                  # 직접 친 말이 화제와 이만큼 가까우면 대본으로 답한다
MEMORY_IDS = ("M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8")
PLAYER = Player(game="기억을 잃은 목격자", me="한여름", me_ga="한여름이", natural="친한 사이나 병실에서 실제로 말하듯",
                who="플레이어는 병실에서 깨어난 한여름(21, 여자 대학생)이다. 친구 정다인이 옥상에서 떨어져 죽던 밤의 기억을 잃었다.")
# 지금 마음에 걸리는 것. 막혔을 때 갈 곳을 알려 준다. (끝났나, 글) 가운데 안 끝난 첫 줄이 나온다
LEADS = {
    1: [("BRUISE", "손등이 욱신거린다. 거울을 보자."), ("M1", "빗소리가 자꾸 들린다. 그날 어디에 있었지?")],
    2: [("met", "세 사람이 나를 보는 눈이 다 다르다. 한 명씩 얘기해 보자."), ("M2", "도윤이 말로는 우리가 싸웠다고 한다."), ("M4", "내 휴대폰은 어디 있을까. 누군가에게 답장을 하고 있었는데.")],
    3: [("M5", "내가 단추를 쥐고 있었다고 한다."), ("M3", "소매 끝에는 손이 있었을 거다.")],
    4: [("FIGHT", "할머니가 그날 무슨 소리를 들었다고 했다."), ("NWA", "\"놔!\"는 어디서 들린 소리였을까. 할머니에게 다시 묻자."), ("M6", "그 목소리. 다인이가 뭐라고 했지?"),
        ("M7", "손을 놓는 기억은 앞이 잘려 있다. 그 전에 나는 뭘 하고 있었지?"), ("BRUISE", "손등이 욱신거린다. 거울을 보자."), ("M8", "손등의 멍. 이건 넘어진 아픔이 아니다."),
        ("RESTORE", "형사가 다인이 휴대폰을 갖고 있다."), ("proof", "그 사람이 거기 있었다는 물건이 필요하다. 발자국이든, 사진이든."), ("end", "형사에게 할 말이 생겼다.")],
}


def _read(name: str):
    return json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))


class Sid(BaseModel):
    sid: str


class LookReq(Sid):
    spot: str


class TalkReq(Sid):
    npc: str
    topic: str | None = None
    text: str | None = None
    present: str | None = None


class RecallReq(Sid):
    text: str


class FinishReq(Sid):
    answers: dict[str, str] = {}
    culprit: str | None = None
    proof: str | None = None
    confess: bool = False


class WitnessMemory(Memory):
    """상장 전야와 같은 DB, 다른 서랍. 임베딩 모델은 짧은 낱말에 강한 것으로 따로 쓴다."""

    def __init__(self, base: Memory, content: Content, mine: dict, scraps: list, embedder):
        self.content, self.embedder, self.client = content, embedder, base.client
        self.cues = [(k, c) for k, m in mine.items() for c in m["cues"]] + [(s["id"], c) for s in scraps for c in s["cues"]]
        for nid in content.characters:       # 상장 전야의 순자와 서랍이 섞이지 않게 이름 앞에 w_ 를 붙인다 (_col)
            texts = [m["text"] for m in content.characters[nid]["memories"]]
            col = self._col(f"mem_{nid}")
            col.delete(where={"sid": "*"})
            col.upsert(ids=[f"seed_{i}" for i in range(len(texts))], documents=texts, embeddings=self.embedder.embed(texts),
                       metadatas=[{"importance": m["importance"], "belief_align": m["belief_align"], "sid": "*", "gate": m.get("gate", "")}
                                  for m in content.characters[nid]["memories"]])
        if "w_me" in [c.name for c in self.client.list_collections()]:
            self.client.delete_collection("w_me")
        self.client.get_or_create_collection("w_me", metadata={"hnsw:space": "cosine"}, embedding_function=None).add(
            ids=[str(i) for i in range(len(self.cues))], documents=[c for _, c in self.cues],
            embeddings=self.embedder.embed([c for _, c in self.cues]), metadatas=[{"mem": k} for k, _ in self.cues])

    def _col(self, name: str):
        return super()._col(f"w_{name}")

    def feel(self, text: str) -> list[tuple[str, float]]:
        """친 말과 가까운 기억들 [(id, 0~1)], 가까운 순. 뜻(벡터)과 글자가 겹치는 정도 중 큰 쪽을 쓴다."""
        col = self.client.get_collection("w_me", embedding_function=None)
        res = col.query(query_embeddings=self.embedder.embed([text]), n_results=len(self.cues))
        flat = text.replace(" ", "")
        best: dict[str, float] = {}
        for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
            cue = doc.replace(" ", "")
            lex = 1.0 if cue == flat else 0.0
            if not lex and len(cue) >= 2 and cue in flat:
                lex = 0.7 + 0.25 * len(cue) / len(flat)
            elif not lex and len(cue) == 1 and any(w[:1] == cue and len(w) <= 2 for w in text.split()):
                lex = 0.8                     # '비가', '손이' 처럼 조사만 붙은 한 글자
            elif not lex:
                a, b = _bigrams(text), _bigrams(doc)
                lex = 0.55 * len(a & b) / max(1, len(b))
            best[meta["mem"]] = max(best.get(meta["mem"], 0.0), lex, 1.0 - dist)
        return sorted(((k, round(min(1.0, v), 3)) for k, v in best.items()), key=lambda kv: -kv[1])


class Witness:
    def __init__(self, store: Store, base: Memory, llm, embedder=None):
        self.cast, self.clues, self.mine = _read("cast"), _read("clues"), _read("memories")
        self.scraps, self.spots, self.scenes, self.final = _read("scraps"), _read("spots"), _read("scenes"), _read("final")
        both = self.clues | {k: {"name": f"기억: {m['name']}", "text": m["text"]} for k, m in self.mine.items()}
        self.content = Content(characters=self.cast, clues=both, objects={}, docs=[], scenes=self.scenes)
        self.memory = WitnessMemory(base, self.content, self.mine, self.scraps, embedder or base.embedder)
        self.agent = NpcAgent(self.content, self.memory, llm, PLAYER)
        self.store = store
        self.router = self._routes()

    # ------------------------------------------------------------------ 규칙
    def new(self) -> GameState:
        npc = {k: NpcState(trust=c["init"]["trust"], suspicion=c["init"]["suspicion"]) for k, c in self.cast.items()}
        return GameState(sid=uuid.uuid4().hex[:12], phase="day", npc=npc, flags={"case": "witness", "chapter": 1, "ch1": True, "heard": {}})

    @staticmethod
    def has(s: GameState, key: str) -> bool:
        return bool(s.flags.get(key)) if key.startswith("ch") else key in s.clues

    def topics(self, s: GameState, npc: str) -> list[dict]:
        heard = s.flags["heard"].get(npc, [])
        return [{"id": t["id"], "label": t["label"], "heard": t["id"] in heard, "new": bool(t.get("when")) and t["id"] not in heard}
                for t in self.cast[npc]["topics"] if all(self.has(s, k) for k in t.get("when", []))]

    def present_here(self, s: GameState) -> list[str]:
        return ["det", "sunja"] if s.flags["chapter"] == 1 else list(self.cast)

    def _done(self, s: GameState, key: str) -> bool:
        if key == "met":
            return all(s.flags["heard"].get(n) for n in ("doyun", "sera", "mansu"))
        if key == "proof":
            return any(k in s.clues for k in self.final["proof"])
        return key in s.clues

    def lead(self, s: GameState) -> str:
        return next((text for key, text in LEADS[s.flags["chapter"]] if not self._done(s, key)), "")

    def advance(self, s: GameState) -> dict | None:
        """다음 장으로. 넘어갔으면 {type, n}"""
        n = s.flags["chapter"]
        need = {1: ("M1", "BRUISE"), 2: ("met", "M2", "M4"), 3: ("M5", "M3")}.get(n)
        if not need or not all(self._done(s, k) for k in need):
            return None
        s.flags["chapter"] = n + 1
        s.flags[f"ch{n + 1}"] = True
        if n + 1 == 3:
            for c in ("BUTTON", "MSG", "GATE"):
                add_clue(s, c)
        return {"type": "chapter", "n": n + 1}

    def public(self, s: GameState) -> dict:
        def row(c):
            if c in self.mine:
                m = self.mine[c]
                return {"id": c, "kind": "memory", "name": m["name"], "text": m["text"], "art": m["art"], "order": m["order"], "lines": m["lines"]}
            return {"id": c, "kind": "clue", **self.clues[c]}
        return {"sid": s.sid, "case": "witness", "chapter": s.flags["chapter"], "clues": [row(c) for c in s.clues], "memories_total": len(self.mine),
                "testimonies": [t.model_dump() for t in s.testimonies], "lead": self.lead(s), "final": "M8" in s.clues, "ending": s.flags.get("ending"),
                "people": {k: {"name": c["name"], "role": c["role"], "here": k in self.present_here(s), "topics": self.topics(s, k),
                               "greeting": c["again"] if s.flags["heard"].get(k) else c["scripted"]["greeting"],
                               "contradicted": s.npc[k].contradicted} for k, c in self.cast.items()}}

    # ------------------------------------------------------------------ 하는 일
    def look(self, s: GameState, spot: str) -> dict:
        o = self.spots[spot]
        ch = s.flags["chapter"]
        clue = o.get("clue") if ch >= o.get("from", 1) else None
        lines = o["found"] if clue and "found" in o else o["late"] if ch == 4 and "late" in o else o["lines"]
        new = add_clue(s, clue)
        return {"name": o["name"], "lines": lines, "clue": {"id": clue, **self.clues[clue]} if new else None}

    def _testify(self, s: GameState, npc: str, key: str, text: str | None, lie: str | None = None) -> None:
        tid = f"w_{npc}_{key}"
        if text and not any(t.id == tid for t in s.testimonies):
            s.testimonies.append(Testimony(id=tid, npc=npc, text=text, lie_id=lie))

    def talk(self, s: GameState, npc: str, topic: str | None, text: str | None, present: str | None) -> dict:
        ch = self.cast[npc]
        out = {"contradiction": False, "clue": None, "panel": None}
        script = None
        if present:
            script = ch["present"].get(present)
            if script and (lie := script.get("breaks")) and lie not in s.npc[npc].contradicted:
                s.npc[npc].contradicted.append(lie)
                out["contradiction"] = True
        elif text and not topic:
            topic = self._same_topic(s, npc, text)
        if topic:
            script = next(t for t in ch["topics"] if t["id"] == topic)
            heard = s.flags["heard"].setdefault(npc, [])
            if topic not in heard:
                heard.append(topic)
        if script:
            out["lines"] = [{"face": f, "text": t} for f, t in script["lines"]]
            self._testify(s, npc, topic or f"p_{present}", script.get("testimony"), script.get("lie"))
            if add_clue(s, script.get("clue")):
                out["clue"] = {"id": script["clue"], **self.clues[script["clue"]]}
            s.npc[npc].history += [{"who": PLAYER.me, "text": text or (f"({self.content.clues[present]['name']} 보여 준다)" if present else f"({script['label']}에 대해 묻는다)")},
                                   {"who": ch["name"], "text": " ".join(t for _, t in script["lines"])}]
            s.npc[npc].history[:] = s.npc[npc].history[-12:]
            return out
        r = self.agent.run(s, npc, player_text=text or "", present={"clue": present, "lie_id": None} if present else None)
        face = {"normal": 0, "nervous": 1, "sad": 2}.get(r["emotion"], 3)
        return out | {"lines": [{"face": face, "text": r["line"]}], "panel": r["panel"]}

    def _same_topic(self, s: GameState, npc: str, text: str) -> str | None:
        """직접 친 말이 아직 안 들은 화제를 묻는 것이면 그 화제. 이미 들은 얘기는 AI 가 이어서 답한다"""
        fresh = {t["id"] for t in self.topics(s, npc) if not t["heard"]}
        rows = [t for t in self.cast[npc]["topics"] if t["id"] in fresh]
        if not rows:
            return None
        flat = text.replace(" ", "")
        for t in rows:
            if t["label"].replace(" ", "") in flat:
                return t["id"]
        vecs = self.memory.embedder.embed([text] + [t["prompt"] for t in rows])
        best = max(range(len(rows)), key=lambda i: cosine(vecs[0], vecs[i + 1]))
        return rows[best]["id"] if cosine(vecs[0], vecs[best + 1]) >= SAME_TOPIC else None

    def recall(self, s: GameState, text: str) -> dict:
        ranked = self.memory.feel(text)
        out = {"kind": "none", "lines": [], "trace": [
            {"name": self.mine[k]["name"] if k in s.clues else "???" if k in self.mine else "조각", "score": v} for k, v in ranked[:4]]}
        top, score = ranked[0]
        # 한 낱말이 여러 기억에 걸리면 (손, 떨어지다) 지금 되찾을 수 있는 것부터
        ready = [(k, v) for k, v in ranked if k in self.mine and k not in s.clues and v >= HIT and all(self.has(s, n) for n in self.mine[k]["need"])]
        if ready and ready[0][1] >= score - 0.25:
            k = ready[0][0]
            add_clue(s, k)
            s.flags["blank"] = 0
            return out | {"kind": "memory", "id": k, "name": self.mine[k]["name"], "art": self.mine[k]["art"], "lines": self.mine[k]["lines"]}
        if score >= HIT and top in self.mine:
            m = self.mine[top]
            if top in s.clues:
                return out | {"kind": "known", "id": top, "name": m["name"], "lines": [f"「{m['name']}」. 이건 벌써 떠올랐다."]}
            return out | {"kind": "locked", "lines": ["…뭔가 있다. 아직 손이 닿지 않는다.", m["hint"]]}
        if score >= HIT:
            return out | {"kind": "scrap", "lines": [next(x["text"] for x in self.scraps if x["id"] == top)]}
        s.flags["blank"] = s.flags.get("blank", 0) + 1
        lines = ["흐릿하다. 거의 잡힐 것 같은데." if score >= NEAR else "아무것도 떠오르지 않는다."]
        if s.flags["blank"] % 3 == 0 and self.lead(s):
            lines.append(self.lead(s))
        return out | {"kind": "near" if score >= NEAR else "none", "lines": lines}

    def questions(self, s: GameState) -> list[dict]:
        """마지막 진술의 물음. 뒷받침할 기억이나 증거가 없는 대답은 아직 안 나온다. 무엇이 맞는지는 보내지 않는다"""
        return [{"id": a["id"], "q": a["q"], "options": [{"id": o["id"], "text": o["text"]} for o in a["options"] if all(k in s.clues for k in o.get("need", []))]}
                for a in self.final["ask"]]

    def finish(self, s: GameState, req: FinishReq) -> dict:
        def end(name):
            s.flags["ending"] = name
            s.phase = "end"
            return {"ending": name}
        if req.confess:
            return end("confess")
        wrong = 0
        for a in self.final["ask"]:
            right = next(o for o in a["options"] if o.get("right"))
            if not all(k in s.clues for k in right.get("need", [])):
                return {"say": self.final["blank"]}
            wrong += req.answers.get(a["id"]) != right["id"]
        if wrong:
            return {"say": self.final["wrong"][0].format(n=wrong)}
        if req.culprit not in self.final["suspects"]:
            raise HTTPException(400, "누구인지 골라야 한다")
        if req.culprit != self.final["culprit"]:
            return end("visitor")
        if req.proof not in self.final["proof"] or req.proof not in s.clues:
            return {"say": self.final["weak"]}
        return end("hold")

    # ------------------------------------------------------------------ 주소
    def _routes(self) -> APIRouter:
        r = APIRouter(prefix="/api/w")

        def load(sid: str) -> GameState:
            s = self.store.load(sid)
            if not s or s.flags.get("case") != "witness":
                raise HTTPException(404, "세션이 없습니다")
            return s

        def done(s: GameState, out: dict) -> dict:
            event = self.advance(s)
            self.store.save(s)
            return {**out, "event": event, "state": self.public(s)}

        @r.post("/new")
        def new():
            s = self.new()
            return done(s, {"sid": s.sid})

        @r.get("/state")
        def state(sid: str):
            return {"state": self.public(load(sid))}

        @r.get("/scene/{name}")
        def scene(name: str):
            if name not in self.scenes:
                raise HTTPException(404)
            return {"lines": self.scenes[name]}

        @r.post("/look")
        def look(req: LookReq):
            s = load(req.sid)
            if req.spot not in self.spots:
                raise HTTPException(404, "그런 물건은 없다")
            return done(s, self.look(s, req.spot))

        @r.post("/talk")
        def talk(req: TalkReq):
            s = load(req.sid)
            if req.npc not in self.present_here(s):
                raise HTTPException(404, "그런 사람은 없다")
            if req.present and req.present not in s.clues:
                raise HTTPException(400, "아직 모은 증거가 아니다")
            if req.topic and req.topic not in {t["id"] for t in self.topics(s, req.npc)}:
                raise HTTPException(400, "아직 물어볼 수 없는 화제다")
            text = (req.text or "").strip()[:200]
            if not (req.topic or req.present or text):
                raise HTTPException(400, "할 말이 없다")
            return done(s, self.talk(s, req.npc, req.topic, text, req.present))

        @r.post("/recall")
        def recall(req: RecallReq):
            s = load(req.sid)
            text = req.text.strip()[:60]
            if not text:
                raise HTTPException(400, "떠오르는 말을 치세요")
            return done(s, self.recall(s, text))

        @r.get("/questions")
        def questions(sid: str):
            return {"ask": self.questions(load(sid)), "suspects": [{"id": k, "name": self.cast[k]["name"], "role": self.cast[k]["role"]} for k in self.final["suspects"]]}

        @r.post("/finish")
        def finish(req: FinishReq):
            s = load(req.sid)
            if "M8" not in s.clues and not req.confess:
                raise HTTPException(409, "아직 할 말이 없다")
            return done(s, self.finish(s, req))

        return r
