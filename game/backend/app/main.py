"""FastAPI 서버: 게임 API + 프런트엔드 정적 파일.

실행: cd game/backend && uvicorn app.main:app --port 8000
"""
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import extras, rules
from .content import Content, load_content
from .duel import duel_routes
from .lang import BASE, LangHeader, PerLang, again, tr
from .llm import Health, get_llm
from .memory import FastEmbedder, Memory
from .npc_agent import NpcAgent
from .search import Near, Said, is_free, is_open, related, search
from .slots import slot_routes
from .state import GameState, Store, new_state
from .witness import WORD_MODEL, Witness, witness_routes

ROOT = Path(__file__).resolve().parents[2]          # game/
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
QUESTIONS_PER_TALK = 3
INTERRO_QUESTIONS = 5


class SidReq(BaseModel):
    sid: str


class InvestigateReq(SidReq):
    object: str


class TalkReq(SidReq):
    npc: str
    text: str | None = None
    choice: str | None = None
    present: dict | None = None       # {"clue": id, "lie_id": id | None}
    share: dict | None = None         # {"clue": id} 형사가 먼저 정보를 알려줌
    nearby: list[str] = []            # 화면에서 이 인물 가까이 있는 다른 인물
    room: str | None = None           # "interrogation" 이면 심문실


class ExtraReq(SidReq):
    npc: str
    topic: str | None = None
    text: str | None = None           # 직접 친 말
    present: dict | None = None       # {"clue": id, "lie_id": id | None}


class InterroReq(SidReq):
    npc: str


class SearchReq(SidReq):
    query: str


class DocReq(SidReq):
    doc: str


def open_topics(ch: dict, s: GameState) -> list[dict]:
    """물을 수 있는 화제. unlock이 있으면 그 물건을 본 뒤에만 뜬다. heard 이미 물은 것 · new 뒤늦게 열렸는데 아직 안 물은 것."""
    asked = s.flags.get("asked", {}).get(ch["id"], [])
    return [{"id": t["id"], "label": t["label"], "heard": t["id"] in asked, "new": bool(t.get("unlock")) and t["id"] not in asked}
            for t in ch["topics"] if not t.get("unlock") or s.flags.get(t["unlock"])]


def met(content: Content, s: GameState) -> list[str]:
    """한 번이라도 얘기해 본 사람"""
    return [n for n, v in s.npc.items() if v.history] + s.flags.get("met", [])


def lead(content: Content, s: GameState) -> str:
    """지금 무엇을 할 때인지 (형사의 혼잣말). 할 일만 말한다: 누가 수상한지, 무엇이 어긋나는지는 말하지 않는다"""
    if s.phase != "day":
        return ""
    left = [n for n in content.characters if not s.npc[n].history]
    if len(s.clues) < 2:
        return tr("ipo.lead.scene")
    if left:
        return tr("ipo.lead.people", n=len(left))
    if not any(n.contradicted for n in s.npc.values()) and not any(s.flags.get("xbroken", {}).values()):
        return tr("ipo.lead.doubt")
    return tr("ipo.lead.night")


def public_state(content: Content, s: GameState) -> dict:
    """화면에 보내는 상태. 인물의 비밀, 생각 로그는 빼고 보낸다."""
    return {
        "sid": s.sid, "day": s.day, "ap": s.ap, "searches_left": s.searches_left, "phase": s.phase,
        "clues": [{"id": c, **{k: content.clues[c][k] for k in ("name", "text")}} for c in s.clues],
        "testimonies": [t.model_dump() | {"text": again(t.text)} for t in s.testimonies],
        "npc": {nid: {"emotion": n.emotion, "trust": n.trust, "suspicion": n.suspicion,
                      "contradicted": n.contradicted}
                for nid, n in s.npc.items()},
        "talk_session": s.talk_session, "warrants": s.warrants,
        "extras": extras.public(content, s),
        "suspects": {nid: {"greeting": ch["scripted"]["night" if s.phase == "evening" else "greeting"],
                           "topics": open_topics(ch, s)}
                     for nid, ch in content.characters.items()},
        "met": met(content, s), "lead": lead(content, s),
        "interro": s.interro, "can_interrogate": s.phase == "evening" and str(s.day) not in s.interrogated,
    }


def create_app(content: Content | None = None, store: Store | None = None, memory: Memory | None = None,
               llm=None, words=None) -> FastAPI:
    """words: 짧은 낱말에 강한 임베딩. 안 주면 memory 를 넘겨받았을 때(시험)는 그 임베딩을 같이 쓰고, 아니면 모델을 읽는다"""
    load_dotenv(ROOT / ".env")
    base = content or load_content()
    store = store or Store(BACKEND / "data" / "game.db")
    words = words or (memory.embedder if memory else FastEmbedder(WORD_MODEL))
    first = memory or Memory(base, FastEmbedder(), path=str(BACKEND / "data" / "chroma"))
    llm = llm or get_llm()
    health = Health(llm)
    # 아래는 언어마다 하나씩이다. 모델과 DB 는 같이 쓰고, 글만 다르다. 한국어가 아닌 것은 처음 쓰일 때 만든다
    content = PerLang(lambda l: base if l == BASE else load_content(l))
    memory = PerLang(lambda l: first if l == BASE else Memory(content._get(), first.embedder, client=first.client))
    agent = PerLang(lambda l: NpcAgent(content._get(), memory._get(), llm, health=health))
    witness = PerLang(lambda l: Witness(store, first, llm, words, health, l))
    said = PerLang(lambda l: Said(content._get(), first, words))       # 짧은 낱말에 강한 모델을 같이 쓴다
    near = PerLang(lambda l: Near(content._get(), words))
    for kit in (agent, witness, said, near):
        kit._get()
    app = FastAPI(title="CRIME BOARD")
    app.add_middleware(LangHeader)
    app.include_router(witness_routes(witness))      # 「기억을 잃은 목격자」
    app.include_router(duel_routes(witness))         # 밤 병실의 증언 대결
    app.include_router(slot_routes(store, {"ipo": (lambda s: public_state(content, s), memory), "witness": (lambda s: witness.public(s), witness.memory)}))

    def load(sid: str) -> GameState:
        s = store.load(sid)
        if not s:
            raise HTTPException(404, tr("err.session"))
        return s

    def no_ap(kind: str):
        raise HTTPException(409, {"error": "no_ap", "message": tr("err.no_ap"), "kind": kind})

    @app.get("/api/ai")
    def ai():
        """AI 가 켜져 있나. 물어보기만 하고 AI 를 부르지는 않는다 (돈이 안 든다)"""
        return health.public()

    @app.post("/api/new")
    def new():
        s = new_state(content)
        s.phase = "day"
        store.save(s)
        return {"sid": s.sid, "state": public_state(content, s)}

    @app.get("/api/state")
    def state(sid: str):
        return {"state": public_state(content, load(sid))}

    @app.post("/api/investigate")
    def investigate(req: InvestigateReq):
        s = load(req.sid)
        if req.object not in content.objects:
            raise HTTPException(404, tr("err.no_thing"))
        obj = content.objects[req.object]
        if obj.get("clue") and obj["clue"] in s.clues:      # 이미 본 것은 공짜로 다시 본다
            res = {"text": obj["text"], "clue": None, "cost": 0}
        else:
            try:
                res = rules.investigate(s, content, req.object)
            except rules.NoAP:
                no_ap("investigate")
        event = rules.maybe_end_day(s)
        store.save(s)
        clue = content.clues[res["clue"]] | {"id": res["clue"]} if res["clue"] else None
        return {"text": res["text"], "name": obj["name"], "clue": clue, "cost": res["cost"], "event": event,
                "state": public_state(content, s)}

    @app.post("/api/talk")
    def talk(req: TalkReq):
        s = load(req.sid)
        if req.npc not in content.characters:
            raise HTTPException(404, tr("err.no_person"))
        ch = content.characters[req.npc]
        for given in (req.present, req.share):
            if given and given.get("clue") not in s.clues:
                raise HTTPException(400, tr("err.not_clue"))
        interro = req.room == "interrogation"
        if interro:
            if not s.interro or s.interro["npc"] != req.npc:
                raise HTTPException(409, {"error": "no_interro", "message": tr("err.no_interro")})
            if req.text or req.choice or req.share or req.present:
                if s.interro["left"] <= 0:
                    raise HTTPException(409, {"error": "no_q", "message": tr("err.no_q")})
                s.interro["left"] -= 1
        elif not req.present:
            sess = s.talk_session
            if not sess or sess["npc"] != req.npc or sess["left"] <= 0:
                try:
                    rules.spend(s, "talk")
                except rules.NoAP:
                    no_ap("talk")
                s.talk_session = {"npc": req.npc, "left": QUESTIONS_PER_TALK}
            if req.text or req.choice or req.share:
                s.talk_session["left"] -= 1
        nearby = [] if interro else [n for n in req.nearby if n in content.characters and n != req.npc]
        text, topic = (req.text or "").strip()[:200], req.choice
        if text and not topic and not health.on:      # AI 가 꺼져 있으면 친 말과 가장 가까운 화제의 대본으로 답한다
            topic = extras.nearest(text, [t for t in ch["topics"] if not t.get("unlock") or s.flags.get(t["unlock"])], witness.memory)
        out = agent.run(s, req.npc, player_text=text, topic=topic, present=req.present,
                        share=req.share, nearby=nearby, room=req.room if interro else None)
        if out.get("failed"):                         # 답을 못 들었다. 질문 횟수도 행동력도 쓰지 않은 것으로
            s = load(req.sid)
            return {**out, "ai": health.public(), "choices": open_topics(ch, s), "event": None, "state": public_state(content, s)}
        if topic and topic not in (asked := s.flags.setdefault("asked", {}).setdefault(req.npc, [])):
            asked.append(topic)
        event = rules.maybe_end_day(s, talking=True)
        store.save(s)
        return {**out, "ai": health.public(), "choices": open_topics(ch, s),
                "event": event, "state": public_state(content, s)}

    @app.post("/api/extra")
    def extra(req: ExtraReq):
        """조연과의 대본 대화. 행동력을 쓰지 않는다."""
        s = load(req.sid)
        if req.npc not in content.extras:
            raise HTTPException(404, tr("err.no_person"))
        if req.present and req.present.get("clue") not in s.clues:
            raise HTTPException(400, tr("err.not_clue"))
        text = (req.text or "").strip()[:200]
        topic = req.topic or (extras.guess(content, s, req.npc, text, witness.memory) if text else None)
        try:
            out = extras.talk(content, s, req.npc, topic=topic, present=req.present, text=text)
        except KeyError:
            raise HTTPException(400, tr("err.no_topic"))
        store.save(s)
        return {**out, "state": public_state(content, s)}

    @app.post("/api/interrogate")
    def interrogate(req: InterroReq):
        """밤에 하루 한 번, 한 명을 심문실로 데려간다."""
        s = load(req.sid)
        if req.npc not in content.characters:
            raise HTTPException(404, tr("err.no_person"))
        if s.phase != "evening":
            raise HTTPException(409, {"error": "not_night", "message": tr("err.not_night")})
        if str(s.day) in s.interrogated:
            raise HTTPException(409, {"error": "done", "message": tr("err.done")})
        s.interrogated[str(s.day)] = req.npc
        s.interro = {"npc": req.npc, "left": INTERRO_QUESTIONS}
        rules.autopsy_report(s)
        store.save(s)
        return {"state": public_state(content, s)}

    @app.post("/api/interrogate/end")
    def interrogate_end(req: SidReq):
        s = load(req.sid)
        s.interro = None
        store.save(s)
        return {"state": public_state(content, s)}

    @app.post("/api/search")
    def do_search(req: SearchReq):
        s = load(req.sid)
        q = req.query.strip()
        if not q:
            raise HTTPException(400, tr("err.no_query"))
        free = is_free(content, s, q)
        if not free and s.searches_left <= 0:
            raise HTTPException(409, {"error": "no_search", "message": tr("err.no_search")})
        found, heard = search(content, memory, s, q, near), said.find(s, q)
        if (found or heard) and not free:             # 하나도 못 찾은 검색에는 횟수를 쓰지 않는다
            s.searches_left -= 1
            s.flags.setdefault("searched", []).append(q)
        store.save(s)
        return {"results": found, "said": heard, "free": free, "meant": None if found else near.meant(q), "state": public_state(content, s)}

    @app.post("/api/open_doc")
    def open_doc(req: DocReq):
        s = load(req.sid)
        d = content.doc(req.doc)
        if not d:
            raise HTTPException(404, tr("err.no_doc"))
        if not is_open(d, s):
            return {"doc": {k: d[k] for k in ("id", "title", "type", "date", "unlock")} | {"locked": True},
                    "clue": None, "related": [], "state": public_state(content, s)}
        new = rules.add_clue(s, d.get("clue"))
        store.save(s)
        clue = content.clues[d["clue"]] | {"id": d["clue"]} if new else None
        return {"doc": d | {"locked": False}, "clue": clue, "related": related(content, s, d),
                "state": public_state(content, s)}

    @app.post("/api/warrant")
    def warrant(req: DocReq):
        s = load(req.sid)
        d = content.doc(req.doc)
        if not d or d.get("unlock") != "warrant":
            raise HTTPException(400, tr("err.no_warrant"))
        if d["id"] not in s.warrants:
            try:
                rules.spend(s, "warrant")
            except rules.NoAP:
                no_ap("warrant")
            s.warrants.append(d["id"])
        event = rules.maybe_end_day(s, talking=True)      # 노트북은 대화 중에도 열린다
        store.save(s)
        return {"event": event, "state": public_state(content, s)}

    @app.get("/api/glossary")
    def glossary():
        return {"terms": content.glossary}

    @app.get("/api/scene/{name}")
    def scene(name: str):
        if name not in content.scenes:
            raise HTTPException(404)
        return {"lines": content.scenes[name]}

    if FRONTEND.exists():
        app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
    return app


_app = None


def __getattr__(name):  # `uvicorn app.main:app` 할 때만 무거운 초기화(임베딩 모델)를 한다
    global _app
    if name == "app":
        if _app is None:
            _app = create_app()
        return _app
    raise AttributeError(name)
