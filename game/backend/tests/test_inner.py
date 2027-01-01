"""마음이 열려야 듣는 얘기, 같은 말 되풀이, 피하면 하나는 내놓기"""
import json
import re
from pathlib import Path

from app import days, jian, rise, village_minds
from app.content import load_village
from app.lang import read
from app.npc_agent import contains_secret, refrain
from app.state import new_state

V = load_village()
SIX = ("gapsu", "jeongsik", "suncheol", "malsuk", "chunho", "eunchan")


def third(npc, trust):
    s = new_state(V)
    s.flags["case"], s.day = "village", 1
    days.enter(V, s, "v3_day")
    s.day = 3
    s.clues = [*s.clues, "V_SEEN"]
    s.flags["ai_talk"] = {npc: {"trust": trust}}
    return s


def test_only_an_open_heart_tells():
    data = read("village/minds")
    for n in SIX:
        line = jian.book()[n]["inner"]["line"]
        warm, cold = village_minds.character(data, third(n, 70), n), village_minds.character(data, third(n, 50), n)
        assert line in warm["persona"] and line not in str(cold)
        assert not contains_secret(line, [f for f in warm["facts"] if f["id"] == "hidden"]), n
        assert re.search(jian.book()[n]["inner"]["keys"], line)


def test_telling_it_counts_once_and_reaches_the_table():
    s = third("gapsu", 70)
    line = jian.book()["gapsu"]["inner"]["line"]
    before = rise._system(s, "gapsu")
    assert jian.opened(s, "gapsu", line) and not jian.opened(s, "gapsu", line)
    assert line not in before and line in rise._system(s, "gapsu")
    assert "털어놓는다" not in village_minds.character(read("village/minds"), s, "gapsu")["persona"]


def test_day_two_stays_closed():
    s = third("gapsu", 70)
    s.day = 2
    assert not jian.inner(s, "gapsu")


def test_a_phrase_said_twice_is_a_refrain():
    rows = ["그 애는 금요일 첫차로 집에 갔어. 밥 먹었어?", "글쎄, 금요일 첫차로 집에 갔다니까.", "국이 좀 짜지?"]
    assert "금요일첫차로집에" in refrain(rows)[0]
    assert not refrain(rows[1:])


def test_a_dodge_is_paid_with_a_near_fact():
    from types import SimpleNamespace as N

    from app.suspect import Suspect
    facts = [{"id": "a", "text": "복도에서 구두 소리를 들었어요."}, {"id": "b", "text": "커피를 샀어요."}]
    who = N(t={"player_text": "복도에서 뭐 들었어요?", "allowed": facts}, ns=N(revealed=[]))
    assert Suspect.owed(who, ["그건 모르겠어요."])["id"] == "a"
    assert not Suspect.owed(who, ["네, 그랬어요."])
    who.t["player_text"] = "생일이 언제예요?"
    assert not Suspect.owed(who, ["그건 모르겠어요."])


def test_words_i_never_said_are_not_mine():
    from types import SimpleNamespace as N

    from app.suspect import Suspect, says
    who = N(t={"player_text": "그날 밤에 뭐 했어요?"}, npc="sunja", s=N(log=[]), ns=N(history=[]), agent=N(player=N(names=lambda: {"형사"})))
    line = "아까 11시 40분이라길래 걸레 빨았다고 했잖아."
    assert says("quotes", line) and Suspect.unheard(who, line)
    who.s.log = [{"npc": "sunja", "asked": "11시 40분에 어디 있었어요?"}]
    assert not Suspect.unheard(who, line)
    assert not says("quotes", "11시 40분에 화장실에서 걸레를 빨았어.")


def test_the_first_no_at_the_table_keeps_the_reason():
    s, shy = third("gapsu", 50), read("village/rise")["people"]["gapsu"]["dodge"]
    assert shy in rise._system(s, "gapsu")
    s.flags["inner"] = ["gapsu"]
    assert shy not in rise._system(s, "gapsu")
    s.flags.update(inner=[], rise_log=[{"text": "가요", "said": {}}])
    assert shy not in rise._system(s, "gapsu")


def test_sera_answers_what_i_asked_about_her_sleep():
    o = json.loads((Path(__file__).parent.parent / "content/lang/ko/witness/odd.json").read_text())
    assert not re.search(o["sera.asleep.say"], "자다 깼을 때 다인이가 집에 없는 건 바로 알았어?")
    assert re.search(o["sera.asleep.say"], "뭐에 깼어?")


def test_asking_for_a_room_in_my_own_words_counts():
    from app import extras
    s = new_state(V)
    s.flags["case"] = "village"
    days.enter(V, s, "v1_walk")
    c = days.at(V, s)
    assert days.lead(c, s).startswith("민박집 아주머니에게")
    assert extras.guess(c, s, "hyesuk", "혹시 오늘 묵을 방 있을까요?", None) == "room"
    s.flags["v1_room_ok"] = True
    assert days.lead(c, s).startswith("방은 구했다")
    assert extras.guess(c, s, "hyesuk", "그럼 방에 들어갈게요", None) == "enter"
