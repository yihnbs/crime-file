"""소문 내기 (수상한 마을 셋째 날). 내가 지어낸 말 한마디가 마을 사람들을 거치며 바뀐다.

들은 사람마다 에이전트가 하나씩 돈다. 제 기억을 뒤지거나 둘레를 살피고, 전할지 혼자 알지, 누구에게 갈지, 뭐라고 할지를 스스로 정한다 (hop).
전해 들은 사람이 다시 정한다. 아무도 안 전하면 거기서 멈춘다. 그래서 할 때마다 다르게 퍼진다. 그동안 나는 마을을 걸어 다니며 엿듣는다 (js/village/gossip.js).
무슨 소문인지(kind)에 따라 이장과 혜숙 들이 하는 짓은 대본이 정한다 (days.json 의 v3_watch).
AI 가 꺼져 있거나 첫 사람부터 안 되면 미리 써 둔 말로 정해진 차례대로 퍼진다 (content/village/rumor.json 의 chain · lines).

깃발: gossip {at 지금 소문을 쥔 사람, text 그 사람이 들은 말, log 지금까지 정한 것} · rumor_kept 누가 혼자 알기로 했다
"""
import re
import time

from . import rise
from .lang import BASE, now, read
from .llm import LLMError
from .npc_agent import GAME_CALLS, _has
from .state import GameState

WAIT, MAX = 25.0, 75
LOOKS, TURNS, HOPS = 2, 4, 5         # 한 사람이 몇 번까지 살피나, AI 를 몇 번까지 부르나, 몇 사람까지 정하나
ME = "소담"
BESIDE = {"gapsu": [132, 112], "malsuk": [96, 96], "suncheol": [82, 130], "me": [156, 126]}      # 그 사람 바로 옆자리 (village.js 의 v3_rumor)


def _kind(data: dict, text: str) -> str:
    return next((k for k, w in data["read"].items() if re.search(w, text)), "other")


def _names(data: dict) -> dict:
    people = read("village/minds")["people"]
    return {n: people[n]["name"] for n in data["spots"]}


def _tools(data: dict, to: list[str], first: bool) -> list[dict]:
    text = {"type": "string"}
    got = {"why": text, "choice": {"type": "string", "enum": [data["pass"], data["keep"]]}, "to": {"type": "string", "enum": to}, "line": text}
    if first:
        got["kind"] = {"type": "string", "enum": list(data["kinds"])}
    return [rise._tool(n, p, data["tools"][n]) for n, p in (("recall", {"query": text, "why": text}), ("look_around", {"why": text}), ("decide", got))]


def _clean(data: dict, line: str) -> str:
    line = " ".join(str(line).split()).strip('"「」 ')
    if not line or len(line) > MAX or "(" in line or any(_has(w, line) for w in data["never"]):
        raise LLMError("rumor: words")
    return line


def _decide(s: GameState, llm, memory) -> dict:
    """소문을 쥔 한 사람이 살피고 정한다. 말이 어긋나면 한 번 다시 말하게 한다"""
    data, g = read("village/rumor"), s.flags["gossip"]
    npc, log, names, me = g["at"], g["log"], _names(data), read("village/minds")["people"][g["at"]]
    told = {npc, *(x["who"] for x in log)}
    left = [n for n in names if n not in told]
    to = [names[n] for n in left] + ([ME] if log else [])      # 나한테 직접 물으러 올 수도 있다. 방금 내가 말해 준 사람만 빼고
    start, got, steps, calls = time.monotonic(), {}, [], []

    def use(name: str, args: dict) -> tuple[str, bool]:
        out, wrong = "ok", False
        if name == "decide":
            try:
                keep = args["choice"] == data["keep"]
                got.update(keep=keep, line="" if keep else _clean(data, args["line"]), to=args["to"], why=args["why"], kind=args.get("kind"))
            except LLMError:
                if any(x["tool"] == "decide" for x in steps):
                    raise
                out, wrong = data["bad"], True
        elif sum(x["tool"] != "decide" for x in steps) >= LOOKS:
            out, wrong = data["enough"], True
        elif name == "recall":
            out = "\n".join(f"- (m{i}) {m}" for i, m in enumerate(rise._recall(s, npc, args["query"], memory), 1)) or data["nothing"]
        else:
            out = "\n".join(f"- {names[n]}: {data['spots'][n]}" for n in left) or data["nobody"]
        steps.append({"tool": name, "at": round(time.monotonic() - start, 2), "input": args, "wrong": wrong, "result": out})
        return out, wrong

    system = "\n\n".join([f"너는 시골 마을 사람 {me['name']}이다. {me['role']}. {me['persona']}", f"말투: {me['speech_style']}", data["scene"], "정하는 법:\n" + "\n".join(f"- {r}" for r in data["rules"])])
    prompt = data["heard"].format(who=names[log[-1]["who"]] if log else ME, text=g["text"]) + "\n\n" + data["ask"].format(looks=LOOKS)
    llm.investigate(system, prompt, _tools(data, to, not log), use, lambda: "keep" in got, TURNS, data["enough"], data["enough"], until=start + WAIT, watch=lambda *a: calls.append(a))
    return got | {"to": next((n for n in names if names[n] == got["to"]), "me"), "steps": steps, "calls": len(calls), "sec": round(time.monotonic() - start, 2)}


def hop(s: GameState, n: int, llm, health, memory=None, trace=None) -> dict:
    """n 번째 사람이 정한 것 {who, name, keep, to, line, over}. 이미 정했으면 그대로 돌려준다 (껐다 켜도 같은 소문이 돈다). 까닭은 화면에 안 보낸다"""
    f = s.flags
    g = f["gossip"]
    log = g["log"]
    if n < len(log) or log and log[-1]["over"]:
        return log[min(n, len(log) - 1)]
    data, who = read("village/rumor"), g["at"]
    try:
        if not health.on or f.get("ai_calls", 0) + TURNS > GAME_CALLS:
            raise LLMError("off")
        got = _decide(s, llm, memory)
        health.ok()
        f["ai_calls"] = f.get("ai_calls", 0) + got["calls"]
        if trace:
            word = data["keep"] if got["keep"] else f"{data['pass']} → {ME if got['to'] == 'me' else _names(data)[got['to']]}"
            rise._trace(trace, s, who, g["text"], got, getattr(llm, "model", None), word, "rumor")
    except Exception as e:                                # 무슨 일이 나도 이야기는 이어진다
        print(f"[rumor] {who}: {e!r}", flush=True)
        f["ai_calls"] = f.get("ai_calls", 0) + 1
        if not log:
            raise LLMError("rumor: first") from e
        got = {"keep": True, "to": "me", "line": ""}
    if not log and f["rumor_is"] == "other" and got.get("kind"):
        f["rumor_is"] = data["sort"][data["kinds"][got["kind"]]]
    row = {"who": who, "name": _names(data)[who], "keep": got["keep"], "to": got["to"], "line": got["line"], "over": got["keep"] or got["to"] == "me" or len(log) + 1 >= HOPS}
    log.append(row)
    if row["keep"]:
        f["rumor_kept"] = True
    else:
        g["at"], g["text"] = row["to"], row["line"]
        f["wrote"]["rumor_last"] = row["line"]
    return row


def spread(s: GameState, llm, health, memory=None, trace=None) -> None:
    data, wrote = read("village/rumor"), s.flags.setdefault("wrote", {})
    text = wrote.get("rumor") or data["blank"]
    for k in ("rumor_held", "gossip", "rumor_kept", "rumor_script"):
        s.flags.pop(k, None)
    if re.search(data["hold"], text):                     # 경찰 얘기는 하면 안 된다. 내가 스스로 말을 바꾼다
        text, s.flags["rumor_held"] = data["blank"], True
    wrote["rumor"] = wrote["rumor_last"] = text
    to, kind = s.flags.get("rumor_to", "gapsu"), _kind(data, text)
    s.flags["rumor_is"] = data["sort"][kind]
    if now.get() == BASE and health.on and hasattr(llm, "investigate"):
        s.flags["gossip"] = {"at": to, "text": text, "log": []}
        try:
            hop(s, 0, llm, health, memory, trace)
            return
        except LLMError:
            del s.flags["gossip"]
    chain, s.flags["rumor_script"] = data["chain"][to], True
    lines = [l.format(text=text) for l in data["lines"][kind]]
    wrote["rumor_last"] = lines[-1]
    s.flags["rows"] = {"rumor": [{"who": n, "text": l, "come": {n: [*BESIDE[to], to]}} for n, l, to in zip(chain, lines, [*chain[1:], "me"])]}      # 다음 사람을 찾아가서 말하고, 끝에는 나한테 돌아온다
