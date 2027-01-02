"""소문 내기 (수상한 마을 셋째 날). 내가 지어낸 말 한마디가 세 사람을 거치며 바뀐다.

무슨 소문인지(kind)에 따라 사람들이 하는 짓은 대본이 정한다 (days.json 의 v3_rumor). 말이 어떻게 바뀌는지만 AI 가 쓴다.
늦거나 틀리거나 AI 가 꺼져 있으면 미리 써 둔 말로 퍼진다 (content/village/rumor.json).
"""
import re

from .lang import BASE, now, read
from .llm import LLMError
from .npc_agent import GAME_CALLS, _has
from .state import GameState

WAIT, MAX = 18.0, 75
BESIDE = {"gapsu": [132, 112], "malsuk": [96, 96], "suncheol": [82, 130], "me": [156, 126]}      # 그 사람 바로 옆자리 (village.js 의 v3_rumor)


def _kind(data: dict, text: str) -> str:
    return next((k for k, w in data["read"].items() if re.search(w, text)), "other")


def _written(data: dict, text: str, chain: list[str], llm) -> tuple[str | None, list[str]]:
    who = [data["people"][n] for n in chain]
    got = [re.sub(r"^[\s\d.)\-]*(?:[^\s:]{1,8}:\s*)?", "", l).strip().strip('"「」') for l in llm.say(data["system"], data["prompt"].format(text=text, **{k: v for i, w in enumerate(who, 1) for k, v in ((f"n{i}", w["name"]), (f"s{i}", w["speech"]))}), WAIT).splitlines() if l.strip()]
    if len(got) != 4:
        raise LLMError("rumor: lines")
    kind, lines = data["kinds"].get(got[0]), got[1:]
    if any(len(l) > MAX or not l or _has(w, l) for l in lines for w in data["never"]):
        raise LLMError("rumor: words")
    return kind, lines


def spread(s: GameState, llm, health) -> None:
    data, wrote = read("village/rumor"), s.flags.setdefault("wrote", {})
    text = wrote.get("rumor") or data["blank"]
    s.flags.pop("rumor_held", None)
    if re.search(data["hold"], text):                     # 경찰 얘기는 하면 안 된다. 내가 스스로 말을 바꾼다
        text, s.flags["rumor_held"] = data["blank"], True
    wrote["rumor"] = text
    to = s.flags.get("rumor_to", "gapsu")
    chain, kind = data["chain"][to], _kind(data, text)
    lines = [l.format(text=text) for l in data["lines"][kind]]
    if now.get() == BASE and health.on and hasattr(llm, "say") and s.flags.get("ai_calls", 0) < GAME_CALLS:
        s.flags["ai_calls"] = s.flags.get("ai_calls", 0) + 1
        try:
            seen, lines = _written(data, text, chain, llm)
            kind = seen if kind == "other" and seen else kind
            health.ok()
        except Exception as e:                            # 무슨 일이 나도 소문은 퍼진다
            print(f"[rumor] 미리 써 둔 말로: {e!r}", flush=True)
    s.flags["rumor_is"] = data["sort"][kind]
    wrote["rumor_last"] = lines[-1]
    s.flags["rows"] = {"rumor": [{"who": n, "text": l, "come": {n: [*BESIDE[to], to]}} for n, l, to in zip(chain, lines, [*chain[1:], "me"])]}      # 다음 사람을 찾아가서 말하고, 끝에는 나한테 돌아온다
