"""하루 마감. 그날이 끝나면 인물이 둘씩 만나 이야기한다. 토막(days.json 의 kind: close)의 close 에 다 적혀 있다.

어떤 말이 퍼지는지는 대본이 정한다. 깃발과 다음 날 대사는 AI 가 무엇을 쓰든 똑같다 (days.settle). 여기서는 그 말을 어떻게 주고받는지만 AI 가 쓴다.
- game, lang  : 게임 이름, 이 대화를 쓰는 언어
- lead, tail  : 하루 끝 화면에서 만난 사람들의 위아래에 놓이는 글
- pairs       : 만나는 쌍 [{place, lines}]. lines 는 미리 써 둔 대화이자 말투의 본보기. 두 사람이 번갈아 두 번씩
- cast        : {사람: {speech 말투, knows 아는 것, wants 마음, must 꼭 나와야 하는 말, never 나오면 버리는 말}}
- never       : 누가 말하든 나오면 버리는 말
두 사람은 따로 부른다. 자기가 아는 것과 제가 한 말, 상대가 방금 한 말만 받는다. never 는 AI 에게 알리지 않는다: 숨길 게 있다고 하면 수상하게 군다.
늦거나 실패하거나 하면 안 되는 말을 한 쌍은 미리 써 둔 대화다. 나눈 말은 판(nights)에만 두고 결말 뒤 되돌아보기에서만 나간다.
"""
import re
import time
from concurrent.futures import ThreadPoolExecutor, wait
from contextvars import copy_context

from . import days
from .lang import now, tr
from .llm import Health, LLMError, Slow
from .npc_agent import GAME_CALLS, _has
from .psych import limit_sentences

WAIT = 8.0                         # 두 쌍을 다 합쳐 이만큼만 기다린다 (초)
ORDER = re.compile(r"반말|존댓말|말투|한두 문장|문장으로|\d+ ?자 |대사|해야 한다")      # 말이 아니라 받은 지시를 되풀이했다 (이 대화는 한국어로만 쓴다)
MAX = 100                          # 한 번에 하는 말이 이보다 길면 버린다


class Bad(LLMError):
    """AI 와 이어지기는 했는데 그 말을 못 쓴다"""


def _turn(c: dict, p: dict, names: dict, said: list[dict], lang: str) -> tuple[str, str]:
    """이번에 말할 사람에게 줄 글"""
    two = days.pair(p)
    who, other = two[len(said) % 2], two[1 - len(said) % 2]
    me, mine = c["cast"][who], [l["text"] for l in said if l["who"] == who]
    system = tr("close.system", lang, game=c["game"], name=names[who]["name"], other=names[other]["name"], place=p["place"], speech=me["speech"], knows=me["knows"], wants=me["wants"],
                sample=" / ".join(l["text"] for l in p["lines"] if l["who"] == who))
    ask = [tr("close.heard", lang, other=names[other]["name"], line=said[-1]["text"]) if said else tr("close.open", lang)]
    if mine:
        ask.append(tr("close.mine", lang, line=mine[-1]))
    elif me.get("must"):
        ask.append(tr("close.must", lang, words=" / ".join(me["must"])))
    return system, "\n".join(ask)


def _written(c: dict, p: dict, names: dict, llm, until: float, lang: str, used: list) -> list[dict]:
    """AI 가 쓴 한 쌍의 대화. 못 쓰면 LLMError"""
    said: list[dict] = []
    for l in p["lines"]:
        who, left = l["who"], until - time.monotonic()
        if left < .5:
            raise Bad("slow")
        used.append(who)
        line = limit_sentences(llm.say(*_turn(c, p, names, said, lang), left).strip().removeprefix(names[who]["name"] + ":"), 2)
        if not line or len(line) > MAX or "\n" in line or ORDER.search(line) or any(_has(w, line) for w in c["never"] + c["cast"][who].get("never", [])):
            raise Bad("line")
        said.append({"who": who, "text": line})
    for who in days.pair(p):
        mine = " ".join(l["text"] for l in said if l["who"] == who)
        if not all(_has(w, mine) for w in c["cast"][who].get("must", [])):
            raise Bad("must")
    return said


def talk(store, load, sid: str, b: dict, names: dict, llm, health: Health) -> None:
    """마감 하나에 한 번만. AI 를 기다리는 동안 다음 날로 넘어갈 수 있으므로, 적기 직전에 판을 다시 연다"""
    s, c = load(sid), b["close"]
    days.settle(s, b)
    night, most, calls = s.nights[b["id"]], sum(len(p["lines"]) for p in c["pairs"]), s.flags.get("ai_calls", 0)
    ask = c.get("lang") in (None, now.get()) and not night["asked"] and health.on and hasattr(llm, "say") and calls + most <= GAME_CALLS
    night["asked"] = True                             # 부르기 전에 적는다. 화면을 다시 열어도 두 번 안 부른다
    if ask:
        s.flags["ai_calls"] = calls + most            # 먼저 다 센 것으로 적고, 안 부른 만큼은 끝나고 돌려준다
    store.save(s)
    if not ask:
        return
    until, lang, used = time.monotonic() + WAIT, c.get("lang") or now.get(), []
    pool = ThreadPoolExecutor(len(c["pairs"]))
    jobs = [pool.submit(copy_context().run, _written, c, p, names, llm, until, lang, used) for p in c["pairs"]]
    done, _ = wait(jobs, timeout=WAIT)
    pool.shutdown(wait=False)                         # 늦는 부름은 기다리지 않는다. 그 답은 안 쓴다
    got = []
    for j in jobs:
        e = j.exception() if j in done else Bad("slow")
        got.append(None if e else j.result())
        if e:
            print(f"[close] 미리 써 둔 대화로: {type(e).__name__} {e}", flush=True)
            if not isinstance(e, (Bad, Slow)):
                health.lost(e)
    if any(got):
        health.ok()
    s = load(sid)
    s.flags["ai_calls"] = max(0, s.flags.get("ai_calls", 0) - most + len(used))
    s.nights[b["id"]]["talks"] = [new or old for new, old in zip(got, s.nights[b["id"]]["talks"])]
    store.save(s)
