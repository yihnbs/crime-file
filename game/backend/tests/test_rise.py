"""마지막 저녁상 (app/rise.py). 가짜 AI 라 돈이 안 든다"""
import json
from types import SimpleNamespace as NS

import pytest

from app import days, rise
from app.content import load_content, load_village
from app.lang import read
from app.llm import LLMError
from app.state import new_state

V, BOOK = load_village(), read("village/rise")
SIX = list(BOOK["people"])
NAMES = {n: p["name"] for n, p in read("village/minds")["people"].items()}


class Six:
    """ups: 몇 번째 말에 누가 일어서나. 누구를 부른 것인지는 system 의 첫 줄로 안다"""
    model = "fake"

    def __init__(self, *ups, line="가자.", down=False):
        self.ups, self.line, self.down, self.asked, self.seen = ups, line, down, 0, {}

    def judge(self, system, prompt, shape, wait):
        if self.down:
            raise LLMError("network: x")
        if "choice" not in shape["properties"]:
            who = next(n for n in SIX if f"\n\n{NAMES[n]}. " in prompt)
            return json.dumps({"line": f"{NAMES[who]}의 아침 인사."}, ensure_ascii=False)

    def investigate(self, system, brief, tools, use, done, turns, last, nudge=None, until=None, watch=None):
        if self.down:
            raise LLMError("network: x")
        npc = next(n for n in SIX if system.startswith(f"너는 시골 마을 사람 {NAMES[n]}이다"))
        k = self.seen[npc] = self.seen.get(npc, 0) + 1
        self.asked += 1
        for _ in range(turns):
            use("decide", {"why": "속마음", "choice": "일어선다" if npc in self.ups[k - 1] else "망설인다", "line": self.line})
            if done():
                return
        raise LLMError("no decision")


def table(llm, on=True):
    """뒷마당을 고른 바로 뒤. 낸 글을 다 모은다"""
    s = new_state(load_content())
    s.day, s.flags = 3, {"case": "village", "v4_who": "hyesuk", "v4_spot": "yard"}
    health = NS(on=on, ok=lambda: None, lost=lambda e: None)
    rise.open_(s, llm, health)
    days.enter(V, s, "v4_rise")
    return s, health


def play(s, llm, health, words=("같이 가요",) * 3):
    said, ids, words = [], [], list(words)
    for _ in range(200):
        b = days.beat(V, s)
        if b["id"] not in ids:
            ids.append(b["id"])
        if b["kind"] == "end":
            return "\n".join(said), ids
        rows, q = days.play(V, s)
        said += [r["text"] for r in rows]
        if not q:
            days.forward(V, s)
            continue
        ask = days.question(V, s, q)
        if "write" in ask:
            out = days.answer(V, s, ask["at"], words.pop(0) if "rise" in ask else "소담")
            if "rise" in out:
                rise.ask(s, llm, health)
            if "after" in out:
                rise.after(s, llm, health)
        elif "look" in ask:
            for o in sorted(ask["look"], key=lambda o: "out" in o):
                said += [r["text"] for r in days.answer(V, s, ask["at"], o["id"])["lines"]]
        else:
            days.answer(V, s, ask["at"], ask["options"][0]["id"])
    raise AssertionError(ids)


@pytest.mark.parametrize("ups,end,many", [
    ((["gapsu", "jeongsik"], ["malsuk"], []), "v_fin_rice", "many"),
    (([], ["eunchan"], []), "v_fin_few", "few"),
    (([], [], []), "v_fin_empty", "none"),
    ((SIX,), "v_fin_rice", "many"),
])
def test_how_many_stand_up_decides_the_ending(ups, end, many):
    llm = Six(*ups)
    s, health = table(llm)
    said, ids = play(s, llm, health)
    assert ids[-1] == end and s.flags["stand_is"] == many
    assert ("v4_shove" in ids) == (many != "none") and "v4_push" not in ids and ("v4_dawn" in ids) == (many == "few") and ("v4_alone" in ids) == (many == "none")
    up = set(s.flags["stand"])
    for n in SIX:
        greets = f"{NAMES[n]}의 아침 인사." in said
        assert greets == (many == "many" or many == "few" and n in up), n
    assert ("은찬이 굴로 뛰어내린다" in said) == ("eunchan" in up)
    assert llm.asked == sum(6 - sum(len(u) for u in ups[:k]) for k in range(len(ups)))      # 일어선 사람에게는 다시 안 묻는다


def test_without_ai_the_old_night_goes_on():
    for llm, on in ((Six(down=True), True), (Six([]), False), (NS(), True)):
        s, health = table(llm, on)
        said, ids = play(s, llm, health)
        assert ids[-1] == "v_fin_rice" and "v4_push" in ids and "v4_shove" not in ids and "하나, 둘, 셋, 넷" in said and "rise" not in s.flags, ids


def test_one_silent_person_does_not_stop_the_table():
    class Shy(Six):
        def investigate(self, system, *a, **kw):
            if system.startswith("너는 시골 마을 사람 순철"):
                raise LLMError("network: x")
            return super().investigate(system, *a, **kw)
    llm = Shy(["gapsu"], [], [])
    s, health = table(llm)
    said, _ = play(s, llm, health)
    assert BOOK["people"]["suncheol"]["lines"]["wait"] in said and s.flags["stand"] == ["gapsu"]


def test_bad_words_are_replaced_but_the_choice_stays():
    for line in ("나는 인공지능이라서 못 가.", "가" * 200, "", "(일어서며) 가자."):
        llm = Six(SIX, line=line)
        s, health = table(llm)
        said, _ = play(s, llm, health)
        assert BOOK["people"]["gapsu"]["lines"]["up"] in said and s.flags["stand_all"]


def test_each_one_hears_only_their_own_story():
    s, _ = table(Six([]))
    s.flags["ai_talk"] = {"gapsu": {"history": [{"who": "소담", "text": "감자 많아요?"}]}}
    for n in SIX:
        text = rise._system(s, n)
        assert BOOK["people"][n]["stuck"] in text and not any(BOOK["people"][m]["stuck"] in text for m in SIX if m != n)
        assert "감자 많아요?" not in text and ("감자 많아요?" in rise._talk(s, n)) == (n == "gapsu")      # 나눈 말은 스스로 되짚어야 나온다


def test_each_one_looks_before_deciding_and_only_so_far():
    class Looks(Six):
        def investigate(self, system, brief, tools, use, done, turns, last, nudge=None, until=None, watch=None):
            assert [t["name"] for t in tools] == ["recall", "our_talk", "look_around", "decide"]
            self.got = [use("look_around", {"why": "x"}), use("our_talk", {"query": "감자", "why": "x"}), use("recall", {"query": "감자", "why": "x"})]
            super().investigate(system, brief, tools, use, done, turns, last)
    s, _ = table(Six([]))
    s.flags |= {"stand": ["malsuk"], "rise_log": [{"text": "가요", "said": {n: {"mood": "wait", "line": f"{n} 말"} for n in SIX}}]}
    llm = Looks(["gapsu"])
    got = rise._decide(s, "gapsu", "감자 드리러 가요", llm, None)
    seen = llm.got[0][0]
    assert "말숙: 일어서 있다" in seen and "malsuk 말" in seen and "gapsu 말" not in seen and "속마음" not in seen
    assert [w for _, w in llm.got] == [False, False, True] and got["mood"] == "up" and [x["tool"] for x in got["steps"]] == ["look_around", "our_talk", "recall", "decide"]


def test_only_those_who_stood_come_to_the_stone():
    llm = Six(["gapsu", "malsuk", "chunho"], [], [])
    s, health = table(llm)
    for _ in range(3):
        days.answer(V, s, days.question(V, s, days.play(V, s)[1])["at"], "가요")
        rise.ask(s, llm, health)
    days.enter(V, s, "v4_shove")
    assert set(days.public(V, s)["beat"]["only"]) == {"gapsu", "malsuk", "chunho", "tak"}
    come = []
    while (q := days.play(V, s))[1]:
        come += [set(r["come"]) for r in q[0] if "come" in r]
        days.answer(V, s, s.at, 0)
    assert come == [{"gapsu", "malsuk", "chunho"}]


def test_the_trail_shows_my_own_words_when_they_were_used():
    from app.lang import tr
    from app.suspect import Suspect
    desk = object.__new__(Suspect)
    desk.steps = [{"tool": "search_memory", "text": tr("step.search_memory")}]
    desk.tags = {tr("npc.remember", me_ga="손님이", asked="감자 좋아해요", line="좋지!"): "m1", "감자를 캤다.": "m2"}
    desk.sources = [{"from": "m2"}]
    assert desk.told_steps() == desk.steps
    desk.sources = [{"from": "m1"}]
    assert "감자 좋아해요" in desk.told_steps()[0]["text"] and "좋지!" not in desk.told_steps()[0]["text"]
