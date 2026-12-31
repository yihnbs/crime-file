"""AI 를 껐을 때 직접 친 말: 정말 맞을 때만 증언이 나오고, 아니면 그 사람답게 되묻는다"""
import pytest
from fastapi.testclient import TestClient

from app import days, hear
from app.content import load_content
from app.llm import MockLLM, NpcReply
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store
from tests.test_days import Play

REAL = load_content()


@pytest.fixture(scope="module")
def http(tmp_path_factory):
    return TestClient(create_app(store=Store(tmp_path_factory.mktemp("h") / "h.db"), memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=MockLLM()))


@pytest.fixture
def ask(http):
    def go(npc, text, lang="ko", sid=None):
        h = {"X-Lang": lang}
        sid = sid or http.post("/api/new", headers=h).json()["sid"]
        return http.post("/api/talk", json={"sid": sid, "npc": npc, "text": text}, headers=h).json()
    return go


def blank(npc, lang="ko"):
    ch = load_content(lang).characters[npc]
    return [ch["scripted"]["fallback"], ch["scripted"]["deflect"], *ch["deflects"]]


FIT = [
    ("sunja", "11시 40분에 어디 계셨어요?", "sunja_2340"), ("sunja", "어젯밤에 뭐 하셨어요?", "sunja_2340"), ("sunja", "전화벨 소리 들으셨어요?", "sunja_bell"),
    ("sunja", "어젯밤에 무슨 소리 못 들었어요?", "sunja_bell"), ("sunja", "귤은 누가 놓은 거예요?", "sunja_orange"), ("sunja", "시체를 처음 발견하셨죠?", "sunja_found"), ("sunja", "어젯밤", "sunja_2340"),
    ("boss", "어젯밤에 어디 계셨어요?", "boss_home"), ("boss", "어제 몇 시에 퇴근하셨습니까?", "boss_home"), ("boss", "어제 아침에 왜 다투셨어요?", "boss_fight"), ("boss", "서류는 어디 있습니까?", "boss_doc"),
    ("sua", "어젯밤에 뭐 했어요?", "sua_night"), ("sua", "윤 이사님을 마지막으로 본 게 언제예요?", "sua_last_seen"),
]
MISS = [
    ("sunja", "평소 퇴근은 언제하시는데, 늦게까지 남아 계셨군요"), ("sunja", "왤케 늦게까지 있어요? 퇴근을 몇 시에 하길래"), ("sunja", "왤케 늦게까지 있냐 퇴근을 몇시에 하길래"), ("sunja", "보통 몇 시에 출근하세요?"), ("sunja", "허리는 좀 괜찮으세요?"),
    ("sunja", "대표님이 어제 누구랑 있었어요?"), ("boss", "평소에는 몇 시에 퇴근하세요?"), ("boss", "윤 이사는 어제 몇 시에 퇴근했습니까?"), ("boss", "점심은 드셨습니까?"),
    ("sua", "어제 왜 그렇게 늦게 다녔어요?"), ("sua", "어젯밤에 누가 소리 지르는 거 들었어요?"), ("sua", "커피 드실래요?"),
]


@pytest.mark.parametrize("npc,text,want", FIT)
def test_a_fitting_question_gets_the_testimony(ask, npc, text, want):
    r = ask(npc, text)
    ch = REAL.characters[npc]
    said = next(x.get("text") or x["statement"] for x in ch["facts"] + ch["lies"] if x["id"] == want)
    assert r["line"] == said and next(c for c in r["choices"] if c["heard"])
    if want != "boss_doc":
        assert want in r["new_testimonies"]


@pytest.mark.parametrize("npc,text", MISS)
def test_anything_else_is_asked_back(ask, npc, text):
    r = ask(npc, text)
    assert r["line"] in blank(npc) and r["new_testimonies"] == [] and not any(c["heard"] for c in r["choices"])


def test_asking_back_does_not_repeat_itself(ask):
    a = ask("sunja", "보통 몇 시에 출근하세요?")
    b, c = (ask("sunja", t, sid=a["state"]["sid"]) for t in ("무릎은 괜찮으세요?", "원래 여기서 오래 일하셨어요?"))
    assert len({a["line"], b["line"], c["line"]}) == 3


@pytest.mark.parametrize("npc,text,want", [
    ("sunja", "Where were you at 11:40?", "sunja_2340"), ("sunja", "Did you hear the phone ring?", "sunja_bell"), ("boss", "Where were you last night?", "boss_home"), ("sua", "What did you do last night?", "sua_night"),
    ("sunja", "What time do you usually leave work?", None), ("boss", "What time do you usually get off work?", None), ("sunja", "How is your back?", None)])
def test_the_same_in_english(ask, npc, text, want):
    r = ask(npc, text, "en")
    assert r["new_testimonies"] == ([want] if want else []) and (want or r["line"] in blank(npc, "en"))


def test_usual_hours_are_not_last_night_for_bystanders(http):
    sid = http.post("/api/new").json()["sid"]
    for npc, text in (("guard", "원래 근무는 몇 시까지 하세요?"), ("kim", "보통 몇 시에 퇴근해요?"), ("owner", "평소에 손님 많아요?")):
        r = http.post("/api/extra", json={"sid": sid, "npc": npc, "text": text}).json()
        assert r["new_testimonies"] == [] and r["lines"][0] in REAL.extras[npc]["blank"], (npc, r["lines"])
    assert http.post("/api/extra", json={"sid": sid, "npc": "guard", "text": "어젯밤에 몇 시까지 근무하셨어요?"}).json()["new_testimonies"] == ["x_guard_night"]
    r = http.post("/api/extra", json={"sid": sid, "npc": "guard", "text": "평소 윤재경 이사는 어떤 분이었어요?"}).json()
    assert next(t for t in r["topics"] if t["id"] == "jaekyung")["heard"]      # 사람 됨됨이를 묻는 말은 평소 얘기여도 맞다


def test_what_counts_as_usual():
    yes = ["평소 퇴근은 언제예요", "늘 이렇게 늦어요?", "퇴근 몇 시에 하세요?", "What time do you usually leave?"]
    no = ["어젯밤에도 늘 하던 대로 퇴근했어요?", "오늘 퇴근했어요?", "11시 40분에 어디 계셨어요?", "하늘 봤어요?", "어제 몇 시에 퇴근하셨어요?", "Where were you last night?"]
    assert all(map(hear.habit, yes)) and not any(map(hear.habit, no))


def test_later_days_answer_with_the_words_of_that_day(tmp_path):
    p = Play(tmp_path, REAL)
    p.end_day1()
    p.until("d2_day")
    p.edit(testimonies=[])                                # 첫날 들은 것과 상관없이
    say = lambda npc, text: p.post("/api/talk", npc=npc, text=text)      # noqa: E731
    assert "안 올라갔습니다" in say("boss", "12층에 올라가셨죠?")["line"]
    assert say("boss", "목요일 밤에 어디 계셨어요?")["new_testimonies"] == ["boss_home"]
    assert "사진" in say("sua", "모니터의 사진은 뭐예요?")["line"]
    p.until("d3_pm")
    assert "sunja_mix" in say("sunja", "큰소리를 들으셨다고요?")["new_testimonies"]
    assert "sunja_mix" not in say("sunja", "보통 몇 시에 출근하세요?")["new_testimonies"]


def test_the_ai_still_gets_every_typed_word(tmp_path):
    """AI 를 켰을 때는 전과 같다: 친 말은 화제로 바꾸지 않고 그대로 AI 에게 간다"""
    got = []

    class Ai(MockLLM):
        name = "claude"

        def reply(self, spec):
            got.append(spec)
            return NpcReply(action="answer", line="그건 왜요?", emotion="normal", trust_delta=0, suspicion_delta=0, reveals=[], thought="")
    c = TestClient(create_app(store=Store(tmp_path / "a.db"), memory=Memory(REAL, FakeEmbedder()), llm=Ai()))
    sid = c.post("/api/new").json()["sid"]
    r = c.post("/api/talk", json={"sid": sid, "npc": "sunja", "text": "11시 40분에 어디 계셨어요?"}).json()
    assert r["line"] == "그건 왜요?" and got[0].topic_facts == [] and not any(x["heard"] for x in r["choices"])
