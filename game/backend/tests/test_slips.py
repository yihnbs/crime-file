"""말실수: 직접 친 말로만 새고, 사람이 쓴 글 그대로 나가고, 거짓말을 깰 때 먼저 짚을 수 있다. (진짜로 부르지 않는다)"""
import json

import pytest

from app import days, lives, slips
from app.content import load_content
from app.lang import LANGS, table, using
from app.llm import NpcReply
from app.npc_agent import contains_secret, plain
from app.psych import limit_sentences
from app.rules import hidden_facts
from app.state import Testimony, new_state
from tests.test_suspect import mem, play, say  # noqa: F401

READY = {"boss": lambda s: None, "sua": lambda s: s.clues.append("K2"), "sunja": lambda s: s.flags.setdefault("asked", {}).setdefault("sunja", []).append("loud")}
ID = {"boss": "slip_boss", "sua": "slip_sua", "sunja": "slip_sunja"}


def slip(line="아무 말", npc="sua", **kw):
    name, args = say(line, **kw)
    return name, args | {"slip": ID[npc]}


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("npc", ID)
def test_a_slip_goes_out_word_for_word_and_is_written_down(play, npc, lang):
    with using(lang):
        r = play([slip(npc=npc)], npc=npc, text="그날 어땠어요?", lang=lang, setup=READY[npc])
        line = table(lang, "slips")[f"{ID[npc]}.line"]
        assert r.out["line"] == line and r.out["new_testimonies"] == [ID[npc]]
        assert [(t.id, t.lie_id) for t in r.s.testimonies] == [(ID[npc], None)]
        assert r.s.flags["ai_calls"] == 1                       # 부르는 횟수는 그대로다


def test_the_same_words_count_even_if_the_id_is_missing(play):
    r = play([say("딸기 케이크요. 맛있었겠죠. …맛있었어요.")], text="케이크 맛있었어요?", setup=READY["sua"])
    assert r.out["new_testimonies"] == ["slip_sua"]


def test_a_slip_is_not_offered_before_its_time_or_twice(play):
    assert "slip_sua" not in json.dumps(play([say("네.")]).llm.sent, ensure_ascii=False, default=str)
    def twice(s):
        READY["sua"](s)
        s.testimonies.append(Testimony(id="slip_sua", npc="sua", text="딸기 케이크요. 맛있었겠죠. …맛있었어요."))
    r = play([slip("네, 맛있었어요.")], setup=twice)
    assert r.out["line"] == "네, 맛있었어요." and not r.out["new_testimonies"]


def test_button_and_silent_ai_never_slip(play):
    r = play([say("네.")], text="", topic="last_night", setup=READY["boss"], npc="boss")
    assert "slip_boss" not in [t.id for t in r.s.testimonies]


@pytest.mark.parametrize("lang", LANGS)
def test_slips_leak_nothing(lang):
    with using(lang):
        c = load_content(lang)
        for npc in ID:
            s = new_state(c)
            READY[npc](s)
            c = days.at(c, s)
            x = slips.of(npc, s)
            assert not contains_secret(x["line"], hidden_facts(c, s, npc)) and limit_sentences(x["line"], 3) == x["line"]


def test_what_i_typed_comes_back_and_nothing_else(play):
    def typed(s):
        s.log.append({"npc": "sua", "action": "answer", "thought": "", "asked": "비밀로 해 드릴게요.", "line": "네."})
        s.log.append({"npc": "boss", "action": "answer", "thought": "", "asked": "대표님한테만 한 말.", "line": "네."})
    r = play([say("비밀로 해 주신다면서요.")], [say("네. 말씀드릴게요.")], setup=typed)
    sent = json.dumps(r.llm.sent, ensure_ascii=False, default=str)
    assert "비밀로 해 드릴게요." in sent and "대표님한테만 한 말." not in sent
    assert r.row["caught"][0]["why"] == ["recalls"]              # 어디서 들은 말인지 못 대면 안 나간다
    ok = play([say("비밀로 해 주신다면서요.", sources=[{"claim": "비밀", "from": "y1"}])], setup=typed)
    assert ok.out["line"] == "비밀로 해 주신다면서요."


@pytest.fixture
def real():
    return load_content("ko")


@pytest.mark.parametrize("beat,npc", [("d2_boss", "boss"), ("final_duel", "sua")])
def test_pointing_at_a_slip_saves_one_mistake_but_does_not_break_the_lie(real, beat, npc):
    s = new_state(real)
    l = next(l for b in real.days["beats"] if b["id"] == beat for l in b["lines"] if "slip" in l)
    i = next(b for b in real.days["beats"] if b["id"] == beat)["lines"].index(l)
    s.day, s.beat, s.at = 3 if npc == "sua" else 2, beat, i
    s.clues += ["K10", "K13", "T1"]
    wrong, right = ("K13", "K10") if "pick" in l else (0, next(k for k, o in enumerate(l["ask"]) if o.get("ok")))
    c = days.at(real, s)
    assert "slip" not in days.question(c, s, days.play(c, s)[1])
    with pytest.raises(KeyError):
        days.answer(c, s, i, "slip")
    s.testimonies.append(Testimony(id=ID[npc], npc=npc, text="x"))
    assert days.question(c, s, days.play(c, s)[1])["slip"] == slips.of(npc, s)["line"]
    r = days.answer(c, s, i, "slip")
    assert not r["ok"] and r["slip"] and len(r["lines"]) > 1 and s.lives == lives.FULL
    assert "slip" not in days.question(c, s, days.play(c, s)[1])
    assert not days.answer(c, s, i, wrong)["ok"] and s.lives == lives.FULL           # 한 번은 봐준다
    assert not days.answer(c, s, i, wrong)["ok"] and s.lives == lives.FULL - 1
    assert days.answer(c, s, i, right)["ok"]


def test_the_shield_does_not_outlive_the_question(real):
    s = new_state(real)
    slips.point("slip_boss", "boss", s)
    days.enter(real, s, "d2_boss")
    lives.lose(s)
    assert s.lives == lives.FULL - 1


def test_pointing_at_sunjas_slip_in_a_talk(real):
    s = new_state(real)
    s.day = 3
    s.testimonies += [Testimony(id="slip_sunja", npc="sunja", text="x")]
    assert not slips.usable("sunja", s)                          # 아직 그 거짓말을 안 했다
    s.testimonies += [Testimony(id="sunja_mix", npc="sunja", text="x", lie_id="sunja_mix")]
    assert slips.usable("sunja", s)["then"]
    slips.point("slip_sunja", "sunja", s)
    assert not slips.usable("sunja", s) and s.flags["shield"] == "sunja"
