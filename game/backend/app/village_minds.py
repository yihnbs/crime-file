"""「수상한 마을」의 아홉 명과 「상장 전야」의 조연 셋이 직접 친 말에 AI 로 답한다.
인물 칸은 content/village/minds.json (대본/수상한마을_AI_인물_설정.md) 과 content/extra_minds.json.

용의자와 같은 루프와 도구(app/npc_agent.py, app/suspect.py)를 쓴다. 다른 것은 넷이다.
- 그때 알아도 되는 것만 골라 그 사람의 칸을 만든다. 아직 닫힌 사실은 AI 에게 안 간다
- 진짜 판을 안 넘긴다. 베낀 작은 판으로 답하게 하고, 대화 기록과 AI 횟수만 가져온다. 진짜 판에는 마음(heart)만 남긴다
- 답할 때마다 손님에게 마음이 열렸는지 닫혔는지 스스로 정한다. 쌓인 마음에 따라 속얘기를 해 주고, 마지막 저녁상에서 일어서는 것도 달라진다 (app/rise.py)
- 숨길 낱말이 나오면 다시 안 시키고 정해 둔 말로 바꾼다

마을 아홉 명은 저마다 VectorDB 서랍(mem_v_<이름>)이 있다. 인적사항, 성격, 하루, 이웃, 겪은 일은 content/village/memories.json 에 있고, 놀면서 나눈 말도 판마다 따로 쌓인다.
"""
import hashlib
import re
from threading import Lock

from . import days, extras, jian
from .content import Content
from .lang import BASE, now, read, tr
from .memory import Memory, grams
from .npc_agent import NpcAgent
from .state import GameState, NpcState
from .suspect import TOOLS, Suspect


PEOPLE = read("village/memories")["people"]
Memory.guests = tuple(f"v_{n}" for n in PEOPLE)
SEEDS, TALKS = 6, 2      # 한 번에 떠올리는 것: 처음부터 있던 기억, 이 손님과 나눈 말
_filling = Lock()
NAMES = dict(malsuk="말숙 할머니가", suncheol="순철 할아버지가", chunho="이장님이", jeongsik="정식 아저씨가", gapsu="갑수 아저씨가", eunchan="은찬 씨가", tak="탁 형사가", boksun="할머니가", hyesuk="혜숙 아주머니가")


def _says(words: list[str], text: str) -> bool:
    flat = re.sub(r"\s", "", text)
    return any(w.replace(" ", "") in flat for w in words)


def heart(s: GameState, npc: str) -> str | None:
    """나눈 말이 쌓여서 생긴 마음: open 열림, shut 닫힘, 아니면 None. 값은 그 사람이 답할 때마다 스스로 정한다"""
    trust = s.flags.get("ai_talk", {}).get(npc, {}).get("trust", 50)
    return "open" if trust >= 65 else "shut" if trust <= 38 else None


def gate(data: dict, s: GameState, npc: str, text: str) -> list | None:
    """AI 를 부르기 전에 거르는 말. 걸리면 화면에 낼 줄 (글자는 그 사람의 말, who "" 는 지문)"""
    for g in data["gates"]:
        if days.holds(g["when"], s) and _says([w for w in g["say"] if not (npc == "tak" and w == "신고")], text):      # "신고할 거 있어?" 는 탁 형사의 인사다
            return [{"who": "", "text": g["line"]}]
    return next(([q["line"]] for q in data["said"] if npc == q["npc"] and days.holds(q.get("when"), s) and _says(q["say"], text)), None)


def heard(s: GameState, npc: str, name: str, me: str, asked: str | None, rows: list) -> None:
    """화제 단추로 나눈 말도 대화 기록에 적는다. 안 그러면 조금 전에 제가 한 말을 모른다"""
    said = [{"who": me, "text": asked}] if asked else []
    said += [{"who": name, "text": r} if isinstance(r, str) else {"who": me if r["who"] == "me" else name, "text": r["text"]} for r in rows if isinstance(r, str) or r["who"] in ("me", npc)]
    talk = s.flags.setdefault("ai_talk", {}).setdefault(npc, {})
    talk["history"] = [*talk.get("history", []), *said][-12:]


def character(data: dict, s: GameState, npc: str) -> dict:
    """지금 이 사람의 칸"""
    p, day = data["people"][npc], min(s.day, 3)
    nick = s.flags.get("wrote", {}).get("nick") if s.flags.get("nick_is") != "blank" else None
    call = p["address"]
    if nick and npc in ("malsuk", "gapsu") and day >= 2:
        call = nick
    elif day == 3:
        call = {"eunchan": "소담 씨", "jeongsik": "소담 씨"}.get(npc, call)
    if npc == "hyesuk" and day >= 2:
        call = "소담아"
    cases = "\n".join(f"- {k}: {v.replace('{nick}', nick or '아가씨')}" for k, v in p["cases"].items())
    shows = "\n".join(f"- \"{e['q']}\" → \"{e['a']}\"" for e in p.get("examples", []) if days.holds(e.get("when"), s))
    persona = "\n".join([data["days"].get(f"{day}_{npc}", data["days"][str(day)]), p["persona"], f"믿는 것: {p['belief']}",
                         "같은 마을에 사는 이웃: " + ", ".join(f"{q['name']}({q['role']})" for n, q in data["people"].items() if n != npc) + ". 이름을 들으면 바로 알아본다. 물어도 모르는 사람이라고 하지 않는다." if npc != "boksun" else "",
                         "'인사하러 왔다', '왔다 갔다'는 말은 앞에 살던 아가씨가 떠나던 금요일 아침 얘기다. 네가 이 마을에 온 때도, 지금 손님이 온 때도 아니다." if any(l["id"].endswith("_visit") for l in p["lies"]) and day >= 2 else "",
                         "마을 앞에는 버스 정류장이 있다.",      # 이 줄이 없으면 「버스 정류장」이 지어낸 장소로 걸린다
                         "지금 선 자리에서 얘기만 한다. 따라오라거나 같이 가자고 하지 않고, 어디로 데려다준다고도 하지 않는다.",
                         f"손님을 부를 때는 '{call}'." if call else "손님을 이름으로 부르지 않는다.", "물은 것을 모른다고 하기 전에 네 기억부터 찾아본다. 기억에 있으면 모른다고 하지 말고 거기 적힌 일로 답한다.",
                         "이럴 때는 이렇게 받는다(본보기):", cases,
                         "너는 이렇게 하지 않는다:", *(f"- {r['text']}" for r in PEOPLE[npc]["never"] if days.holds(r.get("when"), s)), *(["너는 이런 식으로 말한다(보기. 같은 것을 물으면 이대로, 다른 것을 물으면 이 말투로):", shows] if shows else [])])
    if day >= 2:
        deep = jian.deep(s, npc) and heart(s, npc) != "shut" or heart(s, npc) == "open"      # 마음이 상한 동안에는 속얘기를 안 한다
        tale = " ".join(jian.book()[npc]["lines"]) if deep else jian.book()[npc]["hint"]
        how = "빠뜨리는 내용 없이 들려준다" if deep else "여기까지만 말하고 멈춘다 (더 아는 것이 있으니 모른다고는 하지 않는다)"
        persona += f"\n손님이 앞에 살던 아가씨(그 아가씨, 그 언니, 전에 살던 사람)가 어떤 사람이었는지, 친했는지, 같이 무엇을 했는지, 너한테 왜 왔는지, 마지막에 어땠는지를 물으면, 다른 기억보다 이 얘기를 먼저, {how}: \"{tale}\" 묻기 전에 먼저 꺼내지는 않는다."
        if npc in s.flags.get(jian.ID, []):
            persona += "\n그 얘기는 손님에게 이미 들려줬다. 다시 처음부터 하지 말고, 손님이 방금 물은 것에만 답한다."
    if (x := jian.inner(s, npc)) and npc not in s.flags.get("inner", []):
        persona += f"\n이번 대답에서는 물은 것에 아주 짧게 답하고, 이어서 아무한테나 안 하던 이 얘기를 네 말투로 털어놓는다: \"{x['line']}\""
    if mood := heart(s, npc):
        persona += "\n" + read("village/jian")["heart"][mood]["me"]
    open_ = lambda rows: [r for r in rows if days.holds(r.get("when"), s)]      # noqa: E731
    facts = [{"id": f["id"], "text": f["text"], "reveal": {"always": True}} for f in open_(p["facts"])]
    if day >= 2:                                  # 직접 물어야 들려주는 얘기 (jian.py)
        facts.append({"id": jian.ID, "text": tale, "reveal": {"always": True}})
    if x := jian.inner(s, npc):
        facts.append({"id": "inner", "text": x["line"], "reveal": {"always": True}})
    words = [w for k in ("who", "pit", "mail", "name") for w in data["words"][k]]
    words += [w for h in open_(p["hide"]) for w in data["words"][h["words"]]]
    facts.append({"id": "hidden", "text": "", "keywords": [w for w in words if w not in p.get("spare", [])], "reveal": {"never": True}})
    lies = [{"id": l["id"], "topic": l["id"], "statement": l["statement"], "after": l["after"], "contradicted_by": []} for l in p["lies"]]
    return {**{k: p[k] for k in ("name", "role", "speech_style", "tells", "evade", "unknown", "press", "motifs", "scripted", "deflects")},
            "id": npc, "persona": persona, "emotions": ["normal"], "belief_weight": 0, "facts": facts, "lies": lies,
            "topics": [{"id": l["id"], "label": l["label"]} for l in p["lies"]], "broken": [l["id"] for l in p["lies"] if l not in open_(p["lies"])], "offtopic": [p["cases"]["상관없는 말"]],
            "memories": [{"text": m["text"].replace("{nick}", nick or ""), "importance": 2, "belief_align": 0} for m in open_(p["memories"] + PEOPLE[npc]["rows"]) if nick or "{nick}" not in m["text"]]}


def moved(s: GameState, npc: str, felt: str | None) -> str | None:
    """방금 한 말로 마음이 열리거나 닫혔으면 내 혼잣말 한 줄. 같은 마음은 한 번만 알린다"""
    now_, told = heart(s, npc), s.flags.setdefault("hearts", {})
    if now_ == felt or not now_ or told.get(npc) == now_:
        return None
    told[npc] = now_
    return read("village/jian")["heart"][now_]["row"].format(name=NAMES[npc] if now_ == "open" else NAMES[npc][:-1])      # 얼굴이 편해졌다 / 말숙 할머니 얼굴이 굳었다


def aide(data: dict, content: Content, s: GameState, npc: str) -> dict:
    """상장 전야의 조연. 아는 사실은 지금 열려 있는 화제의 대사뿐이다. 증거로 깨진 말은 빼고, 들통났을 때 한 말을 넣는다"""
    p, x, broken = data[npc], content.extras[npc], s.flags.get("xbroken", {}).get(npc, [])
    said = lambda rows: " ".join(r for r in rows if isinstance(r, str))      # noqa: E731
    rows = [(t["id"], said(t["lines"])) for t in x["topics"] if extras._open(t, s, npc) and (t.get("testimony") or {}).get("lie_id") not in (broken or [""])]
    rows += [(l["id"], said(l["react"])) for l in x.get("lies", []) if l["id"] in broken]
    touchy = [r["text"] for r in p["touchy"] if days.holds(r["when"], s)]
    day = tr(f"npc.aide.day{min(s.day, 3)}")
    return {**{k: p[k] for k in ("speech_style", "tells", "evade", "unknown", "press", "motifs")}, "id": npc, "name": x["name"], "role": x["role"],
            "persona": "\n".join([day, *p["persona"], *touchy, tr("npc.ways", list="\n".join(f"- {w}" for w in p["ways"]))]), "emotions": ["normal"], "belief_weight": 0,
            "facts": [{"id": i, "text": text, "reveal": {"always": True}} for i, text in rows if text] + [{"id": "hidden", "text": "", "keywords": [], "reveal": {"never": True}}],
            "lies": [], "topics": [], "broken": [], "offtopic": [p["offtopic"]], "deflects": x["blank"], "scripted": {"greeting": said(x["greet"]), "night": said(x["greet"]), "fallback": x["blank"][0], "deflect": x["blank"][-1]},
            "memories": [{"text": m, "importance": 2, "belief_align": 0} for m in p["memories"]]}


def able(s: GameState, npc: str) -> bool:
    """이 사람이 스스로 답할 수 있나 (한국어만)"""
    return now.get() == BASE and (s.flags.get("case") == "village" or npc in read("extra_minds"))


class _Drawer:
    """마을 사람 한 명의 서랍(VectorDB). 지금 떠올려도 되는 기억만 가까운 순으로 꺼낸다"""

    def __init__(self, memory: Memory, npc: str, texts: list[str], hidden: list[str]):
        self.near, self.memory, self.npc, self.open, self.hidden = memory.near, memory, f"v_{npc}", set(texts), hidden
        self.col = memory._col(f"mem_{self.npc}")

    def _fill(self) -> None:
        """아직 서랍에 없는 기억만 넣는다. 번호가 글에서 나오므로 고친 글은 새로 들어가고, 옛 글은 open 에 없어서 안 나온다"""
        ids = {"seed_" + hashlib.md5(t.encode()).hexdigest(): t for t in self.open}
        with _filling:
            if new := [i for i in ids if i not in set(self.col.get(ids=list(ids), include=[])["ids"])]:
                self.col.upsert(ids=new, documents=[ids[i] for i in new], embeddings=self.memory.embedder.embed([ids[i] for i in new]), metadatas=[{"sid": "*", "importance": 2, "belief_align": 0}] * len(new))

    def recall(self, query: str, sid: str) -> list[dict]:
        self._fill()
        if self.memory.diary:
            self.memory._catch_up(self.col, self.npc, sid)
        vec = self.memory.embedder.embed([query])
        want = grams(query, BASE)

        def rows(who: str) -> list[str]:
            """뜻(벡터)과 글자가 겹치는 정도를 같이 본다. 뜻만 보면 '갑수', '주머니' 같은 낱말을 놓친다 (Memory.search_docs 와 같은 셈)"""
            got = self.col.query(query_embeddings=vec, n_results=self.col.count(), where={"sid": who}, include=["documents", "distances"])
            score = {t: 0.6 * (1 - d) + 0.4 * len(want & grams(t, BASE)) / max(1, len(want)) for t, d in zip(got["documents"][0], got["distances"][0])}
            return sorted(score, key=score.get, reverse=True)
        return [{"text": t} for t in [*[t for t in rows("*") if t in self.open][:SEEDS], *[t for t in rows(sid) if not _says(self.hidden, t)][:TALKS]]]

    def remember(self, npc: str, sid: str, text: str, importance: int = 2) -> None:
        self.memory.remember(self.npc, sid, text, importance)


class _Memory:
    """상장 전야의 조연. 기억이 몇 줄뿐이라 서랍(VectorDB)에 안 넣는다. 가까운 순으로 고르기만 하고, 새로 적지 않는다 (대화 기록이면 된다)"""

    def __init__(self, memory):
        self.near = memory.near

    def remember(self, *a) -> None:
        pass


class VillageAgent(NpcAgent):
    sentences, strict, fact_rows = 2, True, 12      # 아는 게 열 줄 남짓이라 다 보여 준다. 넷만 보면 가족 얘기가 밀려난다
    tools = [t | {"description": t["description"].replace("detective", "visitor")} for t in TOOLS if t["name"] != "look_evidence"]

    def remembered(self, t, query: str) -> list[dict]:
        if isinstance(self.memory, _Drawer):
            return self.memory.recall(query, t["state"].sid)
        return self.memory.near(query, t["content"].characters[t["npc"]]["memories"], lambda m: m["text"], 3)


def answer(content: Content, s: GameState, npc: str, text: str, memory, llm, player, health, trace) -> dict | None:
    """직접 친 말에 답한다. extras.talk 와 같은 모양으로. 답을 못 했으면 None (부르는 쪽이 늘 하던 말로 받는다)"""
    village = s.flags.get("case") == "village"
    data = read("village/minds" if village else "extra_minds")
    out = {"lines": [], "face": 0, "new_testimonies": [], "contradiction": False, "then": []}
    if held := village and gate(data, s, npc, text):
        return out | ({"then": held} if isinstance(held[0], dict) else {"lines": held})
    ch = character(data, s, npc) if village else aide(data, content, s, npc)
    was = s.flags.get("ai_talk", {}).get(npc, {})
    hidden = ch["facts"][-1]["keywords"]
    copy = GameState(sid=s.sid, day=s.day, beat=s.beat, flags={"ai_calls": s.flags.get("ai_calls", 0), "put_away": s.flags.get("put_away", {})},
                     npc={npc: NpcState(trust=was.get("trust", 50) if village else 50, suspicion=0, history=list(was.get("history", [])), contradicted=ch["broken"], revealed=list(was.get("revealed", [])), psych={"press": was.get("press", 0)})},
                     testimonies=[t.model_copy(update={"lie_id": None, "text": t.text if s.day == 1 or not village else t.text.replace("오늘 아침", "금요일 아침")}) for t in days.noted(content, s) if t.npc == npc and not _says(hidden, t.text)])
    agent = VillageAgent(Content(characters={npc: ch}, clues={}, objects={}, docs=[], scenes={}, extras=content.extras), _Drawer(memory, npc, [m["text"] for m in ch["memories"]], hidden) if village else _Memory(memory), llm, player, health=health, desk=Suspect, trace=trace)
    try:
        res = agent.run(copy, npc, player_text=text)
    except Exception as e:                  # 무슨 일이 나도 게임은 이어진다
        print(f"[village_minds] 답을 못 함: {e!r}", flush=True)
        res = {"failed": True}
    finally:
        if calls := copy.flags.get("ai_calls"):
            s.flags["ai_calls"] = calls
    if res.get("failed"):
        return None
    out["steps"] = res.get("steps")
    ns = copy.npc[npc]
    felt = heart(s, npc)
    s.flags.setdefault("ai_talk", {})[npc] = {"trust": ns.trust, "history": ns.history, "revealed": ns.revealed, "press": ns.psych["press"] if ns.psych.get("press", 0) > was.get("press", 0) else 0}      # 잇달아 피할 때만 쌓인다
    if res.get("put_away"):
        s.flags["put_away"] = copy.flags["put_away"]
    if village:
        out["then"] = [{"who": "", "text": t} for t in [jian.first(s, npc, text, res["line"]), jian.opened(s, npc, res["line"]), moved(s, npc, felt)] if t]
    return out | {"lines": [res["line"]], "put_away": res.get("put_away")}
