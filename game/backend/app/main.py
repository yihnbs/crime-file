"""FastAPI 서버: 게임 API + 프런트엔드 정적 파일.

실행: cd game/backend && uvicorn app.main:app --port 8000
"""
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import days, extras, rules
from .content import Content, load_content, load_village
from .lang import BASE, LangHeader, PerLang, tr
from .llm import Health, MockLLM, get_llm
from .memory import FastEmbedder, Memory
from .npc_agent import NpcAgent
from .search import Near, Said, is_free, is_open, related, search
from .slots import slot_routes
from .state import GameState, Store, new_state
from .suspect import Suspect
from .witness import WORD_MODEL, Witness, witness_routes

ROOT = Path(__file__).resolve().parents[2]          # game/
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
SCRIPT = MockLLM()                 # 정해진 대사로 답하는 것. AI 를 부르지 않는다
QUESTIONS_PER_TALK = 3
INTERRO_QUESTIONS = 5


class SidReq(BaseModel):
    sid: str


class NewReq(BaseModel):
    case: str = "ipo"                 # ipo 상장 전야 · village 수상한 마을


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


class NextReq(SidReq):
    at: str | None = None             # 화면이 지금 있다고 아는 토막. 끊겼다가 두 번 온 부름으로 두 칸 가지 않게


class AnswerReq(SidReq):
    at: int                           # 몇 번째 줄의 물음인가
    pick: int | str                   # 고른 답의 번호, 또는 내민 단서


class FinalReq(SidReq):
    do: str                           # name · put · take · back · close
    name: str | None = None
    slot: str | None = None
    clue: str | None = None


def unlocked(t: dict, s: GameState) -> bool:
    """unlock 은 깃발 이름이거나, 여러 가지를 볼 때는 days.py 의 조건"""
    u = t.get("unlock")
    if t.get("gone"):
        return False
    return not u or (days.holds(u, s) if isinstance(u, dict) else bool(s.flags.get(u)))


def open_topics(ch: dict, s: GameState) -> list[dict]:
    """물을 수 있는 화제. unlock이 있으면 그 물건을 본 뒤에만 뜬다. heard 이미 물은 것 · new 뒤늦게 열렸는데 아직 안 물은 것."""
    asked = s.flags.get("asked", {}).get(ch["id"], [])
    return [{"id": t["id"], "label": t["label"], "heard": t["id"] in asked, "new": bool(t.get("unlock")) and t["id"] not in asked}
            for t in ch["topics"] if unlocked(t, s)]


def met(content: Content, s: GameState) -> list[str]:
    """한 번이라도 얘기해 본 사람"""
    return [n for n, v in s.npc.items() if v.history] + s.flags.get("met", [])


def lead(content: Content, s: GameState) -> str:
    """지금 무엇을 할 때인지 (형사의 혼잣말). 할 일만 말한다: 누가 수상한지, 무엇이 어긋나는지는 말하지 않는다"""
    if s.beat:
        return days.lead(content, s)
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


def lie_of(content: Content, s: GameState, npc: str, present: dict | None) -> dict | None:
    """화면은 어느 증언에 맞대는지만 안다. 그 증언이 거짓말인지는 여기서만 안다"""
    if not present or not present.get("lie_id"):
        return present
    said = next((t for t in days.noted(content, s) if t.id == present["lie_id"] and t.npc == npc), None)
    return present | {"lie_id": said.lie_id} if said else present


def public_testimonies(content: Content, s: GameState) -> list[dict]:
    broken = lambda t: bool(t.lie_id) and t.lie_id in (s.npc[t.npc].contradicted if t.npc in s.npc else s.flags.get("xbroken", {}).get(t.npc, []))      # noqa: E731
    return [{"id": t.id, "npc": t.npc, "text": t.text, "broken": broken(t)} for t in days.noted(content, s)]


def can_interrogate(s: GameState) -> bool:
    return s.phase == "evening" and str(s.day) not in s.interrogated


def public_state(content: Content, s: GameState) -> dict:
    """화면에 보내는 상태. 인물의 비밀, 생각 로그, 어느 증언이 거짓말인지는 빼고 보낸다."""
    days.heal(content, s)
    content = days.at(content, s)
    return {
        "sid": s.sid, "day": s.day, "ap": s.ap, "searches_left": s.searches_left, "phase": s.phase,
        "clues": [{"id": c, **days.clue_text(content, s, c)} for c in s.clues],
        "testimonies": public_testimonies(content, s),
        "npc": {nid: {"emotion": n.emotion, "trust": n.trust, "suspicion": n.suspicion,
                      "contradicted": n.contradicted}
                for nid, n in s.npc.items()},
        "talk_session": s.talk_session, "warrants": s.warrants,
        "extras": extras.public(content, s),
        "suspects": {nid: {"greeting": ch["scripted"]["night" if s.phase == "evening" else "greeting"],
                           "topics": open_topics(ch, s)}
                     for nid, ch in content.characters.items()},
        "met": met(content, s), "lead": lead(content, s),
        "interro": s.interro, "can_interrogate": can_interrogate(s),
        **days.public(content, s), **(village_people(content) if s.flags.get("case") == "village" else {}),
    }


def village_people(content: Content) -> dict:
    """「수상한 마을」의 사람들. 화면은 이 사건인 것을 여기서 안다"""
    return {"case": "village", "people": {n: {"name": x["name"], "role": x["role"], "met": True} for n, x in content.extras.items()}}


def create_app(content: Content | None = None, store: Store | None = None, memory: Memory | None = None,
               llm=None, words=None) -> FastAPI:
    """words: 짧은 낱말에 강한 임베딩. 안 주면 memory 를 넘겨받았을 때(시험)는 그 임베딩을 같이 쓰고, 아니면 모델을 읽는다"""
    load_dotenv(ROOT / ".env")
    base = content or load_content()
    store = store or Store(BACKEND / "data" / "game.db")
    words = words or (memory.embedder if memory else FastEmbedder(WORD_MODEL))
    first = memory or Memory(days.shelf(base), FastEmbedder(), path=str(BACKEND / "data" / "chroma"))
    llm = llm or get_llm()
    health = Health(llm)
    # 아래는 언어마다 하나씩이다. 모델과 DB 는 같이 쓰고, 글만 다르다. 한국어가 아닌 것은 처음 쓰일 때 만든다
    content = PerLang(lambda l: base if l == BASE else load_content(l))
    village = PerLang(load_village)
    book = lambda s: (village if s.flags.get("case") == "village" else content)._get()      # noqa: E731  (이 판의 사건)
    memory = PerLang(lambda l: first if l == BASE else Memory(days.shelf(content._get()), first.embedder, client=first.client))
    desk = Suspect if hasattr(llm, "investigate") else None                     # 도구를 쓸 줄 아는 AI 일 때만. 대본(mock)은 전과 같다
    trace = Path(store.path).with_name("suspect_turns.jsonl") if hasattr(store, "path") else None      # 저장 파일 옆. 깃에 안 올라간다
    agent = PerLang(lambda l: NpcAgent(content._get(), memory._get(), llm, health=health, desk=desk, trace=trace))
    witness = PerLang(lambda l: Witness(store, first, llm, words, health, l))
    said = PerLang(lambda l: Said(content._get(), first, words))       # 짧은 낱말에 강한 모델을 같이 쓴다
    near = PerLang(lambda l: Near(days.shelf(content._get()), words))
    for kit in (agent, witness, said, near):
        kit._get()
    app = FastAPI(title="CRIME BOARD")
    app.add_middleware(LangHeader)
    app.include_router(witness_routes(witness))      # 「기억을 잃은 목격자」
    app.include_router(slot_routes(store, {"ipo": (lambda s: public_state(content._get(), s), memory), "village": (lambda s: public_state(village._get(), s), memory), "witness": (lambda s: witness.public(s), witness.memory)}))

    def load(sid: str) -> GameState:
        s = store.load(sid)
        if not s:
            raise HTTPException(404, tr("err.session"))
        days.heal(book(s), s)
        return s

    def now(s: GameState) -> Content:
        """이 판의 이 순간의 내용 (app/days.py)"""
        return days.at(book(s), s)

    def day_event(s: GameState, talking: bool = False) -> dict | None:
        """낮이 끝났나. 1일차는 부검 전화, 그 뒤는 다음 토막"""
        return rules.maybe_end_day(s, talking=talking) or ({"type": "beat"} if days.due(now(s), s) else None)

    def no_ap(kind: str):
        raise HTTPException(409, {"error": "no_ap", "message": tr("err.no_ap"), "kind": kind})

    @app.get("/api/ai")
    def ai():
        """AI 가 켜져 있나. 물어보기만 하고 AI 를 부르지는 않는다 (돈이 안 든다)"""
        return health.public()

    @app.post("/api/new")
    def new(req: NewReq | None = None):
        s = new_state(village._get() if req and req.case == "village" else content)
        s.phase = "day"
        if req and req.case == "village":
            s.clues, s.flags["case"] = [], "village"
            days.start(village._get(), s)
        store.save(s)
        return {"sid": s.sid, "state": public_state(book(s), s)}

    @app.get("/api/state")
    def state(sid: str):
        return {"state": public_state(book(s := load(sid)), s)}

    @app.post("/api/investigate")
    def investigate(req: InvestigateReq):
        s = load(req.sid)
        content = now(s)
        if req.object not in content.objects:
            raise HTTPException(404, tr("err.no_thing"))
        obj = content.objects[req.object]
        old = req.object in s.flags.setdefault("looked_day", {}) and s.flags.get("looked", {}).get(req.object) == content.marks.get(req.object, "")
        s.flags["looked_day"].setdefault(req.object, s.day)
        if content.days:
            s.flags.setdefault("looked", {})[req.object] = content.marks.get(req.object, "")
        if obj.get("clue") and obj["clue"] in s.clues:      # 이미 본 것은 공짜로 다시 본다
            res = {"text": obj["text"], "clue": None, "cost": 0}
        else:
            try:
                res = rules.investigate(s, content, req.object)
            except rules.NoAP:
                no_ap("investigate")
        then = obj.get("then")
        if old and isinstance(obj.get("again"), list):      # 다시 볼 때는 옆 사람이 말한다
            res["text"], then = "", obj["again"]
        elif old and obj.get("again"):
            res["text"] = obj["again"]
        after = days.run(content, s, then)
        event = day_event(s)
        if obj.get("talk"):                                 # 문 안에 한 사람만 있다. 바로 말을 건다
            event = {"type": "talk", "npc": obj["talk"]}
        if obj.get("enter"):                                # 문: 들어가서 볼 장면
            days.enter(book(s), s, obj["enter"])
            event = {"type": "scene"}
        store.save(s)
        clue = content.clues[res["clue"]] | {"id": res["clue"]} if res["clue"] else None
        return {"text": res["text"], "name": obj.get("name", ""), "clue": clue, "cost": res["cost"], "after": after, "event": event,
                "state": public_state(content, s)}

    @app.post("/api/talk")
    def talk(req: TalkReq):
        s = load(req.sid)
        content = now(s)
        if req.npc not in content.characters:
            raise HTTPException(404, tr("err.no_person"))
        ch = content.characters[req.npc]
        req.present = lie_of(content, s, req.npc, req.present)
        for given in (req.present, req.share):
            if given and given.get("clue") not in s.clues:
                raise HTTPException(400, tr("err.not_clue"))
        fixed = ch.get("present", {}).get(req.present["clue"]) if req.present else None
        if isinstance(fixed, dict) and "lie" in fixed:      # 어느 증언에 맞대든 이 거짓말이 깨진다. 이미 깨졌으면 else
            left = next((l for l in fixed["lie"] if l not in s.npc[req.npc].contradicted and rules.lie_open(content.lie(req.npc, l), s, req.npc)), None)
            req.present, fixed = {**req.present, "lie_id": left} if left else req.present, None if left else fixed.get("else")
        breaks = bool(req.present) and rules.check_present(content, req.npc, req.present.get("lie_id"), req.present["clue"], s)["contradiction"]
        text, topic = (req.text or "").strip()[:200], req.choice
        shown = req.present or req.share
        held = ch.get("hold", {}).get(shown["clue"]) if shown else days.barred(ch, text)
        if held:                                      # 지금은 못 내미는 증거, 못 꺼내는 말. 아무것도 안 쓴다
            return scripted(content, s, ch, days.run(content, s, held))
        if shown and shown["clue"] not in (seen := s.flags.setdefault("shown", {}).setdefault(req.npc, [])):
            seen.append(shown["clue"])                # 이 사람이 본 증거. 나중에 스스로 다시 떠올릴 수 있다
        had = (s.ap, s.talk_session and dict(s.talk_session), s.interro and dict(s.interro))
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
        if req.present and not breaks and fixed:      # 대답이 정해진 증거
            after = days.run(content, s, fixed, name=req.npc)
            s.npc[req.npc].history += [{"who": tr("player.ipo.me"), "text": tr("npc.line.present")}] + [{"who": r["who"], "text": r["text"]} for r in after if r["id"] == req.npc]
            return scripted(content, s, ch, after)
        nearby = [] if interro else [n for n in req.nearby if n in content.characters and n != req.npc]
        spent = agent.spent(s)
        if text and not topic and (spent or not health.on):      # AI 가 꺼져 있거나 이 판의 횟수를 다 썼으면 친 말과 가장 가까운 화제의 대본으로 답한다
            topic = extras.nearest(text, [t for t in ch["topics"] if unlocked(t, s)], witness.memory)
        out = agent.run(s, req.npc, player_text=text, topic=topic, present=req.present,
                        share=req.share, nearby=nearby, room=req.room if interro else None,
                        think=SCRIPT.reply if spent or s.beat and (topic or not text) else None)      # 2일차부터 AI 는 직접 친 말에만 답한다
        if out.get("failed"):                         # 답을 못 들었다. 질문 횟수도 행동력도 쓰지 않은 것으로
            used, s = s.flags.get("ai_calls"), load(req.sid)
            if used:                                  # 그래도 AI 를 부른 횟수는 남긴다
                s.flags["ai_calls"] = used
                store.save(s)
            return {**out, "ai": health.public(), "choices": open_topics(ch, s), "event": None, "state": public_state(content, s)}
        if out.pop("free", False):                    # 정해 둔 대사로 때웠다. 말은 남기고 질문 횟수만 돌려준다
            s.ap, s.talk_session, s.interro = had
        follow = None
        if topic and topic not in (asked := s.flags.setdefault("asked", {}).setdefault(req.npc, [])):
            asked.append(topic)
            follow = next((t.get("then") for t in ch["topics"] if t["id"] == topic), None)      # 뒤따르는 말은 처음 물었을 때만
        if out["contradiction"]:
            lie = content.lie(req.npc, req.present["lie_id"]) or {}
            follow = lie.get("then", {})
            if lie.get("quiet"):                      # 깨질 때 하는 말이 then 에 다 있다
                out["line"] = None
            follow = follow.get(req.present["clue"], follow.get("default"))
        after = days.run(content, s, follow, name=req.npc)
        content = now(s)
        event = day_event(s, talking=True)
        store.save(s)
        return {**out, "ai": health.public(), "choices": open_topics(content.characters[req.npc], s), "after": after,
                "event": event, "state": public_state(content, s)}

    def scripted(content: Content, s: GameState, ch: dict, after: list[dict]) -> dict:
        """AI 를 부르지 않는, 대본에 적힌 대답"""
        event = day_event(s, talking=True)
        store.save(s)
        return {"line": None, "after": after, "emotion": s.npc[ch["id"]].emotion, "panel": None, "new_testimonies": [], "contradiction": False,
                "ai": health.public(), "choices": open_topics(now(s).characters[ch["id"]], s), "event": event, "state": public_state(content, s)}

    @app.post("/api/extra")
    def extra(req: ExtraReq):
        """조연과의 대본 대화. 행동력을 쓰지 않는다."""
        s = load(req.sid)
        content = now(s)
        if req.npc not in content.extras:
            raise HTTPException(404, tr("err.no_person"))
        if req.present and req.present.get("clue") not in s.clues:
            raise HTTPException(400, tr("err.not_clue"))
        req.present = lie_of(content, s, req.npc, req.present)
        text = (req.text or "").strip()[:200]
        topic = req.topic or (extras.guess(content, s, req.npc, text, witness.memory) if text else None)
        try:
            out = extras.talk(content, s, req.npc, topic=topic, present=req.present, text=text)
        except KeyError:
            raise HTTPException(400, tr("err.no_topic"))
        after = days.run(content, s, out.pop("then"), name=req.npc)
        go = out.pop("enter", None)
        if go:
            days.enter(book(s), s, go)
        content = now(s)
        event = {"type": "scene"} if go else day_event(s) if s.beat else None
        store.save(s)
        return {**out, "topics": extras.topics(content, s, req.npc), "after": after, "event": event, "state": public_state(content, s)}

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
        if req.npc not in ((days.beat(book(s), s) or {}).get("people") or content.characters):
            raise HTTPException(409, {"error": "not_night", "message": tr("err.no_person")})
        s.interrogated[str(s.day)] = req.npc
        s.interro = {"npc": req.npc, "left": INTERRO_QUESTIONS}
        rules.autopsy_report(s)
        store.save(s)
        return {"state": public_state(book(s), s)}

    @app.post("/api/interrogate/end")
    def interrogate_end(req: SidReq):
        s = load(req.sid)
        s.interro = None
        store.save(s)
        return {"state": public_state(book(s), s)}

    @app.post("/api/search")
    def do_search(req: SearchReq):
        s = load(req.sid)
        content = now(s)
        q = req.query.strip()
        if not q:
            raise HTTPException(400, tr("err.no_query"))
        free = is_free(content, s, q)
        if not free and s.searches_left <= 0:
            raise HTTPException(409, {"error": "no_search", "message": tr("err.no_search")})
        found, heard = search(content, memory, s, q, near), said.find(s.model_copy(update={"testimonies": days.noted(content, s)}), q)
        if (found or heard) and not free:             # 하나도 못 찾은 검색에는 횟수를 쓰지 않는다
            s.searches_left -= 1
            s.flags.setdefault("searched", []).append(q)
        store.save(s)
        return {"results": found, "said": heard, "free": free, "meant": None if found else near.meant(q), "state": public_state(content, s)}

    @app.post("/api/open_doc")
    def open_doc(req: DocReq):
        s = load(req.sid)
        content = now(s)
        d = content.doc(req.doc)
        if not d:
            raise HTTPException(404, tr("err.no_doc"))
        if not is_open(d, s):
            return {"doc": {k: d[k] for k in ("id", "title", "type", "date", "unlock")} | {"locked": True},
                    "clue": None, "related": [], "state": public_state(content, s)}
        new = rules.add_clue(s, d.get("clue"))
        event = day_event(s, talking=True) if s.beat else None
        store.save(s)
        clue = content.clues[d["clue"]] | {"id": d["clue"]} if new else None
        return {"doc": d | {"locked": False}, "clue": clue, "related": related(content, s, d), "event": event,
                "state": public_state(content, s)}

    @app.post("/api/warrant")
    def warrant(req: DocReq):
        s = load(req.sid)
        content = now(s)
        d = content.doc(req.doc)
        if not d or d.get("unlock") != "warrant":
            raise HTTPException(400, tr("err.no_warrant"))
        if d["id"] not in s.warrants:
            try:
                rules.spend(s, "warrant")
            except rules.NoAP:
                no_ap("warrant")
            s.warrants.append(d["id"])
        event = day_event(s, talking=True)      # 노트북은 대화 중에도 열린다
        store.save(s)
        return {"event": event, "state": public_state(content, s)}

    # ------------------------------------------------------------------ 2일차부터 결말까지 (app/days.py)
    def stuck():
        raise HTTPException(409, {"error": "stuck", "message": tr("err.stuck")})

    @app.post("/api/next")
    def forward(req: NextReq):
        """다음 토막으로. 1일차가 끝났을 때, 장면을 다 봤을 때, 돌아다니다 경찰서로 돌아갈 때"""
        s = load(req.sid)
        if (req.at or "") == s.beat:
            if not s.beat and s.phase == "evening":
                rules.autopsy_report(s)              # 심문을 안 했으면 부검 결과가 아직 수첩에 없다
            try:
                days.forward(now(s), s)
            except days.Stuck:
                stuck()
            store.save(s)
        return {"state": public_state(book(s), s)}

    @app.post("/api/beat")
    def play(req: SidReq):
        """장면을 다음 물음까지 한 토막. 보여 주기만 하고 적지는 않는다. 도중에 껐다 켜면 같은 줄부터 다시 나온다"""
        s = load(req.sid)
        try:
            pic = days.scenery(now(s), s)
            lines, ask = days.play(now(s), s)
        except days.Stuck:
            stuck()
        return {"lines": lines, "ask": days.question(now(s), s, ask), "pic": pic, "state": public_state(book(s), s)}

    @app.post("/api/answer")
    def reply(req: AnswerReq):
        s = load(req.sid)
        try:
            out = days.answer(now(s), s, req.at, req.pick)
        except days.Stuck:
            stuck()
        except KeyError:
            raise HTTPException(400, tr("err.not_clue"))
        store.save(s)
        return {**out, "state": public_state(book(s), s)}

    @app.post("/api/rewind")
    def rewind(req: SidReq):
        """나쁜 결말 뒤에 마지막 밤의 처음으로"""
        s = load(req.sid)
        try:
            s = days.rewind(book(s), s)
        except days.Stuck:
            stuck()
        store.save(s)
        return {"state": public_state(book(s), s)}

    @app.post("/api/final")
    def final(req: FinalReq):
        """지목: 봉투에 이름과 증거를 넣고 닫는다"""
        s = load(req.sid)
        try:
            out = days.final(now(s), s, req.do, name=req.name, slot=req.slot, clue=req.clue)
        except days.Stuck:
            stuck()
        except KeyError:
            raise HTTPException(400, tr("err.not_clue"))
        store.save(s)
        return {**out, "state": public_state(book(s), s)}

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
