import copy
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.content import load_content
from app.llm import LLMError, MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store


@pytest.fixture(scope="module")
def mem():
    return Memory(load_content(), FakeEmbedder())


@pytest.fixture
def client(tmp_path, mem):
    app = create_app(store=Store(tmp_path / "t.db"), memory=mem, llm=MockLLM())
    return TestClient(app)


@pytest.fixture
def sid(client):
    return client.post("/api/new").json()["sid"]


def test_new_and_state(client, sid):
    st = client.get("/api/state", params={"sid": sid}).json()["state"]
    assert st["ap"] == 6 and st["phase"] == "day"
    assert [c["id"] for c in st["clues"]] == ["CALL"]
    assert "history" not in str(st) and "thought" not in str(st)


def test_search_hides_locked_body(client, sid):
    res = client.post("/api/search", json={"sid": sid, "query": "법인카드 사용 내역 강태오"}).json()["results"]
    locked = [r for r in res if r["locked"]]
    assert locked, res
    body = load_content().doc(locked[0]["id"])["body"]
    assert body.split("\n")[0][:20] not in str(res)
    r = client.post("/api/open_doc", json={"sid": sid, "doc": locked[0]["id"]}).json()
    assert r["doc"]["locked"] is True and "body" not in r["doc"]


def test_open_parking_doc_gives_P1(client, sid):
    r = client.post("/api/open_doc", json={"sid": sid, "doc": "d_parking"}).json()
    assert r["clue"]["id"] == "P1"
    assert "P1" in [c["id"] for c in r["state"]["clues"]]
    again = client.post("/api/open_doc", json={"sid": sid, "doc": "d_parking"}).json()
    assert again["clue"] is None                      # 같은 단서 두 번 안 줌


def test_talk_flow_boss_first_win(client, sid):
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss"}).json()
    assert r["state"]["ap"] == 5 and r["choices"]
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "last_night"}).json()
    assert r["state"]["ap"] == 5                      # 같은 대화 안에서는 추가 소모 없음
    assert any(t["id"] == "boss_home" for t in r["state"]["testimonies"])
    bad = client.post("/api/talk", json={"sid": sid, "npc": "boss",
                                         "present": {"clue": "P1", "lie_id": "boss_home"}})
    assert bad.status_code == 400                     # 아직 없는 증거
    client.post("/api/open_doc", json={"sid": sid, "doc": "d_parking"})
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss",
                                       "present": {"clue": "P1", "lie_id": "boss_home"}}).json()
    assert r["contradiction"] is True
    assert r["event"] == {"type": "autopsy"}
    assert not {"K2", "T1"} & {c["id"] for c in r["state"]["clues"]}      # 부검 전화가 오기 전에는 안 보인다
    early = client.post("/api/talk", json={"sid": sid, "npc": "boss", "present": {"clue": "T1", "lie_id": "boss_out"}})
    assert early.status_code == 400
    r = client.post("/api/interrogate", json={"sid": sid, "npc": "boss"}).json()
    assert {"K2", "T1"} <= {c["id"] for c in r["state"]["clues"]}


def test_drawer_topic_opens_after_seeing_the_desk(client, sid):
    labels = lambda r: [t["id"] for t in r["choices"]]
    r = client.post("/api/talk", json={"sid": sid, "npc": "sua"}).json()
    assert "drawer" not in labels(r)
    st = client.post("/api/investigate", json={"sid": sid, "object": "sua_desk"}).json()["state"]
    assert "drawer" in [t["id"] for t in st["suspects"]["sua"]["topics"]]
    r = client.post("/api/talk", json={"sid": sid, "npc": "sua", "choice": "drawer"}).json()
    assert "drawer" in labels(r)
    assert any(t["id"] == "sua_drawer" for t in r["state"]["testimonies"])
    client.post("/api/open_doc", json={"sid": sid, "doc": "d_chat_all"})
    r = client.post("/api/talk", json={"sid": sid, "npc": "sua", "present": {"clue": "M2", "lie_id": "sua_drawer"}}).json()
    assert r["contradiction"] is True and "조의금" in r["line"]
    assert not r["event"] and r["state"]["phase"] == "day"                  # 대표 거짓말이 아니면 하루가 안 끝난다


def test_search_limit(client, sid):
    def find(q):
        return client.post("/api/search", json={"sid": sid, "query": q})
    words = ["출입", "주차", "난방", "퇴근", "커피", "구두", "통화", "엘리베이터", "국밥"]
    left = 10
    for q in words:                              # 문서 속 밑줄 낱말은 공짜, 나머지는 한 번씩
        r = find(q).json()
        left -= not r["free"]
        assert r["results"] and r["state"]["searches_left"] == left, q
    assert left < 10
    assert find("커피").json()["free"] and find("커피").json()["state"]["searches_left"] == left     # 찾아본 말은 또 찾아도 된다
    none = find("ㅋㅋㅋ").json()
    assert none["results"] == [] and none["state"]["searches_left"] == left                         # 못 찾으면 안 줄어든다
    assert find("츨입").json()["meant"] == "출입"


def test_search_stops_at_the_limit(client, sid, tmp_path):
    store = Store(tmp_path / "t.db")
    s = store.load(sid)
    s.searches_left = 0
    store.save(s)
    assert client.post("/api/search", json={"sid": sid, "query": "커피"}).status_code == 409


def test_typed_words_reach_the_script_without_ai(client, sid):
    """AI 가 꺼져 있어도 직접 친 말이 통한다: 가장 가까운 화제로 답하고, 아는 얘기가 아니면 둘러댄다"""
    assert client.get("/api/ai").json()["state"] == "off"
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "text": "어젯밤에 어디 계셨어요?"}).json()
    assert r["new_testimonies"] == ["boss_home"] and r["ai"]["state"] == "off"
    assert next(t for t in r["choices"] if t["id"] == "last_night")["heard"]
    assert "boss" in r["state"]["met"] and "sua" not in r["state"]["met"]
    g = client.post("/api/extra", json={"sid": sid, "npc": "guard", "text": "밤새 자리에 있었어요?"}).json()
    assert g["new_testimonies"] and next(t for t in g["topics"] if t["id"] == "night")["heard"]
    a, b = (client.post("/api/extra", json={"sid": sid, "npc": "guard", "text": "축구 좋아하세요?"}).json()["lines"] for _ in range(2))
    assert a != b and a[0] in load_content().extras["guard"]["blank"]


class Down(MockLLM):
    name = "claude"
    up = False

    def reply(self, spec):
        if not self.up:
            raise LLMError("network: secret detail")
        return super().reply(spec)


def test_unanswered_question_costs_nothing(tmp_path, mem):
    """AI 가 답을 못 하면 직접 친 질문은 없던 일이 된다. 고른 화제는 대본으로 이어지고, 다시 되면 그대로 묻는다"""
    llm = Down()
    c = TestClient(create_app(store=Store(tmp_path / "t.db"), memory=mem, llm=llm))
    assert c.get("/api/ai").json()["state"] == "ready"
    a = c.post("/api/new").json()
    r = c.post("/api/talk", json={"sid": a["sid"], "npc": "sua", "text": "잠은 좀 잤어요?"}).json()
    assert r["failed"] and r["state"] == a["state"] and r["ai"]["state"] == "lost"
    assert "secret" not in str(r)
    r = c.post("/api/talk", json={"sid": a["sid"], "npc": "sunja", "choice": "discovery"}).json()
    assert not r.get("failed") and r["line"] != load_content().characters["sunja"]["scripted"]["fallback"]
    llm.up = True
    r = c.post("/api/talk", json={"sid": a["sid"], "npc": "sua", "text": "잠은 좀 잤어요?"}).json()
    assert not r.get("failed") and r["ai"]["state"] == "on"
    w = c.post("/api/w/new").json()
    llm.up = False
    r = c.post("/api/w/talk", json={"sid": w["sid"], "npc": "sunja", "text": "잠은 좀 주무셨어요?"}).json()
    assert r["failed"] and r["lines"] == [] and r["state"] == w["state"]


def drain_ap(client, sid):
    """증거가 나오는 곳 4군데 + 영장 1번 + 대화 1번 = 행동력 6"""
    for obj in ["trophy", "diary", "l_trash", "g_pos"]:
        client.post("/api/investigate", json={"sid": sid, "object": obj})
    client.post("/api/warrant", json={"sid": sid, "doc": "d_card_boss"})
    client.post("/api/talk", json={"sid": sid, "npc": "sunja"})


def test_no_ap_blocks_action(client, sid):
    drain_ap(client, sid)
    r = client.post("/api/talk", json={"sid": sid, "npc": "sua"})
    assert r.status_code in (200, 409)
    st = client.get("/api/state", params={"sid": sid}).json()["state"]
    assert st["ap"] == 0 and st["phase"] == "evening"


def test_interrogation_once_per_night(client, sid):
    # 낮에는 안 된다
    r = client.post("/api/interrogate", json={"sid": sid, "npc": "sua"})
    assert r.status_code == 409
    # 행동력을 다 쓰면 부검 전화 → 저녁
    drain_ap(client, sid)
    st = client.get("/api/state", params={"sid": sid}).json()["state"]
    assert st["phase"] == "evening" and st["can_interrogate"]
    ap = st["ap"]
    st = client.post("/api/interrogate", json={"sid": sid, "npc": "sua"}).json()["state"]
    assert st["interro"] == {"npc": "sua", "left": 5} and not st["can_interrogate"]
    # 심문 질문은 행동력을 안 쓰고 5번까지
    for i in range(5):
        r = client.post("/api/talk", json={"sid": sid, "npc": "sua", "text": f"질문 {i}", "room": "interrogation"})
        assert r.status_code == 200, r.text
    assert r.json()["state"]["ap"] == ap and r.json()["state"]["interro"]["left"] == 0
    r = client.post("/api/talk", json={"sid": sid, "npc": "sua", "text": "하나 더", "room": "interrogation"})
    assert r.status_code == 409
    client.post("/api/interrogate/end", json={"sid": sid})
    # 같은 밤에 두 번은 안 된다
    assert client.post("/api/interrogate", json={"sid": sid, "npc": "boss"}).status_code == 409


def test_link_search_is_free_and_deep_docs_need_links(client, sid):
    # 문서 속 링크 낱말 검색은 횟수를 안 쓴다
    r = client.post("/api/search", json={"sid": sid, "query": "국밥집"}).json()
    assert r["free"] and r["state"]["searches_left"] == 10
    # 직접 친 검색은 1 쓴다
    r = client.post("/api/search", json={"sid": sid, "query": "국밥 먹은 사람"}).json()
    assert not r["free"] and r["state"]["searches_left"] == 9
    # 깊은 문서(재경의 답장)는 검색에 안 뜨고, 실사 메일의 관련 문서로만 이어진다
    for q in ["실사 보완 요청", "312건 목요일 밤까지 정리", "윤재경 주관사 책임자"]:
        ids = [x["id"] for x in client.post("/api/search", json={"sid": sid, "query": q}).json()["results"]]
        assert "d_mail_audit_re" not in ids
    rel = client.post("/api/open_doc", json={"sid": sid, "doc": "d_mail_audit"}).json()["related"]
    assert "d_mail_audit_re" in [x["id"] for x in rel]


def test_flavor_objects_are_free_and_set_flags(client, sid):
    r = client.post("/api/investigate", json={"sid": sid, "object": "g_calendar"}).json()
    assert r["cost"] == 0 and r["state"]["ap"] == 6
    r = client.post("/api/investigate", json={"sid": sid, "object": "l_trash"}).json()
    assert r["clue"]["id"] == "L1" and r["state"]["ap"] == 5


def test_extra_topics_unlock_and_lie_breaks(client, sid):
    r = client.post("/api/extra", json={"sid": sid, "npc": "guard"}).json()
    assert r["lines"][0].startswith("강의하셨던") and r["state"]["ap"] == 6
    ids = [t["id"] for t in r["topics"]]
    assert "night" in ids and "boss" not in ids and "gap" not in ids
    r = client.post("/api/extra", json={"sid": sid, "npc": "guard", "topic": "night"}).json()
    assert r["new_testimonies"] == ["x_guard_night"]
    assert any(t["id"] == "boss" and t["new"] for t in r["topics"])
    # 잠긴 화제는 못 묻는다
    assert client.post("/api/extra", json={"sid": sid, "npc": "guard", "topic": "gap"}).status_code == 400
    # 복권 영수증으로 '자리 안 비웠다'를 깬다
    client.post("/api/investigate", json={"sid": sid, "object": "l_trash"})
    r = client.post("/api/extra", json={"sid": sid, "npc": "guard",
                                        "present": {"clue": "L1", "lie_id": "guard_desk"}}).json()
    assert r["contradiction"] and "gap" in [t["id"] for t in r["topics"]]
    assert r["state"]["extras"]["guard"]["contradicted"] == ["guard_desk"]
    # 같은 걸 또 내밀어도 두 번 깨지지 않는다
    r = client.post("/api/extra", json={"sid": sid, "npc": "guard",
                                        "present": {"clue": "L1", "lie_id": "guard_desk"}}).json()
    assert not r["contradiction"] and r["new_testimonies"] == []


def test_owner_calendar_unlocks_shop_topic(client, sid):
    client.post("/api/extra", json={"sid": sid, "npc": "owner", "topic": "guests"})
    assert client.post("/api/extra", json={"sid": sid, "npc": "owner", "topic": "shop"}).status_code == 400
    client.post("/api/investigate", json={"sid": sid, "object": "g_calendar"})
    r = client.post("/api/extra", json={"sid": sid, "npc": "owner", "topic": "shop"}).json()
    assert "준호" in r["lines"][0] and not r["contradiction"]


def test_topic_can_break_an_earlier_lie(tmp_path, mem):
    """화제를 듣기만 해도 앞의 거짓말이 깨지는 규칙. 1일차에는 안 쓰지만 3일차에 쓴다."""
    c = load_content()
    ex = copy.deepcopy(c.extras)
    guests, shop = (next(t for t in ex["owner"]["topics"] if t["id"] == i) for i in ("guests", "shop"))
    guests["testimony"]["lie_id"] = "owner_same"
    shop["breaks"] = "owner_same"
    cl = TestClient(create_app(content=replace(c, extras=ex), store=Store(tmp_path / "b.db"), memory=mem, llm=MockLLM()))
    sid = cl.post("/api/new").json()["sid"]
    cl.post("/api/extra", json={"sid": sid, "npc": "owner", "topic": "guests"})
    cl.post("/api/investigate", json={"sid": sid, "object": "g_calendar"})
    r = cl.post("/api/extra", json={"sid": sid, "npc": "owner", "topic": "shop"}).json()
    assert r["contradiction"] and r["state"]["extras"]["owner"]["contradicted"] == ["owner_same"]
    r = cl.post("/api/extra", json={"sid": sid, "npc": "owner", "topic": "shop"}).json()
    assert not r["contradiction"]                     # 두 번 깨지지 않는다


def test_showing_evidence_to_extra_leaves_testimony(client, sid):
    r = client.post("/api/extra", json={"sid": sid, "npc": "guard", "present": {"clue": "CALL"}}).json()
    assert r["new_testimonies"] == ["x_guard_p_CALL"]
    r = client.post("/api/extra", json={"sid": sid, "npc": "guard", "present": {"clue": "CALL"}}).json()
    assert r["new_testimonies"] == []


def test_extra_topic_gives_clue(client, sid):
    r = client.post("/api/extra", json={"sid": sid, "npc": "kim", "topic": "night"}).json()
    assert "R1" in [c["id"] for c in r["state"]["clues"]] and r["state"]["ap"] == 6


def test_warrant_costs_one_and_gives_boss_card(client, sid):
    r = client.post("/api/open_doc", json={"sid": sid, "doc": "d_card_boss"}).json()
    assert r["doc"]["locked"] and r["doc"]["unlock"] == "warrant" and r["clue"] is None
    r = client.post("/api/warrant", json={"sid": sid, "doc": "d_card_boss"}).json()
    assert r["state"]["ap"] == 5 and r["state"]["warrants"] == ["d_card_boss"]
    r = client.post("/api/open_doc", json={"sid": sid, "doc": "d_card_boss"}).json()
    assert r["clue"]["id"] == "B1" and "22:38" in r["doc"]["body"]
    # 법인카드로도 '쭉 집에'가 깨진다
    client.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "last_night"})
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "present": {"clue": "B1", "lie_id": "boss_home"}}).json()
    assert r["contradiction"] and r["event"] == {"type": "autopsy"}


def test_second_boss_lie_is_logged_and_broken_at_night(client, sid):
    """낮: P1로 ①을 깨면 ②가 수첩에 남는다. 밤: 부검 전화로 온 T1이 ②를 깬다."""
    client.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "last_night"})
    client.post("/api/open_doc", json={"sid": sid, "doc": "d_parking"})
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "present": {"clue": "P1", "lie_id": "boss_home"}}).json()
    second = [t for t in r["state"]["testimonies"] if "한강에서" in t["text"]]
    assert len(second) == 1 and not second[0]["broken"]
    client.post("/api/interrogate", json={"sid": sid, "npc": "boss"})
    # 같은 화제를 다시 물어도 ②가 수첩에 두 번 적히지 않는다
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "last_night", "room": "interrogation"}).json()
    assert len([t for t in r["state"]["testimonies"] if t["id"] == second[0]["id"]]) == 1
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "room": "interrogation",
                                       "present": {"clue": "T1", "lie_id": second[0]["id"]}}).json()      # 화면은 증언의 이름표만 안다
    assert r["contradiction"] and "38분" in r["line"]
    assert r["state"]["npc"]["boss"]["contradicted"] == ["boss_home", "boss_out"]


def test_greeting_changes_at_night(client, sid):
    day = client.get("/api/state", params={"sid": sid}).json()["state"]["suspects"]
    drain_ap(client, sid)
    night = client.get("/api/state", params={"sid": sid}).json()["state"]["suspects"]
    for npc, ch in load_content().characters.items():
        assert day[npc]["greeting"] == ch["scripted"]["greeting"]
        assert night[npc]["greeting"] == ch["scripted"]["night"] != day[npc]["greeting"]


def test_every_doc_opens_with_its_related_docs(client, sid):
    """끊긴 링크가 있으면 '관련 문서'에서 서버가 죽는다."""
    client.post("/api/warrant", json={"sid": sid, "doc": "d_card_boss"})
    for d in load_content().docs:
        r = client.post("/api/open_doc", json={"sid": sid, "doc": d["id"]})
        assert r.status_code == 200, d["id"]
        assert r.json()["doc"]["locked"] or [x["id"] for x in r.json()["related"]] == d["links"]


def test_search_finds_what_was_said(client, sid):
    """들은 증언도 뜻으로 찾는다. 안 들은 말은 안 나오고, 어긋난다는 귀띔도 없다."""
    def said(q, who=sid):
        return client.post("/api/search", json={"sid": who, "query": q}).json()["said"]
    assert said("집에서 쉬었습니다") == []
    client.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "last_night"})
    got = said("집에서 쉬었습니다")
    assert got[0]["id"] == "boss_home" and got[0]["name"] == "강태오" and set(got[0]) == {"id", "npc", "name", "text"}
    assert said("강아지 사료") == []
    assert said("ㅁㄴㅇㄹ") == [] and said("!!") == []                                # 말이 아닌 것에는 아무것도 안 나온다
    other = client.post("/api/new").json()["sid"]
    assert said("집에서 쉬었습니다", other) == []                                    # 다른 판에서 들은 말
    client.put("/api/slots/1", json={"sid": sid})
    assert said("집에서 쉬었습니다", client.post("/api/slots/1/load").json()["sid"]) == got      # 저장 칸을 불러와도 찾는다
