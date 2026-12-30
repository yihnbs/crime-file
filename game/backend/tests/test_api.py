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
    assert st["lives"] == 5 and "ap" not in st and st["phase"] == "day"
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
    assert r["choices"]
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "last_night"}).json()
    assert any(t["id"] == "boss_home" for t in r["state"]["testimonies"])
    bad = client.post("/api/talk", json={"sid": sid, "npc": "boss",
                                         "present": {"clue": "P1", "lie_id": "boss_home"}})
    assert bad.status_code == 400                     # 아직 없는 증거
    client.post("/api/open_doc", json={"sid": sid, "doc": "d_parking"})
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss",
                                       "present": {"clue": "P1", "lie_id": "boss_home"}}).json()
    assert r["contradiction"] is True
    assert r["event"] is None and r["state"]["phase"] == "day"        # 저절로 안 넘어간다
    assert not {"K2", "T1"} & {c["id"] for c in r["state"]["clues"]}      # 부검 전화가 오기 전에는 안 보인다
    early = client.post("/api/talk", json={"sid": sid, "npc": "boss", "present": {"clue": "T1", "lie_id": "boss_out"}})
    assert early.status_code == 400
    assert finish_day(client, sid)["event"] == {"type": "autopsy"}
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


TALKS = {"sua": ["last_night", "victim", "company"], "boss": ["last_night", "victim", "company"], "sunja": ["discovery", "last_night", "victim"]}
THINGS = ["body", "phone", "trophy", "diary", "whiteboard", "clock", "l_trash", "g_pos"]


def finish_day(client, sid):
    """첫날 꼭 할 것을 다 하고 「경찰서로 돌아간다」"""
    for obj in ("body", "trophy", "server_door"):
        client.post("/api/investigate", json={"sid": sid, "object": obj})
    for path, key, npc, topic in (("talk", "choice", "sua", "last_night"), ("talk", "choice", "boss", "last_night"), ("talk", "choice", "sunja", "discovery"), ("extra", "topic", "kim", "night")):
        r = client.post(f"/api/{path}", json={"sid": sid, "npc": npc, key: topic}).json()
        while r.get("ask"):
            r = client.post(f"/api/{path}", json={"sid": sid, "npc": npc, key: topic, "reply": 0}).json()
    r = client.post("/api/end_day", json={"sid": sid})
    assert r.status_code == 200, r.text
    return r.json()


def now(client, sid):
    return client.get("/api/state", params={"sid": sid}).json()["state"]


@pytest.mark.parametrize("acts", [
    [("talk", {"npc": n, "choice": t}) for n, ts in TALKS.items() for t in ts],                       # 사람들과 얘기만
    [("investigate", {"object": o}) for o in THINGS],                                                 # 조사만
    [("extra", {"npc": n, "topic": "night"}) for n in ("guard", "kim")] + [("open_doc", {"doc": "d_parking"}), ("warrant", {"doc": "d_card_boss"}), ("open_doc", {"doc": "d_card_boss"})]
    + [("investigate", {"object": o}) for o in THINGS[:4]],                                           # 섞어서
])
def test_the_day_never_ends_by_itself(client, sid, acts):
    assert client.post("/api/end_day", json={"sid": sid}).status_code == 409
    for path, body in acts:
        r = client.post(f"/api/{path}", json={"sid": sid, **body})
        assert r.status_code == 200 and r.json().get("event") is None and r.json()["state"]["phase"] == "day", (path, body)
        assert r.json()["state"]["leave"]                                          # 단추는 늘 있다
    assert client.post("/api/end_day", json={"sid": sid}).status_code == 409       # 많이 했다고 되는 것이 아니다
    finish_day(client, sid)
    a, b = (client.post("/api/end_day", json={"sid": sid}).json() for _ in range(2))
    assert a["event"] == b["event"] == {"type": "autopsy"} and a["state"] == b["state"] and a["state"]["phase"] == "evening"      # 두 번 불러도 한 번


def test_the_boss_can_be_broken_first(client, sid):
    client.post("/api/open_doc", json={"sid": sid, "doc": "d_parking"})
    client.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "last_night"})
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "present": {"clue": "P1", "lie_id": "boss_home"}}).json()
    assert r["contradiction"] and r["event"] is None and r["state"]["phase"] == "day"
    assert client.post("/api/talk", json={"sid": sid, "npc": "sua", "choice": "victim"}).status_code == 200      # 남은 사람과 더 얘기한다


def test_interrogation_once_per_night(client, sid):
    # 낮에는 안 된다
    r = client.post("/api/interrogate", json={"sid": sid, "npc": "sua"})
    assert r.status_code == 409
    # 경찰서로 돌아가면 부검 전화 → 저녁
    finish_day(client, sid)
    st = client.get("/api/state", params={"sid": sid}).json()["state"]
    assert st["phase"] == "evening" and st["can_interrogate"]
    st = client.post("/api/interrogate", json={"sid": sid, "npc": "sua"}).json()["state"]
    assert st["interro"] == {"npc": "sua", "left": 5} and not st["can_interrogate"]
    # 심문 질문은 5번까지
    for i in range(5):
        r = client.post("/api/talk", json={"sid": sid, "npc": "sua", "text": f"질문 {i}", "room": "interrogation"})
        assert r.status_code == 200, r.text
    assert r.json()["state"]["interro"]["left"] == 0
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


def test_flavor_objects_set_flags(client, sid):
    r = client.post("/api/investigate", json={"sid": sid, "object": "g_calendar"}).json()
    assert r["clue"] is None
    r = client.post("/api/investigate", json={"sid": sid, "object": "l_trash"}).json()
    assert r["clue"]["id"] == "L1"


def test_extra_topics_unlock_and_lie_breaks(client, sid):
    r = client.post("/api/extra", json={"sid": sid, "npc": "guard"}).json()
    assert r["lines"][0].startswith("강의하셨던")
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


def told(r) -> list[str]:
    """화제 단추를 눌렀을 때 그 사람이 한 말만 (내 질문은 뺀다)"""
    return [l["text"] for l in r.get("weave") or [] if l["who"] != "me"]


def test_owner_calendar_unlocks_shop_topic(client, sid):
    client.post("/api/extra", json={"sid": sid, "npc": "owner", "topic": "guests"})
    assert client.post("/api/extra", json={"sid": sid, "npc": "owner", "topic": "shop"}).status_code == 400
    client.post("/api/investigate", json={"sid": sid, "object": "g_calendar"})
    r = client.post("/api/extra", json={"sid": sid, "npc": "owner", "topic": "shop"}).json()
    assert "준호" in told(r)[0] and not r["contradiction"]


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
    assert "R1" in [c["id"] for c in r["state"]["clues"]]


def test_warrant_gives_boss_card(client, sid):
    r = client.post("/api/open_doc", json={"sid": sid, "doc": "d_card_boss"}).json()
    assert r["doc"]["locked"] and r["doc"]["unlock"] == "warrant" and r["clue"] is None
    r = client.post("/api/warrant", json={"sid": sid, "doc": "d_card_boss"}).json()
    assert r["state"]["warrants"] == ["d_card_boss"]
    r = client.post("/api/open_doc", json={"sid": sid, "doc": "d_card_boss"}).json()
    assert r["clue"]["id"] == "B1" and "22:38" in r["doc"]["body"]
    # 법인카드로도 '쭉 집에'가 깨진다
    client.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "last_night"})
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "present": {"clue": "B1", "lie_id": "boss_home"}}).json()
    assert r["contradiction"]


def test_second_boss_lie_is_logged_and_broken_at_night(client, sid):
    """낮: P1로 ①을 깨면 ②가 수첩에 남는다. 밤: 부검 전화로 온 T1이 ②를 깬다."""
    client.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "last_night"})
    client.post("/api/open_doc", json={"sid": sid, "doc": "d_parking"})
    r = client.post("/api/talk", json={"sid": sid, "npc": "boss", "present": {"clue": "P1", "lie_id": "boss_home"}}).json()
    second = [t for t in r["state"]["testimonies"] if "한강에서" in t["text"]]
    assert len(second) == 1 and not second[0]["broken"]
    finish_day(client, sid)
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
    finish_day(client, sid)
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


def test_the_laptop_remembers_what_i_looked_up(client, sid):
    """찾아본 말과 본 문서는 저장에 남고, 새것이 뒤에 온다. 못 찾은 말은 안 남고, 다시 찾으면 횟수가 안 준다"""
    go = lambda q: client.post("/api/search", json={"sid": sid, "query": q}).json()      # noqa: E731
    left = [go(q)["state"]["searches_left"] for q in ("강태오", "문지호", "강태오")]
    assert left[1] == left[2] and left[0] - left[1] in (0, 1)
    for d in ("d_access", "d_news1", "d_access", "d_member_raw"):                        # 마지막 것은 잠겨 있다
        s = client.post("/api/open_doc", json={"sid": sid, "doc": d}).json()["state"]
    assert s["searched"] == ["문지호", "강태오"] and [d["id"] for d in s["read"]] == ["d_news1", "d_access"] and all(d["title"] and "body" not in d for d in s["read"])


def test_the_notebook_knows_where_and_when(client, sid):
    """수첩: 증거는 얻은 곳과 때, 증언은 내가 물은 말까지. 가진 것만 나간다"""
    notes = lambda st: st["pages"]      # noqa: E731
    st = client.get("/api/state", params={"sid": sid}).json()["state"]
    assert set(notes(st)["clues"]) == {"CALL"} and notes(st)["clues"]["CALL"]["paper"]["body"] and notes(st)["said"] == {}
    st = client.post("/api/investigate", json={"sid": sid, "object": "trophy"}).json()["state"]
    assert notes(st)["clues"]["W1"]["got"] == {"day": 1, "night": False} and "이사실" in notes(st)["clues"]["W1"]["from"]
    topic = client.get("/api/state", params={"sid": sid}).json()["state"]["suspects"]["sua"]["topics"][0]["id"]
    st = client.post("/api/talk", json={"sid": sid, "npc": "sua", "choice": topic}).json()["state"]
    for t in st["testimonies"]:
        said = notes(st)["said"][t["id"]]
        assert said["at"] == "12층 재무팀" and said["got"]["day"] == 1 and said["ask"]
    assert notes(st)["people"]["sua"]["age"] == 27
    client.post("/api/search", json={"sid": sid, "query": "주차"})
    assert client.get("/api/state", params={"sid": sid}).json()["state"]["pages"]["looked"]["q:주차"] == 1


def test_every_clue_has_a_page_in_the_notebook():
    from app.content import load_village
    from app.records import book
    for village, content in ((False, load_content()), (True, load_village())):
        ids = set(content.clues) | set(content.days.get("clues", {}))
        assert ids == set(book(village)["clues"]), ids ^ set(book(village)["clues"])
        drawn = (__import__("pathlib").Path(__file__).parents[2] / "frontend/js/ui/evidence.js").read_text(encoding="utf-8")
        assert not [c for c in ids if f"\n  {c}(g)" not in drawn]      # 증거마다 그림 한 장
