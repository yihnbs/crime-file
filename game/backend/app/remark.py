"""하루 끝 화면의 「형사의 한마디」. 하루에 한 번만 짓고 판에 적어 둔다 (flags.remark). 다시 열어도 새로 부르지 않는다.

AI 가 켜져 있으면 Claude Haiku 5.5 가 한두 문장을 쓴다. 넘기는 것은 플레이어가 이미 보거나 들은 것뿐이다:
모은 증거, 적어 둔 증언과 그중 깨뜨린 것, 오늘 심문한 사람과 오간 말, 남은 생명칸. 누가 범인인지, 어느 증언이 아직 거짓말인지, 무엇이 남았는지는 안 넘긴다.
꺼져 있거나, 횟수를 다 썼거나, 늦거나, 하면 안 되는 말을 하면 정해 둔 한마디다. 글은 server.json 의 remark.*
"""
from . import days, rules
from .content import Content
from .lang import tr
from .llm import Health, LLMError, Slow
from .npc_agent import GAME_CALLS, contains_secret
from .psych import limit_sentences
from .state import GameState

WAIT = 10.0                        # AI 를 이만큼만 기다린다 (초)
MAX = 160                          # 이보다 길면 한마디가 아니다


def mood(s: GameState) -> str:
    """low 생명칸이 적다 · good 거짓말을 깼다 · stuck 아직 아무것도 못 깼다"""
    broke = any(n.contradicted for n in s.npc.values()) or any(s.flags.get("xbroken", {}).values())
    return "low" if s.lives <= 2 else "good" if broke else "stuck"


def brief(content: Content, s: GameState) -> str:
    """AI 에게 보여 줄 전부"""
    broken = {l for n in s.npc.values() for l in n.contradicted} | {l for v in s.flags.get("xbroken", {}).values() for l in v}
    who, rows = days.people(content), lambda xs: "\n".join(f"- {x}" for x in xs) or "-"      # noqa: E731
    said = days.noted(content, s)
    line = lambda t: f"{who[t.npc]['name']}: {t.text}"      # noqa: E731
    npc = s.interrogated.get(str(s.day))
    talk = [f"{h['who']}: {h['text']}" for h in s.npc[npc].history] if npc else []
    return tr("remark.brief", lives=s.lives, clues=rows("{name}: {text}".format(**days.clue_text(content, s, c)) for c in s.clues), said=rows(map(line, said)),
              broken=rows(line(t) for t in said if t.lie_id in broken), talk=rows(talk))


def written(content: Content, s: GameState, llm, health: Health) -> str | None:
    """AI 가 쓴 한마디. 못 쓰면 None"""
    try:
        line = limit_sentences(llm.say(tr("remark.system"), brief(content, s), WAIT), 2)
    except LLMError as e:
        print(f"[remark] LLM 오류 → 정해 둔 한마디: {e}", flush=True)
        if not isinstance(e, Slow):
            health.lost(e)
        return None
    health.ok()
    hidden = [f for n in content.characters for f in rules.hidden_facts(content, s, n)]
    return line if line and len(line) <= MAX and not contains_secret(line, hidden) else None


def remark(store, load, now, sid: str, llm, health: Health) -> str:
    """오늘의 한마디. load 판 열기 · now 이 순간의 내용. AI 를 기다리는 동안 다른 부름이 판을 고칠 수 있으므로, 적기 직전에 다시 연다"""
    s = load(sid)
    day, done = str(s.day), s.flags.get("remark", {})
    set_line = tr(f"remark.{mood(s)}")
    if day in done:
        return done[day] or set_line
    ask = health.on and hasattr(llm, "say") and s.flags.get("ai_calls", 0) < GAME_CALLS
    s.flags["remark"] = done | {day: ""}              # 부르기 전에 적는다. 답이 오기 전에 또 물어도 두 번 안 부른다
    if ask:
        s.flags["ai_calls"] = s.flags.get("ai_calls", 0) + 1
    store.save(s)
    line = written(now(s), s, llm, health) if ask else None
    if line:
        s = load(sid)
        s.flags.setdefault("remark", {})[day] = line
        store.save(s)
    return line or set_line
