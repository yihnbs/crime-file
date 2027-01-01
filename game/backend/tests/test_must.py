"""날마다(목격자는 장마다) 꼭 할 것: 다 하면 넘어가고, 하나라도 빼면 막힌다. 전부 그날 안에 할 수 있다. 막을 때 무엇이 남았는지 새지 않는다."""
import pytest

from app import days
from app.content import load_content, load_village
from app.witness import _read
from tests.test_days import Play
from tests.test_lang import HANGUL
from tests.test_village import RIGHT, Play as Village
from tests.test_witness import mem, play, to_ch4      # noqa: F401

REAL, V, W = load_content(), load_village(), _read("must")
IPO = {"day1": REAL.days["day1"]["must"]} | {b["id"]: b["must"] for b in REAL.days["beats"] if "must" in b}
VIL = {b["id"]: b["must"] for b in V.days["beats"] if "must" in b}


def refused(p, no, hints, call):
    """막혔다. 돌아온 것은 정해 둔 한 줄뿐이고, 판은 그대로다"""
    before = p.store.load(p.sid)
    r = call()
    assert r.status_code == 409 and r.json() == {"detail": {"error": "stuck", "message": no}}
    assert p.store.load(p.sid) == before
    r = p.http.get("/api/state", params={"sid": p.sid})
    assert r.json()["state"]["leave"] is True
    for word in ('"must"', '"ready"', '"hint"', no, *hints):
        assert word not in r.text, word


def test_every_free_part_has_a_list():
    assert days.problems(REAL) == [] and days.problems(V) == []
    assert set(IPO) == {"day1", "d2_day", "d2_late", "d3_meet", "d3_am", "d3_sua", "d3_noon", "d3_pm"}
    assert set(VIL) == {b["id"] for b in V.days["beats"] if b["kind"] == "free"} and set(W) == {"no", "1", "2", "3"}
    for rows in [*IPO.values(), *VIL.values(), *(W[n]["must"] for n in "123")]:
        assert len({m["id"] for m in rows}) == len(rows) and all(m["hint"] for m in rows)


def test_hints_are_in_english_too():
    ipo, vil, w = load_content("en").days, load_village("en").days, _read("must", "en")
    rows = [*ipo["day1"]["must"], *(m for d in (ipo, vil) for b in d["beats"] for m in b.get("must", [])), *(m for n in "123" for m in w[n]["must"])]
    assert not HANGUL.search("".join(m["hint"] for m in rows) + ipo["no"] + vil["no"] + w["no"])


# ------------------------------------------------------------------ 상장 전야
@pytest.mark.parametrize("where,skip", [(w, m["id"]) for w, ms in IPO.items() for m in ms if "when" in m])      # when 이 없는 것(말 걸기)은 test_story.py 가 본다
def test_leaving_one_out_is_refused(tmp_path, where, skip):
    p = Play(tmp_path, REAL)
    if where != "day1":
        p.end_day1()
        p.until(where)
    p.idle(skip=skip)
    go = lambda: p.http.post("/api/end_day" if where == "day1" else "/api/next", json={"sid": p.sid, "at": p.beat})      # noqa: E731
    hints = [m["hint"] for m in IPO[where]]
    refused(p, REAL.days["no"], hints, go)
    assert p.post("/api/hint") == {"text": next(m["hint"] for m in IPO[where] if m["id"] == skip)}
    p.fulfil(next(m["when"] for m in IPO[where] if m["id"] == skip))      # 막힌 다음에도 마저 할 수 있다
    assert p.post("/api/hint") == {"text": ""}
    assert go().status_code == 200


def test_doing_a_lot_is_not_enough(tmp_path):
    """전에는 이것저것 여덟 가지를 하면 됐다. 이제는 꼭 할 것이 남았으면 안 된다"""
    p = Play(tmp_path, REAL)
    for o in REAL.objects:
        p.post("/api/investigate", object=o)
    p.post("/api/end_day", 409)


def test_typed_words_count_too(tmp_path):
    """AI 에게 직접 친 말로 들었어도 (화제는 안 고름) 들은 것이다"""
    p = Play(tmp_path, REAL)
    p.idle(skip="boss")
    s = p.store.load(p.sid)
    s.flags["asked"].pop("boss", None)
    s.testimonies = [t for t in s.testimonies if t.npc != "boss"]
    assert not days.ready(REAL, s)
    for m in (lambda x: x.npc["boss"].contradicted.append("boss_home"), lambda x: x.testimonies.append(p.store.load(p.sid).testimonies[0].model_copy(update={"id": "boss_home", "npc": "boss"}))):
        t = s.model_copy(deep=True)
        m(t)
        assert days.ready(REAL, t)


# ------------------------------------------------------------------ 수상한 마을
@pytest.fixture(scope="module")
def walked(tmp_path_factory):
    """끝까지 가며 돌아다니는 토막마다: 들어선 순간과, 다 하고 나가기 직전의 판"""
    p = Village(tmp_path_factory.mktemp("v"), picks=RIGHT)
    came, full = {}, {}
    for _ in range(400):
        b = p.s["beat"]
        if b["kind"] == "end":
            return p, came, full
        if b["kind"] == "free":
            came.setdefault(b["id"], p.store.load(p.sid).model_copy(deep=True))
            if p.done:
                full[b["id"]] = p.store.load(p.sid).model_copy(deep=True)
                p.next()
                continue
            p.steps = getattr(p, "steps", 0) + 1
            p.free(b["open"][p.steps % len(b["open"]):] + b["open"][:p.steps % len(b["open"])])
            continue
        if b["kind"] == "scene":                         # 하루 마감(close)은 볼 장면이 없다
            p.scene()
        if p.beat == b["id"]:
            p.next()
    raise AssertionError(p.beat)


def test_the_village_refuses_until_everything_is_done(walked):
    p, came, full = walked
    assert set(came) == set(VIL) and {"v2_day", "v3_day"} <= set(full)      # 끝까지 갔다: 전부 할 수 있는 것이다
    hints = {m["hint"] for ms in VIL.values() for m in ms}
    go = lambda: p.http.post("/api/next", json={"sid": p.sid, "at": p.beat})      # noqa: E731

    def put(s):
        p.store.save(s)
        p.sid = s.sid
        p.s = p.http.get("/api/state", params={"sid": s.sid}).json()["state"]
    for bid, s in came.items():
        put(s.model_copy(deep=True, update={"sid": f"came_{bid}"}))
        refused(p, V.days["no"], hints, go)
        assert p.post("/api/hint") == {"text": VIL[bid][0]["hint"]}
    for bid in ("v2_day", "v3_day"):
        for m in VIL[bid]:
            s = full[bid].model_copy(deep=True, update={"sid": f"{bid}_{m['id']}"})
            s.clues = [c for c in s.clues if c != m["when"].get("clue")]
            s.flags.pop(m["when"].get("flag"), None)
            put(s)
            refused(p, V.days["no"], hints, go)
            assert p.post("/api/hint") == {"text": m["hint"]}
        put(full[bid])
        assert go().status_code == 200


# ------------------------------------------------------------------ 기억을 잃은 목격자
def test_the_witness_refuses_until_everything_is_done(play):      # noqa: F811
    c, sid = play.client, play.sid
    store = {}

    def left(n, *want):
        """지금 막히고, 힌트는 남은 첫 것이다"""
        r = c.post("/api/w/next", json={"sid": sid, "n": n})
        assert r.status_code == 409 and r.json() == {"detail": {"error": "stuck", "message": W["no"]}}
        s = c.get("/api/w/state", params={"sid": sid})
        assert s.json()["state"]["leave"] is True and s.json()["state"]["lead"] == W[str(n)]["lead"]
        for word in ('"must"', '"ready"', *(m["hint"] for m in W[str(n)]["must"])):
            assert word not in s.text, word
        assert c.post("/api/w/hint", json={"sid": sid}).json() == {"text": next(m["hint"] for m in W[str(n)]["must"] if m["id"] == want[0])}
    acts = {1: [("BRUISE", lambda: play("look", spot="w_hand")), ("M1", lambda: play("recall", text="비"))],
            2: [(n, lambda n=n: play("talk", npc=n, topic="night")) for n in ("doyun", "sera", "mansu")] + [("M2", lambda: play("recall", text="싸웠다")), ("M4", lambda: play("recall", text="문자"))],
            3: [("M5", lambda: play("recall", text="소매를 잡았다")), ("M3", lambda: play("recall", text="손"))]}
    for n, rows in acts.items():
        assert [k for k, _ in rows] == [m["id"] for m in W[str(n)]["must"]]
        for key, do in rows:
            left(n, key)
            do()
        assert "눈을 감아도 된다" in c.post("/api/w/hint", json={"sid": sid}).json()["text"]      # 다 했으면 넘어가도 된다고 알려 준다
        store = play("next", n=n)["state"]
        assert store["chapter"] == n + 1
    assert store["leave"] is False
    assert c.post("/api/w/next", json={"sid": sid, "n": 4}).status_code == 409



def everything(p):
    """물을 것과 얻을 것을 하나도 안 남기고 다 한다"""
    for _ in range(30):
        s = p.s
        if s["enough"] == "all":
            return
        for n in p.now.characters:
            for t in [t["id"] for t in p.s["suspects"][n]["topics"] if not t["heard"]]:
                p.hear(n, t)
        for n in p.now.extras:
            if n != "jiho":
                for t in [t["id"] for t in p.post("/api/extra", npc=n)["topics"] if not t["heard"]]:
                    p.hear(n, t)
        for o, x in p.now.objects.items():
            if x.get("clue") and x["clue"] not in p.clues:
                p.see(o)
        st = p.store.load(p.sid)
        for t in days.noted(p.now, st):                      # 가진 증거로 깰 수 있는 거짓말도 깬다
            if not t.lie_id:
                continue
            mine = t.npc in p.now.characters
            lie = p.now.lie(t.npc, t.lie_id) if mine else next(x for x in p.now.extras[t.npc]["lies"] if x["id"] == t.lie_id)
            clue = next((c for c in lie["contradicted_by"] if c in p.clues), None)
            if clue and t.lie_id not in (st.npc[t.npc].contradicted if mine else st.flags.get("xbroken", {}).get(t.npc, [])):
                assert p.s["enough"] != "all"
                p.post("/api/talk" if mine else "/api/extra", npc=t.npc, present={"clue": clue, "lie_id": t.id})
    raise AssertionError("아무리 해도 all 이 안 된다")


def test_day1_offers_to_leave_when_the_musts_are_done_and_leaves_by_itself_when_nothing_is_left(tmp_path):
    p = Play(tmp_path, REAL)
    p.idle(skip="kim")
    assert p.s["enough"] == ""
    p.idle()
    assert p.s["enough"] == "ready"                      # 아직 물을 것이 남았다
    everything(p)
    p.end_day1()
    assert p.s["enough"] == ""                           # 밤에는 안 묻는다


def test_room_hint_points_at_the_line_then_the_evidence_and_costs_no_question(tmp_path):
    p = Play(tmp_path, REAL)
    p.end_day1()
    p.post("/api/interrogate", npc="boss")
    said = next(t["text"] for t in p.s["testimonies"] if t["npc"] == "boss")
    assert said in p.post("/api/hint")["text"]
    clue = next(c["name"] for c in p.s["clues"] if c["id"] in REAL.lie("boss", "boss_home")["contradicted_by"])
    assert clue in p.post("/api/hint")["text"]
    assert p.post("/api/talk", npc="boss", room="interrogation", text="네?")["state"]["interro"]["left"] == 4


def test_room_hint_moves_on_when_the_same_question_was_already_named(tmp_path):
    p = Play(tmp_path, REAL)
    p.end_day1()
    p.post("/api/interrogate", npc="boss")
    got = [p.post("/api/hint")["text"] for _ in range(12)]
    asks = [t for t in got if t.startswith("아직 안 물은")]
    assert len(set(asks)) == len(asks) and got[-1] not in asks
