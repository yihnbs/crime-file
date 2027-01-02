"""FastAPI 서버: 게임 API + 프런트엔드 정적 파일.

실행: cd game/backend && uvicorn app.main:app --port 8000
"""
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import closing, days, dig, extras, hear, jian, lives, lookback, moves, records, rise, rules, rumor, slips, village_minds, weave
from .content import Content, load_content, load_village
from .lang import BASE, LangHeader, PerLang, read, tr
from .lang import now as lang_now
from .llm import Health, MockLLM, get_llm
from .mind import mind_routes
from .memory import FastEmbedder, Memory
from .npc_agent import GAME_CALLS, NpcAgent, Player
from .remark import remark
from .search import Near, Said, is_open, related, search
from .slots import slot_routes
from .state import GameState, Store, new_state
from .suspect import Suspect
from .witness import WORD_MODEL, Witness, witness_routes

ROOT = Path(__file__).resolve().parents[2]          # game/
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
SCRIPT = MockLLM()                 # 정해진 대사로 답하는 것. AI 를 부르지 않는다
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
    slip: str | None = None           # 들은 말실수를 짚는다 (app/slips.py)
    reply: int | None = None          # 이어지는 대화(app/weave.py)에서 고른 내 말. choice 와 같이 온다


class ExtraReq(SidReq):
    npc: str
    topic: str | None = None
    text: str | None = None           # 직접 친 말
    present: dict | None = None       # {"clue": id, "lie_id": id | None}
    reply: int | None = None          # 이어지는 대화에서 고른 내 말. topic 과 같이 온다


class MoveReq(SidReq):
    npc: str
    near: list[str] = []


class InterroReq(SidReq):
    npc: str


class SearchReq(SidReq):
    query: str


class DocReq(SidReq):
    doc: str


class NextReq(SidReq):
    at: str | None = None             # 화면이 지금 있다고 아는 토막. 끊겼다가 두 번 온 부름으로 두 칸 가지 않게
    met: str | None = None            # 말을 건 사람. 그 대화가 다음 장면인 토막에서만 쓴다


class AnswerReq(SidReq):
    at: int                           # 몇 번째 줄의 물음인가
    pick: int | str                   # 고른 답의 번호, 또는 내민 단서


class QuizReq(SidReq):
    scene: str
    at: int                           # 대본의 몇 번째 줄인가
    pick: int


class BackReq(SidReq):
    to: Literal["check", "dawn"] = "dawn"      # 마지막 자동 저장 · 오늘 처음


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
            for t in ch["topics"] if unlocked(t, s) and not (days.stale(s, ch["id"], t["id"]) and not unsaid(ch, t["id"], s))]


def unsaid(ch: dict, topic: str, s: GameState) -> bool:
    """이 화제에 아직 안 한 말이 남았나"""
    npc, noted = s.npc[ch["id"]], {x for t in s.testimonies for x in (t.id, t.lie_id)}
    return any(f.get("topic") == topic and f["id"] not in npc.revealed and rules._revealable(f, s, ch["id"]) for f in ch["facts"]) \
        or any(l["topic"] == topic and l["id"] not in noted and l["id"] not in npc.contradicted and rules.lie_open(l, s, ch["id"]) for l in ch["lies"])


def met(content: Content, s: GameState) -> list[str]:
    """한 번이라도 얘기해 본 사람"""
    return [n for n, v in s.npc.items() if v.history] + s.flags.get("met", [])


def callers(content: Content, s: GameState) -> list[str]:
    """머리 위에 말풍선을 띄울 사람: 아직 안 누른 물음이 남았다. 무엇인지는 안 알려 준다. 문지호는 정해진 대화만 한다"""
    asks = {n: open_topics(ch, s) for n, ch in content.characters.items()} | {n: extras.topics(content, s, n) for n in content.extras if n != "jiho"}
    return [n for n, rows in asks.items() if any(not t["heard"] for t in rows) or jian.left(s, n)]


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
        return tr("ipo.lead.people")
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
    slip = lambda t: {"slip": "use" if (x := slips.usable(t.npc, s)) and x["id"] == t.id else "kept"} if slips.is_slip(t.id) else {}      # noqa: E731  use: 대화하다 짚을 수 있다
    return [{"id": t.id, "npc": t.npc, "text": t.text, "broken": broken(t)} | slip(t) for t in days.noted(content, s)]


def can_interrogate(s: GameState) -> bool:
    return s.phase == "evening" and str(s.day) not in s.interrogated


def enough(content: Content, s: GameState) -> str:
    """낮에 얼마나 했나. '' 꼭 할 것이 남았다 · 'ready' 꼭 할 것은 다 했다 (마을은 말풍선이 남은 사람이 있다) · 'all' 물을 것과 얻을 것까지 다 했다.
    'all' 은 깰 수 있는 거짓말까지 다 깬 때다. 아무것도 안 나오는 물건과 노트북은 안 친다. 무엇이 남았는지는 화면에 안 보낸다"""
    if not days.ready(content, s):
        return ""
    b = days.beat(content, s) or {}
    if s.flags.get("case") == "village":                              # 마을은 꼭 할 것을 다 하면 저절로 넘어간다. 갈 곳이 하나뿐이던 때(go)는 말없이 넘긴다
        if b.get("kind") != "free":
            return ""
        return "go" if len(b["must"]) == 1 else "ready" if callers(content, s) else "all"
    stand = {**{n: "office" for n in content.characters}, **{n: x["place"] for n, x in content.extras.items()}}
    for place, m in (content.stage or {}).items():                    # 날마다 달라지는 자리
        for p in m.get("npcs", []) + m.get("extras", []):
            if p.get("gone"):
                stand.pop(p["id"], None) if stand.get(p["id"]) == place else None
            elif "x" in p:
                stand[p["id"]] = place
    open_ = lambda place: not b.get("places") or place in b["places"]      # noqa: E731
    asks = [t for n, place in stand.items() if n != "jiho" and open_(place)      # 문지호는 서버실에서 정해진 대화만 한다
            for t in (open_topics(content.characters[n], s) if n in content.characters else extras.topics(content, s, n))]
    things = [o for o in content.objects.values() if o.get("clue") and open_(o.get("place"))]
    for t in days.noted(content, s):                                 # 가진 증거로 깰 수 있는 거짓말이 남았으면 저절로 안 넘긴다
        n, suspect = t.npc, t.npc in content.characters
        if not t.lie_id or n not in stand or not open_(stand[n]) or t.lie_id in (s.npc[n].contradicted if suspect else s.flags.get("xbroken", {}).get(n, [])):
            continue
        lie = content.lie(n, t.lie_id) if suspect else next((x for x in content.extras[n].get("lies", []) if x["id"] == t.lie_id), None)
        if lie and set(lie.get("contradicted_by", [])) & set(s.clues) and (not suspect or rules.lie_open(lie, s, n)):
            return "ready"
    return "all" if all(t["heard"] for t in asks) and all(o["clue"] in s.clues for o in things) else "ready"


def let_go(thing: str | None) -> list[dict]:
    """보여 달라는 것을 치워 버렸다. 수첩에 남고 (records.py), 형사는 더 묻지 않기로 한다"""
    return [{"id": "me", "who": "", "text": tr("put_away.me", thing=thing)}] if thing else []


def room_hint(content: Content, s: GameState) -> str:
    """심문실에서 힌트를 눌렀다. 이 사람이 한 말 가운데 걸리는 것 → 그 말에 들이밀 증거 → 아직 안 물은 것 차례로, 한 번에 하나"""
    npc, told = s.interro["npc"], s.flags.setdefault("hinted", {})
    for t in days.noted(content, s):
        lie = content.lie(npc, t.lie_id) if t.npc == npc and t.lie_id else None
        if not lie or t.lie_id in s.npc[npc].contradicted or not rules.lie_open(lie, s, npc):
            continue
        have = next((c for c in lie["contradicted_by"] if c in s.clues), None)
        n = told.get(t.lie_id, 0)
        if n and not have:                                       # 깰 증거가 없는 말은 한 번만 짚는다
            continue
        told[t.lie_id] = n + 1
        return tr("hint.room.show", clue=days.clue_text(content, s, have)["name"]) if n else tr("hint.room.doubt", said=t.text)
    ask = next((t for t in open_topics(content.characters[npc], s) if not t["heard"] and f"ask:{npc}:{t['id']}" not in told), None)
    if ask:
        told[f"ask:{npc}:{ask['id']}"] = 1                      # 직접 친 말로 이미 물었을 수 있다. 화제마다 한 번만 말한다
        return tr("hint.room.ask", what=ask["label"])
    return tr("hint.room.any" if set(s.clues) - set(s.flags.get("shown", {}).get(npc, [])) else "hint.room.done")


def public_state(content: Content, s: GameState) -> dict:
    """화면에 보내는 상태. 인물의 비밀, 생각 로그, 어느 증언이 거짓말인지는 빼고 보낸다."""
    days.heal(content, s)
    content = days.at(content, s)
    return {
        "sid": s.sid, "day": s.day, "phase": s.phase,
        "searched": s.flags.get("searched", []), "read": [{k: d[k] for k in ("id", "title", "type")} for d in map(content.doc, s.flags.get("read", [])) if d],      # 노트북의 지난 기록. 뒤가 새것이다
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
        "met": met(content, s), "calls": callers(content, s), "lead": lead(content, s), "enough": enough(content, s),
        "interro": s.interro, "can_interrogate": can_interrogate(s), "pages": records.public(content, s),
        **days.public(content, s), "lives": s.lives, **(village_people(content) if s.flags.get("case") == "village" else {}),
    }


def village_people(content: Content) -> dict:
    """「수상한 마을」의 사람들. 화면은 이 사건인 것을 여기서 안다"""
    return {"case": "village", "people": {n: {"name": x["name"], "role": x["role"], "met": True} for n, x in content.extras.items()}}


def create_app(content: Content | None = None, store: Store | None = None, memory: Memory | None = None,
               llm=None, words=None, show_mind: bool = False) -> FastAPI:
    """show_mind: 시연용 「AI 생각 과정」(app/mind.py)을 켠다. words: 짧은 낱말에 강한 임베딩. 안 주면 memory 를 넘겨받았을 때(시험)는 그 임베딩을 같이 쓰고, 아니면 모델을 읽는다"""
    load_dotenv(ROOT / ".env")
    base = content or load_content()
    store = store or Store(BACKEND / "data" / "game.db")
    words = words or (memory.embedder if memory else FastEmbedder(WORD_MODEL))
    first = memory or Memory(days.shelf(base), FastEmbedder(), path=str(BACKEND / "data" / "chroma"))
    llm = llm or get_llm()
    health = getattr(llm, "health", Health)(llm)
    # 아래는 언어마다 하나씩이다. 모델과 DB 는 같이 쓰고, 글만 다르다. 한국어가 아닌 것은 처음 쓰일 때 만든다
    content = PerLang(lambda l: base if l == BASE else load_content(l))
    village = PerLang(load_village)
    book = lambda s: (village if s.flags.get("case") == "village" else content)._get()      # noqa: E731  (이 판의 사건)
    memory = PerLang(lambda l: first if l == BASE else Memory(days.shelf(content._get()), first.embedder, client=first.client))
    desk = Suspect if hasattr(llm, "investigate") else None                     # 도구를 쓸 줄 아는 AI 일 때만. 대본(mock)은 전과 같다
    trace = Path(store.path).with_name("suspect_turns.jsonl") if hasattr(store, "path") else None      # 저장 파일 옆. 깃에 안 올라간다
    agent = PerLang(lambda l: NpcAgent(content._get(), memory._get(), llm, health=health, desk=desk, trace=trace))
    witness = PerLang(lambda l: Witness(store, first, llm, words, health, l, trace))
    said = PerLang(lambda l: Said(content._get(), first, words))       # 짧은 낱말에 강한 모델을 같이 쓴다
    near = PerLang(lambda l: Near(days.shelf(content._get()), words))
    for kit in (agent, witness, said, near):
        kit._get()
    app = FastAPI(title="WHO LIED?")
    app.add_middleware(jian.OwnWords, check=lambda: desk and health.on and health.state != "lost")      # 끊긴 동안에는 단추로 들을 수 있게
    app.add_middleware(LangHeader)
    if show_mind and trace:
        app.include_router(mind_routes(trace, first.embedder, lambda: {n: x["name"] for c in (base, village._get()) for n, x in [*c.characters.items(), *c.extras.items()]}))
    app.include_router(witness_routes(witness))      # 「기억을 잃은 목격자」
    app.include_router(slot_routes(store, {"ipo": (lambda s: public_state(content._get(), s), memory), "village": (lambda s: public_state(village._get(), s), memory), "witness": (lambda s: witness.public(s), witness.memory)}))

    def load(sid: str, dead: bool = False) -> GameState:
        """dead: 생명칸이 0 이 된 판도 연다. 보통은 되돌리기 전에 아무것도 못 한다"""
        s = store.load(sid)
        if not s:
            raise HTTPException(404, tr("err.session"))
        if lives.over(s) and not dead:
            raise HTTPException(409, {"error": "over", "message": tr("err.over")})
        days.heal(book(s), s)
        return s

    def now(s: GameState) -> Content:
        """이 판의 이 순간의 내용 (app/days.py)"""
        return days.at(book(s), s)

    def day_event(s: GameState) -> dict | None:
        """이야기가 끌고 가는 때인가. 상장 전야는 저절로 안 넘어간다: 꼭 할 것을 다 하고 단추를 눌러야 한다 (days.ready)"""
        return {"type": "beat"} if days.due(now(s), s) else None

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
        lives.morning(s)
        store.save(s)
        return {"sid": s.sid, "state": public_state(book(s), s)}

    @app.get("/api/state")
    def state(sid: str):
        return {"state": public_state(book(s := load(sid, dead=True)), s)}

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
            res = {"text": obj["text"], "clue": None}
        else:
            try:
                res = rules.investigate(s, content, req.object)
            except rules.Spent:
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
        return {"text": res["text"], "name": obj.get("name", ""), "clue": clue, "after": after, "event": event,
                "state": public_state(content, s)}

    @app.post("/api/talk")
    def talk(req: TalkReq):
        s = load(req.sid)
        content = now(s)
        if req.npc not in content.characters:
            raise HTTPException(404, tr("err.no_person"))
        ch = content.characters[req.npc]
        if req.slip:
            x = slips.usable(req.npc, s)
            if not x or x["id"] != req.slip:
                stuck()
            slips.point(x["id"], req.npc, s)
            after = days.run(content, s, x["then"], name=req.npc)
            s.npc[req.npc].history += [{"who": ch["name"] if r["id"] == req.npc else tr("player.ipo.me"), "text": r["text"]} for r in after]
            return scripted(content, s, ch, after)
        req.present = lie_of(content, s, req.npc, req.present)
        for given in (req.present, req.share):
            if given and given.get("clue") not in s.clues:
                raise HTTPException(400, tr("err.not_clue"))
        woven = weave.Talk("talks", s, req.npc, req.choice, lambda w: days.holds(w, s)) if req.choice and not (req.text or req.present or req.share) else None
        if req.reply is not None and not (woven and woven.waits(req.reply)):
            stuck()
        fixed = ch.get("present", {}).get(req.present["clue"]) if req.present else None
        if isinstance(fixed, dict) and "lie" in fixed:      # 어느 증언에 맞대든 이 거짓말이 깨진다. 이미 깨졌으면 else
            left = next((l for l in fixed["lie"] if l not in s.npc[req.npc].contradicted and rules.lie_open(content.lie(req.npc, l), s, req.npc)), None)
            req.present, fixed = {**req.present, "lie_id": left} if left else req.present, None if left else fixed.get("else")
        breaks = bool(req.present) and rules.check_present(content, req.npc, req.present.get("lie_id"), req.present["clue"], s)["contradiction"]
        aimed = (req.present or {}).get("lie_id")
        wrong = bool(aimed) and not breaks and aimed not in s.npc[req.npc].contradicted and rules.lie_open(content.lie(req.npc, aimed), s, req.npc)      # 거짓말에 맞대 봤는데 안 맞는다
        text, topic = (req.text or "").strip()[:200], req.choice
        shown = req.present or req.share
        held = ch.get("hold", {}).get(shown["clue"]) if shown else days.barred(ch, text)
        if held:                                      # 지금은 못 내미는 증거, 못 꺼내는 말. 아무것도 안 쓴다
            return scripted(content, s, ch, days.run(content, s, held))
        if shown and shown["clue"] not in (seen := s.flags.setdefault("shown", {}).setdefault(req.npc, [])):
            seen.append(shown["clue"])                # 이 사람이 본 증거. 나중에 스스로 다시 떠올릴 수 있다
        had = (s.talk_session and dict(s.talk_session), s.interro and dict(s.interro))
        interro = req.room == "interrogation"
        if interro:
            if not s.interro or s.interro["npc"] != req.npc:
                raise HTTPException(409, {"error": "no_interro", "message": tr("err.no_interro")})
            if (req.text or req.choice or req.share or req.present) and req.reply is None:      # 이어지는 대화는 처음 고를 때만 질문 하나
                if s.interro["left"] <= 0:
                    raise HTTPException(409, {"error": "no_q", "message": tr("err.no_q")})
                s.interro["left"] -= 1
        elif not req.present:
            if req.text or req.choice or req.share:
                try:
                    rules.once(s, f"t:{req.npc}")
                except rules.Spent:
                    no_ap("talk")
            s.talk_session = {"npc": req.npc}
        if breaks or shown and s.flags.get("shield") != req.npc:
            s.flags.pop("shield", None)
        if wrong:
            lives.lose(s)
        if req.present and not breaks and fixed:      # 대답이 정해진 증거
            after = days.run(content, s, fixed, name=req.npc)
            s.npc[req.npc].history += [{"who": tr("player.ipo.me"), "text": tr("npc.line.present", name=content.clues[req.present["clue"]]["name"])}] + [{"who": r["who"], "text": r["text"]} for r in after if r["id"] == req.npc]
            return scripted(content, s, ch, after)
        nearby = [] if interro else [n for n in req.nearby if n in content.characters and n != req.npc]
        if woven:
            return traded(content, s, ch, req, woven, nearby)
        spent = agent.spent(s)
        fact, alone = None, bool(text) and not topic and (spent or not health.on)
        if alone:      # AI 가 꺼져 있거나 이 판의 횟수를 다 썼으면, 친 말에 정말 맞는 증언이 있을 때만 대본으로 답하고 아니면 되묻는다
            topic, fact = hear.match(content, s, req.npc, text, [t for t in ch["topics"] if unlocked(t, s)]) or (None, None)
        knew = set(s.npc[req.npc].revealed)
        out = agent.run(s, req.npc, player_text=text, topic=topic, present=req.present,
                        share=req.share, nearby=nearby, room=req.room if interro else None, said=fact, blank=alone and not topic,
                        think=SCRIPT.reply if spent or (topic or not text) and (not shown or s.beat and breaks) else None)      # 첫인사와 화제 단추는 늘 대본이다. AI 는 직접 친 말과, 정해 둔 대답이 없는 증거에 답한다
        if out.get("failed"):                         # 답을 못 들었다. 질문 횟수를 쓰지 않은 것으로
            used, s = s.flags.get("ai_calls"), load(req.sid)
            if used:                                  # 그래도 AI 를 부른 횟수는 남긴다
                s.flags["ai_calls"] = used
                store.save(s)
            return {**out, "ai": health.public(), "choices": open_topics(ch, s), "event": None, "state": public_state(content, s)}
        if out.pop("free", False):                    # 정해 둔 대사로 때웠다. 말은 남기고 질문 횟수만 돌려준다
            s.talk_session, s.interro = had
        if req.choice and out["line"]:                # 화제 단추: 지금 나온 대답에 맞는 질문을 내가 먼저 한다
            fresh = [*out["new_testimonies"], *(set(s.npc[req.npc].revealed) - knew)]
            old = not fresh and req.choice in s.flags.get("asked", {}).get(req.npc, [])
            mine = weave.asked("asks", s, req.npc, ["again"] if old else [*fresh, req.choice], lambda w: days.holds(w, s))
            if mine:
                s.npc[req.npc].history[-2]["text"] = mine[0]
            lead = [] if req.choice in s.flags.get("asked", {}).get(req.npc, []) else weave.recall("asks", s, req.npc, req.choice, lambda w: days.holds(w, s))
            out |= {"line": None, "weave": lead + weave.between(mine, [{"who": req.npc, "text": out["line"], "face": out["emotion"], "noted": out["new_testimonies"]}])}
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
        records.asked(s, out.get("weave") or [{"noted": out["new_testimonies"]}], text)
        after = days.run(content, s, follow, name=req.npc) + let_go(out.pop("put_away", None))
        content = now(s)
        event = day_event(s)
        store.save(s)
        return {**out, "ai": health.public(), "choices": open_topics(content.characters[req.npc], s), "after": after, "dig": dig.found("ipo", req.npc, out.get("line") or "") if health.on and req.text else [],
                "event": event, "state": public_state(content, s)}

    def traded(content: Content, s: GameState, ch: dict, req: TalkReq, woven, nearby: list[str]) -> dict:
        """고른 화제를 주고받는 말로 (app/weave.py). AI 는 안 부른다. 사실과 거짓말은 한 줄로 답할 때와 똑같은 규칙을 거친다"""
        npc, ns, last, new = req.npc, s.npc[req.npc], {}, []

        def do(l):
            x = agent.can_say(s, npc, l.get("fact") or l.get("lie"), nearby)
            if not x:
                return []
            out = agent.run(s, npc, topic=x.get("topic") or req.choice, said=x["id"], exact=True, nearby=nearby, room=req.room, think=SCRIPT.reply)
            last.update(panel=out["panel"], emotion=out["emotion"])
            new.extend(out["new_testimonies"])
            return [{"who": npc, "text": out["line"], "face": out["emotion"], "noted": out["new_testimonies"]}]
        rows, ask = woven.step(req.reply, do)
        records.asked(s, rows)
        ns.history += [{"who": tr("player.ipo.me") if r["who"] == "me" else ch["name"], "text": r["text"]} for r in rows if r["who"] and "noted" not in r]
        ns.history[:] = ns.history[-12:]
        after = []
        if ask is None:                               # 다 들었다. 여기부터는 다른 화제와 같다
            if req.choice not in (asked := s.flags.setdefault("asked", {}).setdefault(npc, [])):
                asked.append(req.choice)
                after = days.run(content, s, next((t.get("then") for t in ch["topics"] if t["id"] == req.choice), None), name=npc)
        return scripted(content, s, ch, after) | {"weave": rows, "ask": ask, "new_testimonies": new, "emotion": last.get("emotion", ns.emotion), "panel": last.get("panel")}

    def scripted(content: Content, s: GameState, ch: dict, after: list[dict]) -> dict:
        """AI 를 부르지 않는, 대본에 적힌 대답"""
        event = day_event(s)
        store.save(s)
        return {"line": None, "after": after, "emotion": s.npc[ch["id"]].emotion, "panel": None, "new_testimonies": [], "contradiction": False,
                "ai": health.public(), "choices": open_topics(now(s).characters[ch["id"]], s), "event": event, "state": public_state(content, s)}

    @app.post("/api/extra")
    def extra(req: ExtraReq):
        """조연과의 대본 대화."""
        s = load(req.sid)
        content = now(s)
        if req.npc not in content.extras:
            raise HTTPException(404, tr("err.no_person"))
        if req.present and req.present.get("clue") not in s.clues:
            raise HTTPException(400, tr("err.not_clue"))
        req.present = lie_of(content, s, req.npc, req.present)
        text = (req.text or "").strip()[:200]
        woven = weave.Talk(weave.shelf(s), s, req.npc, req.topic, lambda w: days.holds(w, s)) if req.topic else None
        if req.reply is not None and not (woven and woven.waits(req.reply)):
            stuck()
        own = bool(desk and text and village_minds.able(s, req.npc) and s.flags.get("ai_calls", 0) < GAME_CALLS)      # 스스로 답할 수 있으면 비슷한 화제로 넘겨짚지 않는다
        topic = req.topic or (extras.guess(content, s, req.npc, text, None if own else witness.memory) if text and not (own and jian.about(s, req.npc, text)) else None)
        if own and not req.topic and topic in s.flags.get("heard", {}).get(req.npc, []):      # 이미 들려준 얘기를 통째로 또 하지 않는다. 그 얘기를 아는 AI 가 물은 것에만 답한다
            topic = None
        aimed = next((l for l in content.extras[req.npc].get("lies", []) if req.present and l["id"] == req.present.get("lie_id")), None)
        broke = aimed and aimed["id"] in s.flags.get("xbroken", {}).get(req.npc, [])
        who = Player("village" if s.flags.get("case") == "village" else "ipo", small=True)
        said, tried = None, False      # 아는 화제가 아닌, 직접 친 말: AI 가 켜져 있으면 그 사람이 스스로 답한다 (app/village_minds.py). 한국어만
        if own and not topic and not req.present:
            tried = True
            said = village_minds.answer(content, s, req.npc, text, first, llm, who, health, trace)
            topic = None if said else extras.guess(content, s, req.npc, text, witness.memory)
        clue = (req.present or {}).get("clue")
        if desk and clue and (not aimed or broke) and (clue not in content.extras[req.npc]["present"] or clue in s.flags.get("showed", {}).get(req.npc, [])) and village_minds.able(s, req.npc) and s.flags.get("ai_calls", 0) < GAME_CALLS:      # 정해 둔 대답이 없는 증거: 잘 모르겠다고 하지 않고, 제가 아는 것을 뒤져 보고 답한다
            tried, seen = True, days.clue_text(content, s, clue)
            said = village_minds.answer(content, s, req.npc, tr("npc.line.shown", name=seen["name"], text=seen["text"]), first, llm, who, health, trace)
        try:
            out = said or (extras.trade(content, s, req.npc, topic, woven, req.reply) if woven else extras.answer(content, s, req.npc, topic) if req.topic
                           else extras.talk(content, s, req.npc, topic=topic, present=req.present, text=text))
        except KeyError:
            raise HTTPException(400, tr("err.no_topic"))
        if desk and village_minds.able(s, req.npc) and (topic or clue) and not said:
            village_minds.heard(s, req.npc, content.extras[req.npc]["name"], who.me, text or (tr("w.showed", name=days.clue_text(content, s, clue)["name"]) if clue else None), out.get("weave") or out["lines"] or out["then"][:1])
        if clue and out["lines"] and clue not in (shown := s.flags.setdefault("showed", {}).setdefault(req.npc, [])):      # 같은 것을 또 내밀면 같은 말을 되풀이하지 않고 AI 가 이어서 답한다
            shown.append(clue)
        if aimed and not broke and not out["contradiction"] and not out["new_testimonies"] and not out["then"] and "enter" not in out:      # 거짓말에 맞대 봤는데 안 맞는다
            lives.lose(s)
        records.asked(s, out.get("weave") or [{"noted": out["new_testimonies"]}], text)
        told = " ".join(r if isinstance(r, str) else r["text"] for r in (out.get("weave") or out["lines"]) if isinstance(r, str) or r.get("who") == req.npc)
        after = days.run(content, s, out.pop("then"), name=req.npc) + let_go(out.pop("put_away", None)) + (days.run(content, s, jian.catch(s, req.npc, told)) if said or topic == jian.ID else [])
        go = out.pop("enter", None)
        if go:
            days.enter(book(s), s, go)
        content = now(s)
        event = {"type": "scene"} if go else day_event(s)
        store.save(s)
        return {**out, "topics": extras.topics(content, s, req.npc), "after": after, "event": event, "state": public_state(content, s), "dig": dig.found("village" if s.flags.get("case") == "village" else "ipo", req.npc, told) if said else [], **({"ai": health.public()} if tried else {}),
                "typed": bool(desk and health.on and village_minds.able(s, req.npc) and s.flags.get("ai_calls", 0) < GAME_CALLS)}      # 정해진 말만 할 수 있으면 화면이 말 치는 칸을 안 내놓는다

    waiting: dict[str, dict] = {}                     # 인물이 스스로 정한 일 {판: 정한 것}. 화면이 받아 갈 때 판에 적는다 (app/moves.py)

    @app.post("/api/move")
    def move(req: MoveReq):
        """방금 얘기한 사람이 뒤에서 무엇을 할지 정한다. 오기로 했으면 누가 오는지만 알려 준다"""
        s = load(req.sid)
        content = now(s)
        if req.npc not in content.characters and req.npc not in content.extras:
            raise HTTPException(404, tr("err.no_person"))
        waiting.pop(req.sid, None)
        x = moves.decide(moves.side(content, s), req.npc, req.near, llm, health, memory)
        if x:
            waiting[req.sid] = x
        return {"who": x["to"] if x and x.get("line") else None, "some": bool(x), "ai": health.public()}

    @app.post("/api/move/take")
    def move_take(req: SidReq):
        x = waiting.pop(req.sid, None)
        if not x:
            return {"who": None}
        s = load(req.sid)
        content = now(s)
        got = moves.take(moves.side(content, s), x, memory)
        store.save(s)
        return {**(got or {"who": None}), "state": public_state(content, s)}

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
        found, heard = search(content, memory, s, q, near), said.find(s.model_copy(update={"testimonies": days.noted(content, s)}), q)
        if found or heard:                            # 하나도 못 찾은 검색은 기록에 안 남긴다
            s.flags["searched"] = [w for w in s.flags.get("searched", []) if w != q] + [q]
        store.save(s)
        return {"results": found, "said": heard, "meant": None if found else near.meant(q), "state": public_state(content, s)}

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
        s.flags["read"] = [i for i in s.flags.get("read", []) if i != d["id"]] + [d["id"]]
        new = rules.add_clue(s, d.get("clue"))
        event = day_event(s)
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
                rules.once(s, f"w:{d['id']}")
            except rules.Spent:
                no_ap("warrant")
            s.warrants.append(d["id"])
        event = day_event(s)
        store.save(s)
        return {"event": event, "state": public_state(content, s)}

    # ------------------------------------------------------------------ 2일차부터 결말까지 (app/days.py)
    def stuck(why: str = ""):
        raise HTTPException(409, {"error": "stuck", "message": why or tr("err.stuck")})

    @app.post("/api/end_day")
    def end_day(req: SidReq):
        """1일차에 「경찰서로 돌아간다」를 눌렀다. 두 번 불러도 한 번만 넘어간다"""
        s = load(req.sid)
        if s.phase == "day" and not s.beat:
            if not days.ready(now(s), s):
                stuck(days.refusal(now(s)))
            rules.end_day(s)
            lives.before(s)                          # 부검 전화에서 물음이 나온다. 거기서 0 이 되면 전화를 다시 받는다
            store.save(s)
        return {"event": {"type": "autopsy"} if s.phase == "evening" and not s.beat else None, "state": public_state(book(s), s)}

    @app.post("/api/remark")
    def day_remark(req: SidReq):
        """하루 끝 화면의 형사 한마디 (app/remark.py). 하루에 한 번만 짓는다"""
        s = load(req.sid)
        if s.phase != "evening" or s.flags.get("case") == "village":
            stuck()
        return {"text": remark(store, load, now, req.sid, llm, health), "ai": health.public()}

    @app.post("/api/close")
    def close_day(req: SidReq):
        """하루 마감 화면이 떴다. 그동안 인물끼리 이야기한다 (app/closing.py). 무슨 말을 했는지는 돌려주지 않는다"""
        s = load(req.sid)
        b = days.beat(book(s), s)
        if not b or b["kind"] != "close":
            stuck()
        closing.talk(store, load, req.sid, b, days.people(now(s)), llm, health)
        return {"ok": True, "ai": health.public()}

    @app.post("/api/lookback")
    def look_back(req: SidReq):
        """결말 뒤의 되돌아보기 (app/lookback.py). 결말을 본 판에만 준다. 보여 줄 것이 없으면 null"""
        s = load(req.sid)
        b = days.beat(book(s), s)
        if not b or b["kind"] != "end":
            stuck()
        return {"look": lookback.look(now(s), s)}

    @app.post("/api/quiz")
    def quiz(req: QuizReq):
        """전화 대본 속의 물음 (scenes.json 의 ask). 무엇이 맞는지는 여기서만 안다"""
        s = load(req.sid)
        rows = content.scenes.get(req.scene, [])
        opts = rows[req.at].get("ask", []) if 0 <= req.at < len(rows) else []
        if not 0 <= req.pick < len(opts):
            raise HTTPException(404)
        if not (ok := bool(opts[req.pick].get("ok"))):
            lives.lose(s)
            store.save(s)
        return {"ok": ok, "lines": opts[req.pick]["then"], "state": public_state(book(s), s)}

    @app.post("/api/back")
    def go_back(req: BackReq):
        """생명칸이 0 이 된 뒤에, 오늘(목격자는 이 장)의 처음이나 마지막 자동 저장으로. 어느 사건이든 여기로 온다"""
        s = load(req.sid, dead=True)
        if not lives.over(s):
            raise HTTPException(409, {"error": "stuck", "message": tr("err.stuck")})
        s = lives.back(store, s, req.to)
        return {"seen": list(s.flags.get("looked_day", {}))}

    @app.post("/api/next")
    def forward(req: NextReq):
        """다음 토막으로. 1일차가 끝났을 때, 장면을 다 봤을 때, 돌아다니다 경찰서로 돌아갈 때"""
        s = load(req.sid)
        if (req.at or "") == s.beat:
            if not s.beat and s.phase == "evening":
                rules.autopsy_report(s)              # 심문을 안 했으면 부검 결과가 아직 수첩에 없다
            try:
                days.forward(now(s), s, req.met)
            except days.Stuck:
                stuck(days.refusal(now(s)) if days.can_leave(now(s), s) else "")      # 무엇이 남았는지도, 몇 개인지도 말하지 않는다
            store.save(s)
        return {"state": public_state(book(s), s)}

    @app.post("/api/hint")
    def hint(req: SidReq):
        """막힌 자리에서 「힌트를 본다」를 눌렀다. 남은 것 하나를 장소나 사람 이름까지만. 저절로는 안 나간다"""
        s = load(req.sid)
        if s.interro:
            text = room_hint(now(s), s)
            store.save(s)
            return {"text": text}
        return {"text": days.hint(now(s), s)}

    @app.post("/api/nudge")
    def nudge(req: SidReq):
        """오래 헤맸다 (js/nudge.js 가 잰다). 선배의 문자나 혼잣말 한 줄. 할 말이 없으면 빈 글"""
        s = load(req.sid)
        text = days.nudge(days.leftover(now(s), s), s)
        store.save(s)
        return {"text": text}

    @app.post("/api/beat")
    def play(req: SidReq):
        """장면을 다음 물음까지 한 토막. 보여 주기만 하고 적지는 않는다. 도중에 껐다 켜면 같은 줄부터 다시 나온다"""
        s = load(req.sid)
        try:
            pic = days.scenery(now(s), s)
            lines, ask = days.play(now(s), s)
        except days.Stuck:
            stuck()
        ask = days.question(now(s), s, ask)
        if ask and ask.get("rise"):
            ask["rise"] = rise.strip(s)
        return {"lines": lines, "ask": ask, "pic": pic, "state": public_state(book(s), s)}

    @app.post("/api/answer")
    def reply(req: AnswerReq):
        s = load(req.sid)
        try:
            was = s.beat
            out = days.answer(now(s), s, req.at, req.pick)
            if out.pop("spread", None):                 # 소문이 퍼진다 (rumor.py)
                rumor.spread(s, llm, health, first, trace)
            if "hop" in out:                            # 소문을 쥔 사람이 어떻게 할지 정한다
                out["hop"] = rumor.hop(s, out["hop"], llm, health, first, trace)
            if was == "v4_where":                       # 마지막 저녁상: 여섯 사람이 저마다 일어설지 정한다 (rise.py)
                rise.open_(s, llm, health)
            if out.pop("rise", None):
                rise.ask(s, llm, health, first, trace)
            if out.pop("after", None):
                rise.after(s, llm, health)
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
        return {"lines": [l | {"ask": [{"text": o["text"]} for o in l["ask"]]} if "ask" in l else l for l in content.scenes[name]]}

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
