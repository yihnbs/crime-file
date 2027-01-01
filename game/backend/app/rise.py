"""마지막 저녁상 (수상한 마을 넷째 밤). 내가 친 말을 듣고 여섯 사람이 저마다 일어설지 말지를 스스로 정한다.

사람마다 AI 를 따로 부른다. 저마다 제 성격, 걸리는 것, 이 손님과 나눈 말, VectorDB 서랍에서 떠올린 기억만 보고 정한다. 남의 속마음은 모른다.
몇 명이 일어섰는지로 그 밤과 결말이 갈린다 (days.json 의 stand_is: many · few · none). 범인과 지안이 있는 곳은 안 바뀐다.
AI 가 꺼져 있으면 이 장면은 안 나오고(rise 깃발이 없다) 정해진 이야기로 간다. 도중에 다 끊겨도 그렇다.

깃발: rise 이 장면을 한다 · stand 일어선 사람들 · up_<이름> · rise_left 남은 기회 · rise_done 끝났다 · stand_is · epi 아침 인사를 AI 가 썼다
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context

from . import jian, village_minds
from .lang import BASE, now, read
from .llm import LLMError
from .npc_agent import GAME_CALLS, _has
from .state import GameState

WAIT = 30.0                         # 한 사람을 기다리는 시간. 한 번 더 해 보므로 반씩이다
ORDER = {"up": 0, "wait": 1, "no": 2}
SHAPE = {"type": "object", "properties": {"why": {"type": "string"}, "choice": {"type": "string", "enum": ["일어선다", "망설인다", "안 간다"]}, "line": {"type": "string"}},
         "required": ["why", "choice", "line"], "additionalProperties": False}


def book() -> dict:
    return read("village/rise")


def open_(s: GameState, llm, health) -> None:
    """어디를 열지 고른 바로 뒤. 이 장면을 할 수 있으면 깃발을 세운다"""
    if s.flags.get("v4_who") == "hyesuk" and s.flags.get("v4_spot") == "yard" and now.get() == BASE and health.on and hasattr(llm, "judge") and s.flags.get("ai_calls", 0) + 20 <= GAME_CALLS:
        s.flags |= {"rise": True, "stand": [], "rise_left": book()["chances"]}


def strip(s: GameState) -> dict:
    """맨 위 줄에 보일 것: 여섯 이름, 누가 일어섰나, 남은 기회"""
    people = read("village/minds")["people"]
    return {"left": s.flags["rise_left"], "people": [{"id": n, "name": "이장" if n == "chunho" else people[n]["name"], "up": n in s.flags["stand"]} for n in book()["people"]]}


def _names(ids: list[str], josa: str) -> str:
    people = book()["people"]
    text = ", ".join(people[n]["call"] for n in ids)
    a, b = josa.split("/")
    return text + (a if (ord(text[-1]) - 0xAC00) % 28 else b)


def _system(s: GameState, npc: str) -> str:
    """이 사람의 칸. 그 판에서 실제로 나눈 말이 들어간다"""
    data, p, me = book(), book()["people"][npc], read("village/minds")["people"][npc]
    talk = s.flags.get("ai_talk", {}).get(npc, {}).get("history", [])[-10:]
    told = npc in s.flags.get("jian", [])
    shy = not told and npc not in s.flags.get("inner", []) and not s.flags.get("rise_log")      # 첫 부탁에는 속사정을 안 흘린다. 미리 친해져서 들은 사람이 앞서 간다
    return "\n\n".join(filter(None, [
        f"너는 시골 마을 사람 {me['name']}이다. {me['role']}. {me['persona']}", f"말투: {me['speech_style']}", data["scene"],
        f"너에게 걸리는 것: {p['stuck']}", f"네가 아끼는 얘기: {p['move']}" + (" 이 얘기는 네가 소담에게 직접 들려줬다." if told else ""),
        "사흘 동안 소담과 나눈 말:\n" + "\n".join(f"- {r['who']}: {r['text']}" for r in talk) if talk else "소담과는 거의 얘기해 본 적이 없다. 그래서 아직 서먹하다.",
        read("village/jian")["heart"][mood]["table"] if (mood := village_minds.heart(s, npc)) else "",
        f"너는 소담에게만 이 얘기를 털어놓았다: \"{jian.book()[npc]['inner']['line']}\" 소담이 그 마음을 알아주는 말을 하면 크게 움직인다." if npc in s.flags.get("inner", []) else "", "정하는 법:\n" + "\n".join(f"- {r}" for r in data["rules"]), data["say"].format(no=data["shy"].format(dodge=p["dodge"]) if shy else data["leak"])]))


def _prompt(s: GameState, npc: str, text: str, memories: list[str]) -> str:
    log, names = s.flags.get("rise_log", []), read("village/minds")["people"]
    past = [f"- 소담: \"{r['text']}\" → 너: \"{r['said'][npc]['line']}\"" for r in log if npc in r["said"]]
    mood = log[-1]["said"][npc]["mood"] if past else "wait"
    word = {v: k for k, v in book()["choices"].items()}[mood]
    up = [names[n]["name"] for n in s.flags["stand"]]
    return "\n\n".join(filter(None, [
        "이 저녁상에서 앞서 오간 말:\n" + "\n".join(past) if past else "", "이미 일어선 사람: " + ", ".join(up) if up else "아직 아무도 안 일어섰다.",
        "방금 들은 말에 떠오른 네 기억:\n" + "\n".join(f"- {m}" for m in memories) if memories else "",
        f"지금 네 마음: {word}", f"소담이 여섯 사람 앞에서 한 말: \"{text}\"", "너는 어떻게 하나. why, choice, line 을 정해라."]))


def _recall(s: GameState, npc: str, text: str, memory) -> list[str]:
    if not memory:
        return []
    ch = village_minds.character(read("village/minds"), s, npc)
    drawer = village_minds._Drawer(memory, npc, [m["text"] for m in ch["memories"]], ch["facts"][-1]["keywords"])
    return [r["text"] for r in drawer.recall(text, s.sid)]      # 제 기억 몇 줄과, 나와 나눈 말. 뒤를 자르면 나눈 말이 통째로 빠진다


def _clean(line: str) -> str:
    data, line = book(), " ".join(str(line).split()).strip('"「」 ')
    if not line or len(line) > data["max"] or "(" in line or any(_has(w, line) for w in data["never"]):
        raise LLMError("rise: words")
    return line


def _decide(s: GameState, npc: str, text: str, llm, memory) -> dict:
    """한 사람이 정한다. 말만 어긋났으면 정한 것은 그대로 두고 미리 써 둔 말로 바꾼다"""
    start, data = time.monotonic(), book()
    seen = _recall(s, npc, text, memory)
    got = json.loads(llm.judge(_system(s, npc), _prompt(s, npc, text, seen), SHAPE, WAIT))
    mood = data["choices"][got["choice"]]
    try:
        line = _clean(got["line"])
    except LLMError:
        line = data["people"][npc]["lines"][mood]
    return {"mood": mood, "line": line, "why": got["why"], "seen": seen, "sec": round(time.monotonic() - start, 2)}


def _each(jobs: list, run) -> list:
    """사람 수만큼 한꺼번에. 안 된 사람 자리에는 오류가 들어간다"""
    def one(ctx, job):
        try:
            return ctx.run(run, job)
        except Exception as e:                  # 한 사람이 안 돼도 나머지는 이어진다
            print(f"[rise] {job}: {e!r}", flush=True)
            return e
    with ThreadPoolExecutor(len(jobs)) as pool:
        return list(pool.map(one, [copy_context() for _ in jobs], jobs))


def _trace(path, s: GameState, npc: str, text: str, got: dict, model) -> None:
    """AI 생각 과정 화면(app/mind.py)이 읽는 기록에 한 줄"""
    steps = [{"tool": "recall", "at": 0, "input": {"query": text, "why": "이 말에 무엇이 떠오르나"}, "wrong": False, "result": "[내 기억]\n" + "\n".join(f"- (m{i}) {m}" for i, m in enumerate(got["seen"], 1))}] if got["seen"] else []
    steps.append({"tool": "reply", "at": got["sec"], "input": {"line": got["line"], "thought": got["why"]}, "wrong": False, "result": ""})
    word = {v: k for k, v in book()["choices"].items()}[got["mood"]]
    row = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "sid": s.sid, "lang": now.get(), "day": s.day, "npc": npc, "name": read("village/minds")["people"][npc]["name"], "asked": text, "truth": {"lie": False}, "steps": steps, "caught": [],
           "line": f"[{word}] {got['line']}", "action": "rise", "why": got["why"], "model": model, "ai_calls": 1, "tokens": {}, "cost": None, "sec": got["sec"]}
    try:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError as e:
        print(f"[rise] 기록을 못 적음: {e}", flush=True)


def ask(s: GameState, llm, health, memory=None, trace=None) -> None:
    """내가 한 말에 아직 앉아 있는 사람들이 저마다 답한다"""
    f, data = s.flags, book()
    text, sitting = f["wrote"].get("rise") or "…", [n for n in data["people"] if n not in f["stand"]]
    f["ai_calls"] = f.get("ai_calls", 0) + len(sitting)
    got = dict(zip(sitting, _each(sitting, lambda n: _decide(s, n, text, llm, memory))))
    rows = f.setdefault("rows", {})
    if all(isinstance(g, Exception) for g in got.values()):      # AI 가 끊겼다. 정해진 이야기로 간다
        health.lost(next(iter(got.values())))
        for k in ("rise", "stand", "rise_left", "stand_is", "stand_all", "rise_done", "rise_log", *(f"up_{n}" for n in data["people"])):
            f.pop(k, None)
        rows["rise"] = []
        return
    health.ok()
    log = f.setdefault("rise_log", [])
    for n, g in got.items():
        if isinstance(g, Exception):
            mood = log[-1]["said"][n]["mood"] if log and n in log[-1]["said"] else "wait"
            got[n] = {"mood": mood, "line": data["people"][n]["lines"][mood], "why": "", "seen": [], "sec": 0}
        elif trace:
            _trace(trace, s, n, text, g, getattr(llm, "model", None))
    log.append({"text": text, "said": {n: {"mood": g["mood"], "line": g["line"]} for n, g in got.items()}})
    new = [n for n in sitting if got[n]["mood"] == "up"]
    f["stand"] = f["stand"] + new
    f["rise_left"] -= 1
    for n in new:
        f[f"up_{n}"] = True
    left, tell = [n for n in sitting if n not in new], data["tell"]
    out = [{"who": n, "text": got[n]["line"], "face": {"up": "f3", "wait": "f2", "no": "f1"}[got[n]["mood"]], **({"up": n} if n in new else {})} for n in sorted(sitting, key=lambda n: ORDER[got[n]["mood"]])]
    say = [tell["up"].replace("{names:이/가}", _names(new, "이/가"))] if new and left else []
    if not left:
        say = [tell["all"]]
    elif new or f["stand"]:
        say.append(tell["left"].replace("{names:은/는}", _names(left, "은/는")))
    else:
        say = [tell["none"]]
    over = not left or not f["rise_left"]
    out += [{"who": "", "text": " ".join(say)}]
    if over:
        f["rise_done"], n = True, len(f["stand"])
        f["stand_is"] = "many" if n >= data["need"] else "few" if n else "none"
        f["stand_all"] = not left
        rows["push"] = [{"who": n, "text": data["people"][n]["push"]} for n in f["stand"][:2]]
        if n and left:
            out.append({"who": "", "text": tell["over"]})
    else:
        out.append({"who": "", "text": tell["last" if f["rise_left"] == 1 else "again"]})
    rows["rise"] = out


def after(s: GameState, llm, health) -> None:
    """다음 날 아침 정류장의 인사. 그 밤에 저마다 무엇을 골랐고 무슨 말을 들었는지로 쓴다. 안 되면 정해진 인사가 나온다"""
    f = s.flags
    if f.get("stand_is") not in ("many", "few") or not health.on:
        return
    data, minds = book(), read("village/minds")["people"]
    who = [n for n in data["people"] if f["stand_is"] == "many" or n in f["stand"]]
    log = f.get("rise_log", [])

    def part(n: str) -> str:
        said = [r for r in log if n in r["said"]]
        return f"{minds[n]['name']}. {minds[n]['role']}. 말투: {minds[n]['speech_style']}\n걸리던 것: {data['people'][n]['stuck']}\n아끼는 얘기: {data['people'][n]['move']}\n{data['after']['up' if n in f['stand'] else 'sat']}\n" + "\n".join(f"소담: \"{r['text']}\" → 대답: \"{r['said'][n]['line']}\"" for r in said[-2:])
    shape = {"type": "object", "properties": {"line": {"type": "string"}}, "required": ["line"], "additionalProperties": False}
    f["ai_calls"] = f.get("ai_calls", 0) + len(who)
    got = _each(who, lambda n: _clean(json.loads(llm.judge(data["after"]["system"], data["after"][f["stand_is"]] + "\n\n" + part(n), shape, WAIT))["line"]))
    if any(isinstance(g, Exception) for g in got):      # 한 사람이라도 안 되면 다 정해진 인사로. 섞이면 말이 어긋난다
        return
    rows = {f"epi_{n}": [{"who": n, "text": g, "face": "f2"}] for n, g in zip(who, got)}
    f["rows"] |= rows
    f["epi"] = True
