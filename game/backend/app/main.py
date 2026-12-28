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
from .llm import get_llm
from .memory import FastEmbedder, Memory
from .npc_agent import NpcAgent
from .search import Said, is_free, is_open, related, search
from .slots import slot_routes
from .state import GameState, Store, new_state
from .witness import WORD_MODEL, Witness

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
    present: dict | None = None       # {"clue": id, "lie_id": id | None}


class InterroReq(SidReq):
    npc: str


class SearchReq(SidReq):
    query: str


class DocReq(SidReq):
    doc: str


def open_topics(ch: dict, s: GameState) -> list[dict]:
    """물을 수 있는 화제. unlock이 있으면 그 물건을 본 뒤에만 뜬다."""
    return [{"id": t["id"], "label": t["label"]} for t in ch["topics"] if not t.get("unlock") or s.flags.get(t["unlock"])]


def public_state(content: Content, s: GameState) -> dict:
    """화면에 보내는 상태. 인물의 비밀, 생각 로그는 빼고 보낸다."""
    return {
        "sid": s.sid, "day": s.day, "ap": s.ap, "searches_left": s.searches_left, "phase": s.phase,
        "clues": [{"id": c, **{k: content.clues[c][k] for k in ("name", "text")}} for c in s.clues],
        "testimonies": [t.model_dump() for t in s.testimonies],
        "npc": {nid: {"emotion": n.emotion, "trust": n.trust, "suspicion": n.suspicion,
                      "contradicted": n.contradicted}
                for nid, n in s.npc.items()},
        "talk_session": s.talk_session, "warrants": s.warrants,
        "extras": extras.public(content, s),
        "suspects": {nid: {"greeting": ch["scripted"]["night" if s.phase == "evening" else "greeting"],
                           "topics": open_topics(ch, s)}
                     for nid, ch in content.characters.items()},
        "interro": s.interro, "can_interrogate": s.phase == "evening" and str(s.day) not in s.interrogated,
    }


def create_app(content: Content | None = None, store: Store | None = None, memory: Memory | None = None,
               llm=None) -> FastAPI:
    load_dotenv(ROOT / ".env")
    content = content or load_content()
    store = store or Store(BACKEND / "data" / "game.db")
    words = None if memory else FastEmbedder(WORD_MODEL)       # 시험할 때는 넘겨받은 가짜 임베딩을 같이 쓴다
    memory = memory or Memory(content, FastEmbedder(), path=str(BACKEND / "data" / "chroma"))
    llm = llm or get_llm()
    agent = NpcAgent(content, memory, llm)
    app = FastAPI(title="크라임 파일")
    witness = Witness(store, memory, llm, words)
    app.include_router(witness.router)      # 「기억을 잃은 목격자」
    said = Said(content, memory, witness.memory.embedder)       # 짧은 낱말에 강한 모델을 같이 쓴다
    app.include_router(slot_routes(store, {"ipo": (lambda s: public_state(content, s), memory), "witness": (witness.public, witness.memory)}))

    def load(sid: str) -> GameState:
        s = store.load(sid)
        if not s:
            raise HTTPException(404, "세션이 없습니다")
        return s

    def no_ap(kind: str):
        raise HTTPException(409, {"error": "no_ap", "message": "오늘은 더 움직일 힘이 없다.", "kind": kind})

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
            raise HTTPException(404, "그런 물건은 없다")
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
            raise HTTPException(404, "그런 사람은 없다")
        ch = content.characters[req.npc]
        for given in (req.present, req.share):
            if given and given.get("clue") not in s.clues:
                raise HTTPException(400, "아직 모은 증거가 아니다")
        interro = req.room == "interrogation"
        if interro:
            if not s.interro or s.interro["npc"] != req.npc:
                raise HTTPException(409, {"error": "no_interro", "message": "심문 중이 아니다."})
            if req.text or req.choice or req.share or req.present:
                if s.interro["left"] <= 0:
                    raise HTTPException(409, {"error": "no_q", "message": "더 물을 시간이 없다."})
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
        out = agent.run(s, req.npc, player_text=req.text or "", topic=req.choice, present=req.present,
                        share=req.share, nearby=nearby, room=req.room if interro else None)
        event = rules.maybe_end_day(s, talking=True)
        store.save(s)
        return {**out, "choices": open_topics(ch, s),
                "event": event, "state": public_state(content, s)}

    @app.post("/api/extra")
    def extra(req: ExtraReq):
        """조연과의 대본 대화. 행동력을 쓰지 않는다."""
        s = load(req.sid)
        if req.npc not in content.extras:
            raise HTTPException(404, "그런 사람은 없다")
        if req.present and req.present.get("clue") not in s.clues:
            raise HTTPException(400, "아직 모은 증거가 아니다")
        try:
            out = extras.talk(content, s, req.npc, topic=req.topic, present=req.present)
        except KeyError:
            raise HTTPException(400, "아직 물어볼 수 없는 화제다")
        store.save(s)
        return {**out, "state": public_state(content, s)}

    @app.post("/api/interrogate")
    def interrogate(req: InterroReq):
        """밤에 하루 한 번, 한 명을 심문실로 데려간다."""
        s = load(req.sid)
        if req.npc not in content.characters:
            raise HTTPException(404, "그런 사람은 없다")
        if s.phase != "evening":
            raise HTTPException(409, {"error": "not_night", "message": "심문은 밤에만 할 수 있다."})
        if str(s.day) in s.interrogated:
            raise HTTPException(409, {"error": "done", "message": "오늘은 이미 심문했다."})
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
            raise HTTPException(400, "검색어를 입력하세요")
        free = is_free(content, q)
        if not free:
            if s.searches_left <= 0:
                raise HTTPException(409, {"error": "no_search", "message": "오늘 검색 횟수를 다 썼다."})
            s.searches_left -= 1
        store.save(s)
        return {"results": search(content, memory, s, q), "said": said.find(s, q), "free": free, "state": public_state(content, s)}

    @app.post("/api/open_doc")
    def open_doc(req: DocReq):
        s = load(req.sid)
        d = content.doc(req.doc)
        if not d:
            raise HTTPException(404, "문서가 없다")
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
            raise HTTPException(400, "영장이 필요한 문서가 아니다")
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
