"""1일차에 새면 안 되는 것. 글을 고칠 때마다 돌린다. 2, 3일차에만 쓸 글은 content/later.json에 둔다."""
import json
import re
from dataclasses import fields

import pytest

from app import rules, weave
from app.content import CONTENT_DIR, Content, load_content
from app.llm import MockLLM
from app.memory import FakeEmbedder, Memory
from app.npc_agent import NpcAgent, build_system
from app.state import new_state

# 2일차 이후에야 나오는 말. 1일차 글과 AI에게 넘기는 글 어디에도 없어야 한다.
FORBIDDEN = re.compile(
    r"피싱|음성|합성|복제|변작|인터넷전화|예약 ?(전화|발신)|회의 녹음|녹음 파일|생성형|"        # 전화가 가짜다
    r"노란|노랑|골목|빨래|손을 씻|손 씻|물비누|종이 타월|'됐다'|몇 시냐고|맨 앞줄|"               # 수아가 남긴 자국
    r"자백서|대리 결재|승인자|시키는 대로|대리님 이름으로|제 이름으로|"                            # 왜
    r"젊은 (여자|목소리)|여자 목소리|내리쳤|때려 죽|때려죽|"                                        # 누가
    r"작전 세력|주가 ?조작|시체를 봤|이미 죽어|"                                                    # 대표가 숨긴 것
    r"21:48|21시 48분|21:50|21시 50분|9시 50분")                                                    # 옛 시각


@pytest.fixture(scope="module")
def c():
    return load_content()


def strings(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from strings(v, f"{path}.{k}")
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from strings(v, f"{path}[{v.get('id', i) if isinstance(v, dict) else i}]")
    elif isinstance(o, str):
        yield path, o


def day1_texts(c):
    """플레이어가 보거나 AI에게 넘어가는 글 전부. 검열용 keywords와 1일차에 못 얻는 K1만 뺀다."""
    for f in fields(Content):
        if f.name == "days":
            continue                    # 2일차부터의 글. 그날이 되기 전에 안 새는지는 test_days.py 가 본다
        for path, text in strings(getattr(c, f.name), f.name):
            if ".keywords" not in path and not path.startswith("clues.K1"):
                yield path, text


def test_nothing_from_later_days_in_day1_text(c):
    bad = [(p, FORBIDDEN.search(t).group(), t[:40]) for p, t in day1_texts(c) if FORBIDDEN.search(t)]
    assert not bad, bad


def test_later_json_is_not_loaded_by_the_game(c):
    later = json.loads((CONTENT_DIR / "later.json").read_text(encoding="utf-8"))
    assert "later" not in {f.name for f in fields(Content)}
    assert FORBIDDEN.search(json.dumps(later, ensure_ascii=False))      # 검사하는 말이 실제로 거기 있다
    app_dir = CONTENT_DIR.parent / "app"
    assert not [p.name for p in app_dir.glob("*.py") if "later" in p.read_text(encoding="utf-8")]


def test_ai_is_not_told_who_did_it(c):
    """AI에게 가는 글 그대로를 본다: 신뢰 최고, 낮과 밤, 화제마다."""
    class Rec(MockLLM):
        seen = []

        def reply(self, spec):
            self.seen.append(spec.system + "\n" + spec.prompt)
            return super().reply(spec)

    llm = Rec()
    agent = NpcAgent(c, Memory(c, FakeEmbedder()), llm)
    for night in (False, True):
        for npc, ch in c.characters.items():
            for topic in [t["id"] for t in ch["topics"]] + [None]:
                s = new_state(c)
                s.phase, s.npc[npc].trust = "day", 95
                if night:
                    s.clues += ["K2", "T1"]
                agent.run(s, npc, "" if topic else "솔직하게 말해 보세요. 뭘 숨기고 있습니까?", topic=topic,
                          room="interrogation" if night else None)
    text = "\n".join(llm.seen)
    assert len(llm.seen) >= 24 and not FORBIDDEN.search(text), FORBIDDEN.search(text)
    for npc, ch in c.characters.items():
        for f in ch["facts"]:
            if f.get("secret"):
                assert f["id"] not in text and f["text"] not in text
    # 신뢰로 잠근 말은 설명(persona)에도 미리 써 두지 않는다
    for ch in c.characters.values():
        system = build_system(ch).replace(" ", "")
        for f in ch["facts"]:
            for kw in f.get("keywords", []):
                assert kw.replace(" ", "") not in system, (ch["id"], f["id"], kw)


def test_everyone_asks_about_the_call_except_sua(c):
    """다시 할 때 보이는 단서: 다들 그 전화를 궁금해하는데 수아만 안 묻는다."""
    ask = re.compile(r"전화로|뭐라고 했습니까|뭐라 그랬대|그 전화|전화했다며")
    said = {n: " ".join(t for _, t in strings([ch["facts"], ch["lies"], ch["scripted"]])) for n, ch in c.characters.items()}
    said |= {n: " ".join(t for _, t in strings([x["greet"], x["topics"], x["present"]])) for n, x in c.extras.items()}
    said["jiho"] = " ".join(l["text"] for l in c.objects["server_door"]["then"])
    assert {n for n, t in said.items() if ask.search(t)} == {"boss", "sunja", "guard", "owner", "kim", "jiho"}


def test_sua_does_not_point_at_anyone_or_offer_proof(c):
    sua = c.characters["sua"]
    said = " ".join([f["text"] for f in sua["facts"] if not f.get("secret")] + list(sua["scripted"].values()))
    assert not re.search(r"영수증|\d분|싸우|다투|들으신|나온 거|뭐 좀", said), said
    assert "쯤" in c.fact("sua", "sua_night")["text"]               # 분까지 말하는 팀인데 어젯밤만 '쯤'
    labels = [t["label"] for x in c.extras.values() for t in x["topics"]]
    assert not [l for l in labels if "수아" in l]                    # 조연에게 수아를 콕 집어 묻는 화제가 없다


def test_day1_clues_are_all_reachable_except_locked_phone(c):
    s = new_state(c)
    rules.end_day(s)
    got = set(s.clues) | {o.get("clue") for o in c.objects.values()} | {d["clue"] for d in c.docs}
    got |= {t.get("clue") for x in c.extras.values() for t in x["topics"]}
    assert set(c.clues) - got == {"K1"}                              # 휴대폰 잠금은 2일차에 풀린다


def test_one_locked_doc_opens_with_a_warrant(c):
    locked = [d for d in c.docs if d["locked"]]
    assert [d["id"] for d in locked if d["unlock"] == "warrant" and d["clue"]] == ["d_card_boss"]
    assert not [d["title"] for d in locked if "수아" in d["title"]]   # 잠긴 문서도 제목은 검색에 보인다


def test_doc_links_and_glossary_words_exist(c):
    ids = {d["id"] for d in c.docs}
    assert not [(d["id"], l) for d in c.docs for l in d["links"] if l not in ids]
    body = " ".join(d["title"] + " " + d["body"] for d in c.docs)
    assert not [g["term"] for g in c.glossary if g["term"] not in body]


def test_lines_are_short_enough_to_say(c):
    """한 번에 세 문장까지, 조연과 장면 대사는 한 줄 60자 안쪽."""
    from app.psych import limit_sentences
    for ch in c.characters.values():
        for t in [f["text"] for f in ch["facts"]] + [l["statement"] for l in ch["lies"]] + list(ch["scripted"].values()):
            assert limit_sentences(t) == t, t
    lines = [l for x in c.extras.values() for t in x["topics"] for l in t["lines"]]
    lines += [l for x in c.extras.values() for v in x["present"].values() for l in v]
    asks = [o for l in c.scenes["autopsy"] for o in l.get("ask", [])]
    lines += [l["text"] for n in ("arrival", "autopsy") for l in c.scenes[n]] + [o["text"] for o in asks] + [l["text"] for o in asks for l in o["then"]]
    assert not [l for l in lines if len(l) > 60]


def test_broken_lie_is_not_repeated_at_night(c):
    """낮에 깨진 '8시 반에 나왔다'를 밤에 또 하지 않는다."""
    s = new_state(c); s.clues += ["CALL", "P1", "K2", "T1"]
    agent = NpcAgent(c, Memory(c, FakeEmbedder()), MockLLM())
    agent.run(s, "boss", "", topic="last_night")
    agent.run(s, "boss", "", present={"clue": "P1", "lie_id": "boss_home"})
    agent.run(s, "boss", "", topic="last_night")
    agent.run(s, "boss", "", present={"clue": "T1", "lie_id": "boss_out"})
    assert "boss_out" in s.npc["boss"].contradicted
    for _ in range(4):
        out = agent.run(s, "boss", "", topic="last_night")
        assert "8시 반" not in out["line"], out["line"]
    assert "8시 반" not in " ".join(f["text"] for f in rules.allowed_facts(c, s, "boss"))      # AI에게도 안 넘긴다


def test_second_answer_is_not_the_same_as_the_first(c):
    """이미 들은 말은 짧게. 심문실에서 낮 대사가 그대로 나오지 않는다."""
    mem = Memory(c, FakeEmbedder())
    for npc in ("sua", "boss", "sunja"):
        for topic in c.characters[npc]["topics"]:
            if topic["id"] in weave.book("talks").get(npc, {}) and "say" not in topic:
                continue                    # 이어지는 대화에만 있는 화제 (test_weave.py 가 본다)
            s = new_state(c); s.clues += ["CALL"]
            agent = NpcAgent(c, mem, MockLLM())
            first = agent.run(s, npc, "", topic=topic["id"])["line"]
            s.clues += ["K2", "T1"]
            assert agent.run(s, npc, "", topic=topic["id"])["line"] != first, (npc, topic["id"], first)


def test_sunja_speaks_one_way(c):
    dialect = re.compile(r"니께|잖여|이여[.?!, ]|구먼|했슈")
    bad = [(p, t[:40]) for p, t in day1_texts(c) if dialect.search(t) and not p.endswith("speech_style")]
    assert not bad, bad


def test_autopsy_leaves_the_deduction_to_the_player(c):
    """전화가 가짜라는 것과 누구 말이 안 맞는지는 플레이어가 고른다. 대본이 먼저 말해 버리지 않는다"""
    lines = c.scenes["autopsy"]
    asks = [i for i, l in enumerate(lines) if "ask" in l]
    assert len(asks) == 2
    for i in asks:
        assert sum(bool(o.get("ok")) for o in lines[i]["ask"]) == 1 and all(o["then"] for o in lines[i]["ask"])
    assert not [l for l in lines[:asks[0] + 1] if "가짜" in l["text"] or "인 척" in l["text"]]
