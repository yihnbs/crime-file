from dataclasses import replace

import pytest

from app.content import load_content
from app.llm import LLMError, MockLLM, NpcReply
from app.memory import FakeEmbedder, Memory
from app.npc_agent import NpcAgent
from app.state import new_state


@pytest.fixture(scope="module")
def c():
    return load_content()


@pytest.fixture(scope="module")
def mem(c):
    return Memory(c, FakeEmbedder())


@pytest.fixture
def s(c):
    st = new_state(c)
    st.phase = "day"
    return st


class ScriptedLLM:
    """정해 둔 대사를 순서대로 돌려준다."""
    name = "test"

    def __init__(self, lines):
        self.lines, self.calls = list(lines), 0

    def reply(self, spec):
        self.calls += 1
        line = self.lines.pop(0) if self.lines else "..."
        return NpcReply(action="answer", line=line, emotion="normal", trust_delta=0,
                        suspicion_delta=0, reveals=[], thought="t")


class BrokenLLM:
    name = "broken"

    def reply(self, spec):
        raise LLMError("network: down")


def test_validator_blocks_unrevealed_secret_keyword(c, mem, s):
    llm = ScriptedLLM(["사실 제가 트로피로 때렸어요.", "또 트로피로 때렸다고요."])
    out = NpcAgent(c, mem, llm).run(s, "sua", "어젯밤 뭐 했어요?", topic="last_night")
    assert llm.calls == 2                      # 한 번 재시도
    assert "트로피로 때" not in out["line"]
    assert out["line"] == c.characters["sua"]["scripted"]["deflect"]


def test_llm_error_falls_back_to_script(c, mem, s):
    agent, script = NpcAgent(c, mem, BrokenLLM()), NpcAgent(c, mem, MockLLM())
    assert agent.run(s.model_copy(deep=True), "boss", "", topic="company")["line"] == script.run(s.model_copy(deep=True), "boss", "", topic="company")["line"]
    out = agent.run(s, "boss", "회사 얘기 좀 하죠")            # 직접 친 말은 없던 일로
    assert out["failed"] and out["line"] == c.characters["boss"]["scripted"]["fallback"] and not s.npc["boss"].history
    assert agent.health.public()["state"] == "lost"


def test_lie_is_recorded_as_testimony(c, mem, s):
    NpcAgent(c, mem, MockLLM()).run(s, "boss", "", topic="last_night")
    t = next(t for t in s.testimonies if t.id == "boss_home")
    assert t.lie_id == "boss_home"


def test_contradiction_turn_reveals_fact_and_sets_flag(c, mem, s):
    agent = NpcAgent(c, mem, MockLLM())
    agent.run(s, "boss", "", topic="last_night")
    s.clues.append("P1")
    out = agent.run(s, "boss", "", present={"clue": "P1", "lie_id": "boss_home"})
    assert out["contradiction"] is True
    assert s.flags["boss_contradicted"] is True
    assert "boss_hangang" in s.npc["boss"].revealed
    assert "boss_home" in s.npc["boss"].contradicted


def test_wrong_evidence_is_not_contradiction(c, mem, s):
    agent = NpcAgent(c, mem, MockLLM())
    out = agent.run(s, "boss", "", present={"clue": "K6", "lie_id": "boss_home"})
    assert out["contradiction"] is False
    assert not s.flags.get("boss_contradicted")
    assert "boss_hangang" not in s.npc["boss"].revealed


def test_recall_ranks_belief_aligned_memory_first_for_sunja(c, mem, s):
    bw = c.characters["sunja"]["belief_weight"]
    mems = mem.recall("sunja", "어젯밤 고함 소리 누구 목소리였어요?", s.sid, bw, k=6)
    texts = [m["text"] for m in mems]
    boss_i = next(i for i, t in enumerate(texts) if "대표님 목소리였던" in t)
    doubt_i = next(i for i, t in enumerate(texts) if "누구 것이었는지는" in t)
    assert boss_i < doubt_i


def test_hidden_memories_do_not_push_out_the_others(c, s, tmp_path):
    mem, q = Memory(c, FakeEmbedder(), path=str(tmp_path)), "어젯밤 고함 소리"      # 넣은 것이 다른 시험에 안 남게 따로 만든다
    col = mem._col("mem_sunja")
    col.add(ids=[f"x{i}" for i in range(20)], documents=[q] * 20, embeddings=mem.embedder.embed([q] * 20), metadatas=[{"importance": 5, "belief_align": 0, "sid": mem.seed, "gate": "x"}] * 20)
    assert len(mem.recall("sunja", q, s.sid, 0.0, k=4, blocked={"x"})) == 4


def test_panel_has_no_secret_text(c, mem, s):
    out = NpcAgent(c, mem, MockLLM()).run(s, "sua", "", topic="victim")
    panel_text = str(out["panel"])
    for f in c.characters["sua"]["facts"]:
        if f.get("secret"):
            assert f["text"] not in panel_text
    assert out["panel"]["action"] == "답함"     # 거짓말도 '답함'으로만 보인다
    assert "thought" not in out["panel"]


def test_gated_memory_not_recalled_before_reveal(c, mem, s):
    hidden = {f["id"] for f in __import__("app.rules", fromlist=["x"]).hidden_facts(c, s, "sunja")}
    assert "sunja_heard" in hidden                    # 신뢰 30 < 45
    mems = mem.recall("sunja", "어젯밤 고함 소리 누구 목소리였어요?", s.sid, 0.35, k=6, blocked=hidden)
    assert not any("누구 것이었는지는" in m["text"] for m in mems)
    s.npc["sunja"].trust = 50
    hidden = {f["id"] for f in __import__("app.rules", fromlist=["x"]).hidden_facts(c, s, "sunja")}
    mems = mem.recall("sunja", "어젯밤 고함 소리 누구 목소리였어요?", s.sid, 0.35, k=6, blocked=hidden)
    assert any("누구 것이었는지는" in m["text"] for m in mems)


def test_free_question_does_not_force_lie(c, mem, s):
    llm = ScriptedLLM(["재경 이사는 회사의 보물 같은 사람이었습니다."])
    NpcAgent(c, mem, llm).run(s, "boss", "윤재경 이사랑 무슨 사이예요?")
    assert not any(t.id == "boss_home" for t in s.testimonies)   # 묻지 않은 거짓말은 기록 안 됨


def test_free_question_lie_is_recorded_when_used(c, mem, s):
    class LieLLM(ScriptedLLM):
        def reply(self, spec):
            assert "준비한 거짓말" in spec.prompt
            return NpcReply(action="lie", line="어젯밤엔 집에 있었습니다.", emotion="normal", trust_delta=0,
                            suspicion_delta=0, reveals=[], thought="t")
    NpcAgent(c, mem, LieLLM([])).run(s, "boss", "어젯밤 9시 이후에 뭐 하셨어요?")
    assert any(t.id == "boss_home" and t.lie_id == "boss_home" for t in s.testimonies)


class Recorder(MockLLM):
    """받은 글(system + prompt)을 모아 둔다."""

    def __init__(self):
        self.seen = []

    def reply(self, spec):
        self.seen.append(spec.system + "\n" + spec.prompt)
        return super().reply(spec)


def test_future_lie_is_not_shown_to_ai(c, mem, s):
    """②는 ①이 깨진 다음에만 AI에게 넘어간다. 미리 보여 주면 먼저 말해 버린다."""
    llm = Recorder()
    agent = NpcAgent(c, mem, llm)
    second = c.lie("boss", "boss_out")["statement"]
    agent.run(s, "boss", "어젯밤에 뭐 하셨어요?")
    assert c.lie("boss", "boss_home")["statement"] in llm.seen[-1] and second not in llm.seen[-1]
    s.npc["boss"].contradicted.append("boss_home")
    agent.run(s, "boss", "그럼 회사에서는 언제 나오셨어요?")
    assert second in llm.seen[-1] and c.lie("boss", "boss_home")["statement"] not in llm.seen[-1]


def test_topic_button_tells_ai_what_was_asked(c, mem, s):
    """화제 버튼을 누르면 글이 없다. 무슨 화제인지 AI에게 알려 줘야 엉뚱한 대답을 안 한다."""
    llm = Recorder()
    agent = NpcAgent(c, mem, llm)
    for npc, ch in c.characters.items():
        for tp in ch["topics"]:
            agent.run(s, npc, topic=tp["id"])
            assert tp["prompt"] in llm.seen[-1].split("[형사]")[-1]
        agent.run(s, npc)
        assert llm.seen[-1].endswith("(처음 말을 건다)")


def test_retry_does_not_name_the_secret(c, mem, s):
    """다시 말하게 할 때 비밀 id를 알려 주면 AI가 자기가 범인인 걸 알게 된다."""
    class Slip(ScriptedLLM):
        seen = []

        def reply(self, spec):
            self.seen.append(spec.prompt)
            return super().reply(spec)
    llm = Slip(["제가 트로피로 때렸어요.", "잘 모르겠어요."])
    NpcAgent(c, mem, llm).run(s, "sua", "어젯밤 뭐 했어요?")
    assert len(llm.seen) == 2 and "다시 말해라" in llm.seen[1]
    for f in c.characters["sua"]["facts"]:
        if f.get("secret"):
            assert f["id"] not in llm.seen[1]


def test_evade_rule_differs_by_character(c, mem, s):
    llm = Recorder()
    agent = NpcAgent(c, mem, llm)
    agent.run(s, "sua", "어제 뭐 했어요?")
    assert "피하는 티가 나게" not in llm.seen[-1] and c.characters["sua"]["evade"] in llm.seen[-1]
    agent.run(s, "boss", "어제 뭐 했어요?")
    assert "피하는 티가 나게" not in llm.seen[-1] and c.characters["boss"]["evade"] in llm.seen[-1]


def test_reseeding_removes_old_memories(c, tmp_path):
    """새 기억이 전보다 적어도 옛 기억이 남지 않는다. 플레이하며 쌓인 기억은 그대로 둔다."""
    old = {**c.characters, "sua": {**c.characters["sua"], "memories": [
        {"text": f"옛 기억 {i}번. 떠보는 게 안전하다.", "importance": 5, "belief_align": 1} for i in range(20)]}}
    path = str(tmp_path / "chroma")
    m = Memory(replace(c, characters=old), FakeEmbedder(), path=path)
    m.remember("sua", "s1", "형사가 '식사는요'라고 물었다.")
    m = Memory(c, FakeEmbedder(), path=path)
    got = [x["text"] for x in m.recall("sua", "떠보는 게 안전하다", "s1", 0.5, k=50)]
    assert not any("옛 기억" in t for t in got)
    assert any("식사는요" in t for t in got)
    assert m._col("mem_sua").count() == len(c.characters["sua"]["memories"]) + 1


def test_players_talking_at_once_keep_their_own_testimony(c, mem):
    """둘이 동시에 물어도 증언은 물어본 사람의 수첩에 남는다."""
    from threading import Barrier, Thread

    class SlowLLM(MockLLM):                     # 둘 다 대답을 만드는 중에 만나게 한다
        def __init__(self, n):
            super().__init__(); self.gate = Barrier(n)

        def reply(self, spec):
            self.gate.wait(5)
            return super().reply(spec)

    asks = [(npc, i) for i, npc in enumerate(list(c.characters)[:3])]
    alone = []
    for npc, _ in asks:                         # 혼자 물었을 때의 결과
        st = new_state(c); st.phase = "day"
        NpcAgent(c, mem, MockLLM()).run(st, npc, topic=c.characters[npc]["topics"][0]["id"])
        alone.append(([t.npc for t in st.testimonies], len(st.npc[npc].history)))
    agent, states = NpcAgent(c, mem, SlowLLM(len(asks))), []
    for _ in asks:
        st = new_state(c); st.phase = "day"; states.append(st)
    ts = [Thread(target=agent.run, args=(states[i], npc), kwargs={"topic": c.characters[npc]["topics"][0]["id"]}) for npc, i in asks]
    [t.start() for t in ts]; [t.join(20) for t in ts]
    assert [([t.npc for t in st.testimonies], len(st.npc[npc].history)) for st, (npc, _) in zip(states, asks)] == alone


# ------------------------------------------------------------------ 같은 말 되풀이 막기, 물을수록 달라지는 태도
def test_same_answer_is_sent_back_once(c, mem, s):
    """시험 플레이에서 나온 막힘: 무엇을 물어도 같은 핑계. 한 번은 다시 시키고, 그래도 같으면 다른 대사로 바꾼다"""
    same = "그건 월요일 지나고 천천히 말씀드리겠습니다."
    agent = NpcAgent(c, mem, llm := ScriptedLLM([same]))
    assert agent.run(s, "boss", "어디 계셨어요?")["line"] == same and llm.calls == 1
    llm.lines = [same, "차 안에 있었다고 해 두죠."]
    assert agent.run(s, "boss", "정말 집에 계셨어요?")["line"] == "차 안에 있었다고 해 두죠."
    said = {same, "차 안에 있었다고 해 두죠."}
    for q in ("왜 말을 돌리세요?", "누구를 만났죠?", "대답하세요."):         # 끝까지 고집 부리는 AI
        llm.lines = [same, same]
        line = agent.run(s, "boss", q)["line"]
        assert line not in said, line
        said.add(line)


def test_repeat_is_allowed_when_nothing_else_is_left(c, mem, s):
    """바꿀 말이 떨어지면 막지 않고 그대로 둔다. 대화가 멈추는 것보다 낫다"""
    agent = NpcAgent(c, mem, llm := ScriptedLLM([]))
    for i in range(12):
        llm.lines = ["정말로 드릴 말씀이 하나도 없습니다."] * 2
        assert agent.run(s, "boss", f"질문 {i}")["line"]


def test_new_fact_is_not_a_repeat(c, mem, s):
    class Facts(ScriptedLLM):
        def reply(self, spec):
            self.calls += 1
            return NpcReply(action="answer", line="나올 때 인사드렸어요. 늘 제일 늦게까지 계시니까요.", emotion="normal",
                            trust_delta=0, suspicion_delta=0, reveals=["sua_last_seen"], thought="t")
    agent = NpcAgent(c, mem, llm := Facts([]))
    s.npc["sua"].history = [{"who": "백수아", "text": "나올 때 인사드렸어요. 늘 제일 늦게까지 계시니까요."}]
    agent.run(s, "sua", "마지막으로 본 게 언제예요?")
    assert llm.calls == 1                       # 아직 수첩에 없는 사실이면 막지 않는다
    agent.run(s, "sua", "그러니까 언제요?")
    assert llm.calls == 3                       # 이미 알려 준 사실을 똑같이 또 말하면 다시 시킨다


def test_pressing_changes_the_attitude(c, mem, s):
    llm = Recorder()
    agent = NpcAgent(c, mem, llm)
    seen = []
    for q in ("뭐 하셨어요?", "정말요?", "거짓말 같은데요.", "마지막으로 묻습니다."):
        agent.run(s, "boss", q)
        seen.append(next(i for i, note in enumerate(c.characters["boss"]["press"]) if note in llm.seen[-1]))
    assert seen[0] == 0 and seen[-1] == 2 and seen == sorted(seen)


def test_broken_lie_leaves_only_the_new_story(c, mem, s):
    llm = Recorder()
    agent = NpcAgent(c, mem, llm)
    s.npc["boss"].contradicted.append("boss_home")
    agent.run(s, "boss", "그날 어디 계셨어요?")
    assert "들통난 거짓말" in llm.seen[-1] and c.lie("boss", "boss_home")["statement"] not in llm.seen[-1]


def test_each_character_knows_what_they_do_not_know(c, mem, s):
    llm = Recorder()
    agent = NpcAgent(c, mem, llm)
    for npc, ch in c.characters.items():
        agent.run(s, npc, "그날 일을 말해 주세요")
        assert all(u in llm.seen[-1] for u in ch["unknown"])
        hidden = [w for f in ch["facts"] if f.get("secret") for w in f.get("keywords", [])]
        assert not [w for w in hidden for x in [*ch["unknown"], *ch["press"], *ch["deflects"]] if w in x]


def test_my_things_are_not_read_as_theirs():
    """'내가 입고 있던 옷'을 그대로 주면 할머니가 제 옷이라고 한다. 이름으로 바꿔 준다"""
    from app.npc_agent import named
    to = lambda text: named(text, "한여름", "한여름이")
    assert to("내가 그날 입고 있던 옷. 앞자락 올이 쓸려 나갔다.") == "한여름이 그날 입고 있던 옷. 앞자락 올이 쓸려 나갔다."
    assert to('휴대폰에 "내가 그랬어"라고 쳤다. 나는 웃고 있었다.') == '휴대폰에 "내가 그랬어"라고 쳤다. 한여름은 웃고 있었다.'
    assert to("22:36 여름 → 다인: 내가 그랬어\n내 손이 놓는다.") == "22:36 여름 → 다인: 내가 그랬어\n한여름의 손이 놓는다."
    assert to("내일 구청에 신고할게요") == "내일 구청에 신고할게요"


def test_shown_evidence_carries_its_name():
    """증거 이름이 빠지면 '말없이 내미셨는데 안 보인다'고 답한다"""
    from app.lang import tr
    assert "젖은 카디건" in tr("npc.line.present", name="젖은 카디건")


def test_a_quote_is_not_the_end_of_a_sentence():
    """할머니 말이 '놔!'에서 잘리던 것"""
    from app.psych import limit_sentences
    line = "나는 본 게 없어. 난 몰러. 다투는 소리랑 '놔!' 하는 목소리만 들었어."
    assert limit_sentences(line) == line
    assert limit_sentences(line + " 귤이나 먹어.") == line
    assert limit_sentences("창밖에서 '놔! 너까지' 하더라고. 그게 다여. 그만 물어. 가.") == "창밖에서 '놔! 너까지' 하더라고. 그게 다여. 그만 물어."


def test_rules_given_to_the_ai_are_not_spoken():
    from app.npc_agent import whole
    assert whole("그런 장부는 나는 몰라. … 아, 미안, 그건 쓰면 안 되는 말이었지.").startswith("그런 장부는 나는 몰라.")
    assert "쓰면" not in whole("그런 장부 얘기는 나 같은 사람이 아는 게 아니여… 아, 미안, 그건 쓰면 안 되는 말이었지.")
    assert whole("이거 하면 안 되는 말인데.") == "이거 하면 안 되는 말인데."


def test_a_badly_shaped_answer_is_asked_for_once_more(monkeypatch):
    from types import SimpleNamespace as N

    from app.llm import ClaudeLLM
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    ends, sent = ["schema_enforcement_failed", "end_turn"], []
    def send(**kw):
        sent.append(kw["model"])
        return N(stop_reason=ends[len(sent) - 1])
    assert ClaudeLLM("claude-sonnet-5-6")._call(send).stop_reason == "end_turn" and len(sent) == 2
