"""밤 병실의 증언 대결. 용의자의 말을 한 줄씩 넘기며 캐묻고, 증거나 들은 말을 내밀어 거짓말을 한 겹씩 벗긴다.

대본과 정답표는 content/witness/duel_<인물>.json 에 사람이 써 둔 것이다.
- rounds: 거짓말 한 겹씩. lines 는 증언, answers 는 무엇을 어느 줄에 내밀면 어떻게 되나 (위에서부터 먼저 맞는 것)
  break 깨진다 · why 말이 안 되는 까닭을 직접 써야 깨진다 · turn 말을 바꾼다 · near 말은 되지만 아직 모자라다 · wrong 틀렸다
  어디에도 없으면 틀린 것이다. 경계심은 wrong 일 때만 오른다.
- 직접 쓴 까닭은 AI 가 정해 둔 정답과 뜻이 같은지만 고른다 (right · near · wrong). 화면에 나가는 말은 전부 대본이라 AI 가 정답을 흘릴 길이 없다.
  AI 가 꺼져 있거나 끊기면 까닭 카드를 내준다.
- 힌트도 글은 전부 대본이다. AI 는 어느 갈래의 힌트를 줄지만 고르고, 누가 범인인지와 무엇이 정답인지는 받지 않는다.
판의 상태는 GameState.flags["duel"] 에 있다. 화면에는 무엇이 맞는지 보내지 않는다.
"""
import random

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .lang import BASE, PerLang, fill, tr
from .llm import LLMError, Pick, Verdict
from .state import GameState

LONGEST = 160                 # 직접 쓰는 까닭의 길이
STEPS = 3                     # 힌트는 세 번에 걸쳐 가까워진다


class Sid(BaseModel):
    sid: str


class NewReq(BaseModel):
    npc: str = "mansu"


class LineReq(Sid):
    line: str


class ShowReq(LineReq):
    clue: str


class WhyReq(Sid):
    text: str | None = None
    card: str | None = None


class Duel:
    def __init__(self, witness, npc: str, lang: str = BASE):
        self.w, self.book, self.npc = witness, fill(f"witness/duel_{npc}", lang), npc
        self.llm, self.health = witness.agent.llm, witness.agent.health
        self.things = {c: witness.clues[c] for c in self.book["clues"]} | self.book["items"]
        self.told = {t["id"]: t for t in self.book["told"]}

    # ------------------------------------------------------------------ 판
    def new(self) -> GameState:
        """단서가 다 모인 상태로 바로 시작한다 (대결만 따로 해 볼 때)"""
        s = self.w.new()
        s.clues = [*self.things, *self.w.mine]
        s.flags["told"] = list(self.told)
        self.start(s)
        return s

    def start(self, s: GameState) -> None:
        s.flags["duel"] = {"npc": self.npc, "round": 0, "stage": "say", "wary": 0, "opened": [], "pressed": [], "tried": [], "miss": 0, "hints": {},
                           "at": None, "shown": None, "judged": {}, "stats": {k: 0 for k in ("press", "show", "wrong", "write", "hint", "again")}}

    def missing(self, s: GameState) -> list[str]:
        """대결 전에 모자란 것. 겹마다 그 겹을 깰 수 있는 것이 하나는 있어야 한다"""
        have = {*s.clues, *s.flags.get("told", [])}
        return [r["lack"] for r in self.book["rounds"] if not have & {c for a in r["answers"] if a["kind"] in ("break", "why") for c in a["with"]}]

    def _round(self, d: dict) -> dict:
        return self.book["rounds"][d["round"]]

    def lines(self, d: dict) -> list[dict]:
        return [l for l in self._round(d)["lines"] if ("after" not in l or l["after"] in d["opened"]) and l.get("gone") not in d["opened"]]

    def public(self, s: GameState) -> dict:
        d = s.flags["duel"]
        r = self._round(d)
        rows = [{"id": c, "kind": "clue", "name": self.things[c]["name"], "text": self.things[c]["text"]} for c in self.things if c in s.clues]
        for k, m in self.w.mine.items():
            if k in s.clues:
                rows.append({"id": k, "kind": "memory", **{f: m[f] for f in ("name", "text", "art", "order", "lines")}})
        out = {"round": r["id"], "title": r["title"], "stage": d["stage"], "wary": d["wary"], "max": self.book["max"], "miss": d["miss"], "stats": d["stats"],
               "lines": [{"id": l["id"], "face": l["face"], "text": l["text"], "pressed": f"{r['id']}.{l['id']}" in d["pressed"]} for l in self.lines(d)],
               "missing": self.missing(s), "ai": self.health.on and self.health.state != "lost"}
        if d["stage"] == "why":
            out |= {"at": d["at"], "shown": d["shown"], "cards": self._cards(s) if d.get("cards") else None}
        people = {k: {"name": c["name"], "role": c["role"], "contradicted": []} for k, c in self.w.cast.items()}
        return {"sid": s.sid, "case": "witness", "clues": rows, "memories_total": len(self.w.mine), "duel": out,
                "testimonies": [{"id": t["id"], "npc": t["npc"], "text": t["text"], "lie_id": None} for k, t in self.told.items() if k in s.flags.get("told", [])],
                "people": people | {k: {"name": v, "role": "", "contradicted": []} for k, v in self.book["people"].items()}}

    def _cards(self, s: GameState) -> list[dict]:
        cards = [{"id": c["id"], "text": c["text"]} for c in self._round(s.flags["duel"])["why"]["cards"]]
        random.Random(s.sid).shuffle(cards)
        return cards

    # ------------------------------------------------------------------ 하는 일
    def _need(self, d: dict, *stages: str) -> None:
        if d["stage"] not in stages:
            raise HTTPException(409, tr("err.duel_now"))

    def _line(self, d: dict, line: str) -> dict:
        got = next((l for l in self.lines(d) if l["id"] == line), None)
        if not got:
            raise HTTPException(400, tr("err.duel_line"))
        return got

    def _open(self, d: dict, key: str | None) -> None:
        if key and key not in d["opened"]:
            d["opened"].append(key)
            d["miss"] = 0

    def press(self, s: GameState, line: str) -> dict:
        d = s.flags["duel"]
        self._need(d, "say")
        l = self._line(d, line)
        d["stats"]["press"] += 1
        if (key := f"{self._round(d)['id']}.{line}") not in d["pressed"]:
            d["pressed"].append(key)
        self._open(d, l.get("opens"))
        return {"kind": "press", "lines": l["press"], "goto": self._opened(d, l.get("opens"))}

    def _opened(self, d: dict, key: str | None) -> str | None:
        """새로 나온 줄"""
        return next((l["id"] for l in self.lines(d) if key and l.get("after") == key), None)

    def show(self, s: GameState, line: str, clue: str) -> dict:
        d = s.flags["duel"]
        self._need(d, "say")
        self._line(d, line)
        r = self._round(d)
        a = next((a for a in [*r["answers"], *self.book["always"]] if clue in a["with"] and line in a.get("on", [line])), None)
        kind = a["kind"] if a else "wrong"
        d["stats"]["show"] += 1
        pair = [r["id"], line, clue]
        if pair in d["tried"] and kind in ("near", "wrong"):
            return {"kind": "twice", "lines": self.book["twice"]}          # 같은 걸 또 내밀었다. 경계심은 안 오른다
        d["tried"].append(pair)
        if kind == "wrong":
            return self._miss(s, a["lines"] if a else self.book["wrong"][d["stats"]["wrong"] % len(self.book["wrong"])])
        if kind == "near":
            d["miss"] += 1
            return {"kind": "near", "lines": a["lines"]}
        if kind == "turn":
            self._open(d, a["opens"])
            return {"kind": "turn", "lines": a["lines"], "goto": self._opened(d, a["opens"])}
        if kind == "why":
            d |= {"stage": "why", "at": line, "shown": clue, "miss": 0, "cards": not self.health.on}
            return {"kind": "why", "lines": [*a["lines"], *r["why"]["ask"]]}
        return self._broke(s, a["lines"])

    def _broke(self, s: GameState, lines: list) -> dict:
        d, r = s.flags["duel"], self._round(s.flags["duel"])
        d |= {"wary": max(0, d["wary"] - self.book["ease"]), "miss": 0}
        if d["round"] + 1 == len(self.book["rounds"]):
            d["stage"] = "won"
            return {"kind": "won", "lines": lines, "then": self.book["finale"]}
        d["round"] += 1
        return {"kind": "broke", "lines": lines, "then": r["broken"]}

    def _miss(self, s: GameState, lines: list) -> dict:
        d = s.flags["duel"]
        d["stats"]["wrong"] += 1
        d["miss"] += 1
        d["wary"] += 1
        if d["wary"] < self.book["max"]:
            return {"kind": "wrong", "lines": lines}
        d["stage"] = "full"
        return {"kind": "full", "lines": lines, "then": self.book["full"]}

    def why(self, s: GameState, text: str | None, card: str | None) -> dict:
        d = s.flags["duel"]
        self._need(d, "why")
        why = self._round(d)["why"]
        if card is not None:
            got = next((c for c in why["cards"] if c["id"] == card), None)
            if not got or not d.get("cards"):
                raise HTTPException(400, tr("err.duel_card"))
            verdict = "right" if got.get("ok") else "wrong"
        else:
            text = " ".join((text or "").split())[:LONGEST]
            if not text:
                raise HTTPException(400, tr("err.no_words"))
            verdict = d["judged"].get(text) or self._judge(s, why, text)
            if verdict is None:                                 # 말을 알아들을 AI 가 없다 → 고르는 카드로
                d["cards"] = True
                return {"kind": "cards", "lines": []}
            d["judged"][text] = verdict
            d["stats"]["write"] += 1
        if verdict == "right":
            return self._broke(s, [])
        if verdict == "near":
            d["miss"] += 1
            return {"kind": "near", "lines": why["near"]}
        return self._miss(s, why["wrong"])

    def _judge(self, s: GameState, why: dict, text: str) -> str | None:
        if not self.health.on:
            return None
        d = s.flags["duel"]
        claim = next(l["text"] for l in self._round(d)["lines"] if l["id"] == d["at"])
        shown = self.things[d["shown"]]
        system = tr("duel.judge", truth=why["truth"], parts="\n".join(f"{i}) {p}" for i, p in enumerate(why["parts"], 1)))
        # 쓴 글 안에서 칸을 닫고 나오지 못하게 꺾쇠를 지운다
        prompt = tr("duel.judge_ask", claim=claim, shown=f"{shown['name']}: {shown['text']}", text=text.replace("<", " ").replace(">", " "))
        try:
            got = self.llm.choose(system, prompt, Verdict).verdict
            self.health.ok()
            return got
        except LLMError as e:
            self.health.lost(e)
            return None

    def back(self, s: GameState) -> dict:
        d = s.flags["duel"]
        self._need(d, "why")
        d["stage"] = "say"
        return {"kind": "back", "lines": []}

    def again(self, s: GameState) -> dict:
        """경계심이 가득 찼다. 이 대결만 처음부터. 캐물어서 나온 줄은 그대로 남는다"""
        d = s.flags["duel"]
        self._need(d, "full")
        d |= {"round": 0, "stage": "say", "wary": 0, "miss": 0, "tried": [], "opened": [k for k in d["opened"] if k != "saw"]}
        d["stats"]["again"] += 1
        return {"kind": "again", "lines": self.book["again"]}

    # ------------------------------------------------------------------ 신입 형사의 힌트
    def hint(self, s: GameState) -> dict:
        """누를 때마다 한 걸음씩: 어디를 볼지 → 무엇을 볼지 → 거의 답. 벌점은 없다"""
        d = s.flags["duel"]
        self._need(d, "say", "why")
        r = self._round(d)
        d["stats"]["hint"] += 1
        if d["stage"] == "why":
            key = f"{r['id']}.why"
            n = d["hints"][key] = min(STEPS, d["hints"].get(key, 0) + 1)
            return {"kind": "hint", "step": n, "lines": [self._says(r["why"]["hints"][n - 1])]}
        have = {*s.clues, *s.flags.get("told", [])}
        tracks = [t for t in r["tracks"] if have & {*t["needs"]} and t.get("until") not in d["opened"]]
        now = d["hints"].get(r["id"])
        if not now or now["track"] not in [t["id"] for t in tracks]:
            now = {"track": self._pick(s, tracks), "step": 0}
        now["step"] = min(STEPS, now["step"] + 1)
        d["hints"][r["id"]] = now
        text = next(t for t in tracks if t["id"] == now["track"])["hints"][now["step"] - 1]
        return {"kind": "hint", "step": now["step"], "lines": [self._says(text)]}

    @staticmethod
    def _says(text: str) -> dict:
        return {"who": "rookie", "face": 0, "text": text}

    def _pick(self, s: GameState, tracks: list[dict]) -> str:
        d, r = s.flags["duel"], self._round(s.flags["duel"])
        tried = [(l, c) for k, l, c in d["tried"] if k == r["id"]]
        # AI 가 없으면: 마지막에 붙들고 있던 줄과 이어지는 것, 없으면 첫 번째
        plain = next((t["id"] for l, _ in reversed(tried) for t in tracks if l in t["on"]), tracks[0]["id"])
        if len(tracks) == 1 or not self.health.on:
            return plain
        said = {l["id"]: l["text"] for l in self.lines(d)}
        name = lambda c: self.things[c]["name"] if c in self.things else self.w.mine[c]["name"] if c in self.w.mine else self.told[c]["text"]
        prompt = tr("duel.hint_ask", said="\n".join(f"- {t}" for t in said.values()),
                    tried="\n".join(f"- {said.get(l, '')} ← {name(c)}" for l, c in tried[-6:]) or "-",
                    hints="\n".join(f"- {t['id']}: {t['hints'][0]}" for t in tracks))
        try:
            got = self.llm.choose(tr("duel.hint"), prompt, Pick).pick
            self.health.ok()
        except LLMError as e:
            self.health.lost(e)
            return plain
        return got if got in [t["id"] for t in tracks] else plain


DUELS = ("mansu",)


def duel_routes(w: PerLang) -> APIRouter:
    r = APIRouter(prefix="/api/w/duel")
    made = {npc: PerLang(lambda lang, npc=npc: Duel(w._get(), npc, lang)) for npc in DUELS}

    def load(sid: str) -> tuple[Duel, GameState]:
        s = w.store.load(sid)
        if not s or not s.flags.get("duel"):
            raise HTTPException(404, tr("err.session"))
        return made[s.flags["duel"]["npc"]]._get(), s

    def done(duel: Duel, s: GameState, out: dict) -> dict:
        w.store.save(s)
        return {**out, "ai": duel.health.public(), "state": duel.public(s)}

    @r.post("/new")
    def new(req: NewReq):
        if req.npc not in made:
            raise HTTPException(404, tr("err.no_person"))
        duel = made[req.npc]._get()
        s = duel.new()
        return done(duel, s, {"lines": duel.book["intro"]})

    @r.get("/state")
    def state(sid: str):
        duel, s = load(sid)
        return {"state": duel.public(s)}

    def act(path: str, model, call):
        def run(req):
            duel, s = load(req.sid)
            return done(duel, s, call(duel, s, req))
        run.__annotations__["req"] = model
        r.post(path)(run)

    act("/press", LineReq, lambda d, s, q: d.press(s, q.line))

    @r.post("/show")
    def show(req: ShowReq):
        duel, s = load(req.sid)
        if req.clue not in s.clues and req.clue not in s.flags.get("told", []):
            raise HTTPException(400, tr("err.not_clue"))
        return done(duel, s, duel.show(s, req.line, req.clue))

    act("/why", WhyReq, lambda d, s, q: d.why(s, q.text, q.card))
    act("/back", Sid, lambda d, s, q: d.back(s))
    act("/again", Sid, lambda d, s, q: d.again(s))
    act("/hint", Sid, lambda d, s, q: d.hint(s))
    return r
