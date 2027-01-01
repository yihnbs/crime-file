"""대화가 끝난 뒤 인물이 스스로 하는 일 (지금은 「상장 전야」의 용의자 셋).

1. 방금 나와 얘기한 사람이 정한다: 다른 사람에게 알린다 (tell) / 혼자 알고 있는다 (keep)
2. 전해 들은 사람이 정한다: 형사에게 먼저 다가가 말을 건다 (go) / 모르는 척한다 (stay)
   아무에게도 안 알렸으면, 멀리서 둘이 얘기하는 것을 본 사람(eyes)이 정한다. 그 사람은 무슨 얘기였는지 모른다
go 를 고르면 화면에서 그 사람이 걸어와 말을 건다 (js/visit.js). 전해 들은 것은 그 사람의 기억에 남아 뒤의 대답과 심문에 쓰인다.

둘은 따로 부른다. 뒷사람은 앞사람이 전한 말이나 제가 본 것만 안다. AI 가 꺼졌으면 정해 둔 사람이 정해 둔 말로 온다 (content/moves.json).
여기서는 판을 저장하지 않는다. 정한 것은 기다리게 두고, 화면이 받아 갈 때(take) 적는다. 그사이 한 대화를 덮어쓰지 않게.
코드가 지키는 것: 아직 못 할 말과 비밀은 못 꺼낸다 · 한 사람은 한 토막에 한 번만 전한다 · 한 토막에 VISITS 번까지만 온다
"""
import time

from . import days, rules
from .lang import BASE, now, read
from .llm import LLMError
from .npc_agent import GAME_CALLS, contains_secret
from .psych import limit_sentences
from .state import GameState
from .suspect import HAN, made_up, says

WAIT, TURNS, MAX, LINES, VISITS = 22.0, 2, 130, 3, 2
_text = {"type": "string"}


def _tool(name: str, about: str, **props) -> dict:
    return {"name": name, "strict": True, "description": about, "input_schema": {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}}


def _spot(s: GameState) -> dict:
    """이 토막에서 누가 전했고 몇 번 왔나"""
    return s.flags.setdefault("moves", {}).setdefault(s.beat or f"day{s.day}", {"told": [], "came": []})


def due(content, s: GameState, npc: str, near: list[str]) -> list[str]:
    """이 사람이 말을 전할 수 있는 상대. 없으면 아무 일도 안 생긴다"""
    at = _spot(s)
    b = days.beat(content, s)
    if now.get() != BASE or s.flags.get("case") or s.interro or s.phase != "day" or (b and b["kind"] != "free") or npc in at["told"] or len(at["came"]) >= VISITS:
        return []
    if sum(h["who"] == read("moves")["me"] for h in s.npc[npc].history) < 2:      # 인사만 하고 간 형사 얘기는 전할 것이 없다
        return []
    return [n for n in near if n != npc and n in content.characters and n not in at["came"]]


def _knows(content, npc: str) -> str:
    """원래 아는 것: 제 설정에 적힌 일과 회사 사람들의 이름. 백수아는 '백 대리', 강태오는 '강 대표' 로도 부른다"""
    return " ".join([content.characters[npc]["persona"], *(f"{c['name']} {c['name'][0]} 대표 {c['name'][0]} 대리" for c in content.characters.values())])


def _bad(content, s: GameState, npc: str, line: str, known: str) -> str | None:
    """하면 안 되는 말이면 그 까닭. 비밀의 낱말은 형사가 꺼냈거나 전해 들은 것(known)만 쓸 수 있다"""
    rows = [*rules.hidden_facts(content, s, npc), *(f for n, c in content.characters.items() if n != npc for f in c["facts"] if f.get("secret"))]
    hidden = [{"id": f["id"], "keywords": [k]} for f in rows for k in f.get("keywords", []) if not contains_secret(known, [{"id": "", "keywords": [k]}])]
    why = read("moves")["why"]
    return why["long"] if not line or len(line) > MAX or limit_sentences(line, LINES) != line else why["secret"] if contains_secret(line, hidden) or "범인" in line or HAN.search(line) or any(says(k, line) for k in ("blame", "confess", "meta", "promise")) \
        else why["made_up"] if made_up(line, known + " " + _knows(content, npc)) else None


def _choose(content, s: GameState, npc: str, llm, system: str, brief: str, known: str, tools: list[dict], until: float) -> dict:
    """도구 하나를 골라 정한다. 못 쓸 말이면 까닭을 알려 주고 한 번 더 시킨다"""
    got = {}

    def use(name: str, args: dict) -> tuple[str, bool]:
        if line := args.get("line"):
            if why := _bad(content, s, npc, line.strip(), known):
                return why, True
        got.update(args, move=name)
        return "ok", False

    llm.investigate(system, brief, tools, use, lambda: bool(got), TURNS, read("moves")["last"], until=until)
    return got


def _who(content, npc: str) -> dict:
    c = content.characters[npc]
    a = c["agent"]
    return {"name": c["name"], "role": c["role"], "persona": c["persona"], "speech": c["speech_style"], "goal": a["goal"], "fear": a["fear"]}


def _talked(s: GameState, npc: str) -> str:
    return "\n".join(f"{h['who']}: {h['text']}" for h in s.npc[npc].history[-8:])


def decide(content, s: GameState, npc: str, near: list[str], llm, health) -> dict | None:
    """누가 누구에게 알리고, 들은 사람이 다가올지. {from, to, told, line, calls} 또는 아무 일도 없으면 None"""
    to = due(content, s, npc, near)
    if not to:
        return None
    d = read("moves")
    if not health.on or not hasattr(llm, "investigate") or s.flags.get("ai_calls", 0) + 2 > GAME_CALLS:
        x = next((x for x in d["script"] if x["from"] == npc and x["to"] in to), None)
        return x and {**x, "calls": 0}
    names, until = {n: content.characters[n]["name"] for n in to}, time.monotonic() + WAIT
    talked = _talked(s, npc)
    try:
        a = _choose(content, s, npc, llm, d["system"].format(**_who(content, npc)), d["after"].format(talked=talked, people="\n".join(f"- {n}: {names[n]} ({content.characters[n]['role']})" for n in to)), talked, [
            _tool("tell", d["tell"], to={"type": "string", "enum": to}, line=_text, why=_text), _tool("keep", d["keep"], why=_text)], until)
        told = a["line"] if a["move"] == "tell" else None
        who = a["to"] if told else next(n for n in d["eyes"] if n in to)
        mine = _talked(s, who)
        b = _choose(content, s, who, llm, d["system"].format(**_who(content, who)), d["heard" if told else "saw"].format(name=content.characters[npc]["name"], line=told, talked=mine or d["never"]), (told or "") + mine, [
            _tool("go", d["go"], line=_text, why=_text), _tool("stay", d["stay"], why=_text)], until)
        health.ok()
        return {"from": npc, "to": who, "told": told, "line": b.get("line"), "calls": 2, "why": [a["why"], b["why"]]}
    except LLMError as e:                                 # 못 정했으면 아무 일도 안 생긴 것이다. 억지로 오지 않는다
        print(f"[moves] {e}", flush=True)
        return None


def take(content, s: GameState, x: dict, memory) -> dict | None:
    """정한 것을 판에 적는다. 다가오기로 했으면 {who, line}"""
    at, d = _spot(s), read("moves")
    s.flags["ai_calls"] = s.flags.get("ai_calls", 0) + x["calls"]
    at["told"].append(x["from"])
    name, who = content.characters[x["from"]]["name"], content.characters[x["to"]]["name"]
    if x["told"]:
        memory.remember(x["from"], s.sid, d["did"].format(name=who, line=x["told"]), 3)
    memory.remember(x["to"], s.sid, d["got" if x["told"] else "spied"].format(name=name, line=x["told"]), 3)
    if not x.get("line"):
        return None
    at["came"].append(x["to"])
    ns = s.npc[x["to"]]
    ns.history.append({"who": who, "text": x["line"]})
    ns.history[:] = ns.history[-12:]
    return {"who": x["to"], "line": x["line"]}
