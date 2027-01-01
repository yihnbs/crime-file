"""언어: 글만 다르고 사건은 같다. 빠진 글이 없고, 숫자와 시각이 같고, 영어 화면에 한글이 안 남고, 언어를 바꿔도 판이 이어진다."""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.content import load_content
from app.lang import DIR, LANGS, every, fill, look, now, tr, using
from app.llm import MockLLM, NpcReply
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.npc_agent import NpcAgent, contains_secret, said_before
from app.psych import limit_sentences
from app.rules import hidden_facts
from app.state import Store, new_state
from app.witness import Witness, _read

FRONT = Path(__file__).resolve().parents[2] / "frontend"
HANGUL = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")
FILES = sorted(str(f.relative_to(DIR / "ko").with_suffix("")) for f in (DIR / "ko").rglob("*.json"))
OTHERS = [l for l in LANGS if l != "ko"]
EN = {"X-Lang": "en"}


def book(lang: str, name: str) -> dict:
    f = FRONT / "lang" / f"{lang}.json" if name == "화면" else DIR / lang / f"{name}.json"
    return json.loads(f.read_text(encoding="utf-8"))


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(store=Store(tmp_path / "l.db"), memory=Memory(load_content(), FakeEmbedder()), llm=MockLLM()))


# ------------------------------------------------------------------ 글
@pytest.mark.parametrize("lang", OTHERS)
@pytest.mark.parametrize("name", [*FILES, "화면"])
def test_every_language_has_the_same_keys(lang, name):
    ko, other = book("ko", name), book(lang, name)
    assert set(ko) == set(other)
    for k, v in other.items():
        assert type(v) is type(ko[k]) and v, k
        assert not HANGUL.search(json.dumps(v, ensure_ascii=False)), f"{k} 에 한글이 남았다: {v}"
        if isinstance(v, str):                                   # 끼워 넣는 자리도 같아야 한다
            assert set(re.findall(r"\{(\w+)", v)) == {s.removesuffix("_ga") if s not in v else s for s in re.findall(r"\{(\w+)", ko[k])}, k


# 두 언어가 숫자를 다르게 적는 자리. (한국어 글, 영어 글) 을 같은 모양으로 맞춘 뒤 견준다
WON = re.compile(r"(\d+)만(?: ?(\d+)천)?")
WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {"first": "1", "third": "3", "march": "3", "september": "9", "november": "11"}


def numbers(text: str) -> set[str]:
    text = re.sub(r"(\d),(?=\d{3})", r"\1", WON.sub(lambda m: str(int(m[1]) * 10000 + int(m[2] or 0) * 1000), text))
    text = re.sub(r"(\d+) million", lambda m: str(int(m[1]) * 1000000), text)
    return {n.lstrip("0") or "0" for n in re.findall(r"\d+", text)}


def test_the_same_numbers_and_times_in_english():
    odd = []
    for name in FILES:
        if name == "server":
            continue
        ko, en = book("ko", name), book("en", name)
        for k, v in ko.items():
            if k.rsplit(".", 1)[-1] in ("say", "not", "hear", "mark", "key", "cues", "keywords", "motifs") or not isinstance(v, str):
                continue
            a, b = numbers(v), numbers(en[k])
            spelled = {WORDS[w] for w in re.findall(r"[a-z]+", en[k].lower()) if w in WORDS}
            if not a <= b | spelled:
                odd.append((name, k, sorted(a - b - spelled), v[:40], en[k][:60]))
    assert not odd, "\n".join(map(str, odd))


def test_facts_live_in_one_place():
    """범인, 여는 조건, 무엇이 무엇을 깨는지는 언어 파일이 아니라 content/*.json 에만 있다"""
    def bones(o):
        if isinstance(o, dict):
            return {k: bones(v) for k, v in o.items() if k not in ("cues", "keywords", "motifs")}
        return [bones(v) for v in o] if isinstance(o, list) else None if isinstance(o, str) and (" " in o or HANGUL.search(o)) else type(o).__name__
    for name in FILES:
        if name in ("server", "glossary"):
            continue
        for lang in OTHERS:
            raw, en = json.loads((DIR.parent / f"{name}.json").read_text()), fill(name, lang)
            def same(a, b, at=""):
                if a == "@":
                    return
                assert type(a) is type(b), at
                if isinstance(a, dict):
                    assert a.keys() == b.keys(), at
                    [same(a[k], b[k], f"{at}.{k}") for k in a]
                elif isinstance(a, list):
                    assert len(a) == len(b), at
                    [same(x, y, f"{at}.{i}") for i, (x, y) in enumerate(zip(a, b))]
                else:
                    assert a == b, at
            same(raw, en, name)
    finals = [_read("final", l) for l in LANGS]
    assert len({f["culprit"] for f in finals}) == 1


@pytest.mark.parametrize("lang", LANGS)
def test_names_on_screen_match_names_in_the_story(lang):
    """화면은 대사의 이름표를 보고 초상화와 목소리를 고른다"""
    ui, c, w = book(lang, "화면"), load_content(lang), _read("cast", lang)
    for nid, ch in c.characters.items():
        assert ui[f"name.{nid}"] == ch["name"]
    for nid, x in c.extras.items():
        assert ui[f"name.{nid}"] == x["name"]
    assert ui["name.det"] == w["det"]["name"]
    who = {l["who"] for s in c.scenes.values() if isinstance(s, list) for l in s if l.get("who")}
    assert {ui["me"], ui["who.senior"], ui["name.sua"], ui["name.boss"]} <= who
    known = {c2["name"] for c2 in w.values()} | {ui["me"], "???", _read("rookie", lang)["name"]}
    for lines in _read("scenes", lang).values():
        for l in lines if isinstance(lines, list) else lines.values():
            assert not l.get("who") or l["who"] in known


@pytest.mark.parametrize("lang", LANGS)
def test_glossary_words_are_in_the_documents(lang):
    c = load_content(lang)
    text = " ".join(f"{d['title']} {d['body']}" for d in c.docs)
    assert not [g["term"] for g in c.glossary if g["term"] not in text]


@pytest.mark.parametrize("lang", LANGS)
def test_patterns_are_valid_and_scripts_do_not_leak(lang):
    for name in FILES:
        for k, v in book(lang, name).items():
            if k.rsplit(".", 1)[-1] in ("say", "not") and isinstance(v, str):
                re.compile(v)
    for c in (load_content(lang).characters, _read("cast", lang)):
        for nid, ch in c.items():
            gated = [f for f in ch["facts"] if not f["reveal"].get("always")]
            for line in [*ch["scripted"].values(), *ch.get("deflects", []), *[l["statement"] for l in ch["lies"]]]:
                assert not contains_secret(line, [f for f in gated if f["text"] != line]), (nid, line)


def test_missing_words_fall_back_to_english_then_korean(monkeypatch):
    from app import lang
    books = {("en", "server"): {"b": "B"}, ("ko", "server"): {"b": "나", "c": "다"}, ("fr", "server"): {"a": "A"}}
    monkeypatch.setattr(lang, "table", lambda l, n: books.get((l, n), {}))
    assert [look("server", k, "fr") for k in "abc"] == ["A", "B", "다"]


# ------------------------------------------------------------------ 영어로 하는 검사
def test_secrets_are_caught_in_either_language():
    c = load_content("en")
    s = new_state(c)
    hidden = hidden_facts(c, s, "sua")
    for line in ("Fine. I killed them.", "I  KILLED the director.", "It was hit with the trophy, yes.", "Someone cloned the voice."):
        assert contains_secret(line, hidden), line
    assert contains_secret("Fine.", hidden) is None
    assert contains_secret("I'm not sure. Have you eaten?", hidden) is None
    ko = next(k for f in load_content().characters["sua"]["facts"] if f["id"] == "sua_secret" for k in f["keywords"] if HANGUL.search(k))
    assert contains_secret(f"{ko}...", hidden)                   # 영어로 하다가 한국어로 새어도 걸린다


def test_english_reply_with_a_secret_is_replaced():
    class Leaky(MockLLM):
        def reply(self, spec):
            assert "Always speak in English" in spec.system and not HANGUL.search(spec.system + spec.prompt)
            return NpcReply(action="answer", line="I hit the director with the trophy.", emotion="normal", trust_delta=0, suspicion_delta=0, reveals=[], thought="")
    c = load_content("en")
    s = new_state(c)
    out = NpcAgent(c, Memory(c, FakeEmbedder()), Leaky()).run(s, "sua", player_text="What did you do?")
    assert "trophy" not in out["line"] and out["panel"]["retries"] == 1
    assert not HANGUL.search(json.dumps(out, ensure_ascii=False))


def test_english_sentences_and_repeats():
    line = "Mr. Kang left at 8:30 p.m. yesterday. I saw him. Dr. Yoon did not. Then I went home."
    assert limit_sentences(line) == "Mr. Kang left at 8:30 p.m. yesterday. I saw him. Dr. Yoon did not."
    with using("en"):
        assert said_before("I really can't tell you anything more about that night.", ["Look, I really can't tell you anything more about that night."])
        assert not said_before("I was at the cafe with the team.", ["I was at home, resting. I left at 8:30."])
        assert not said_before("Yes.", ["Yes, I was there."])


@pytest.fixture(scope="module")
def forgetful():
    return Witness(None, Memory(load_content(), FakeEmbedder()), MockLLM(), None, None, "en")


@pytest.mark.parametrize("word,mem", [("rain", "M1"), ("It was raining", "M1"), ("we fought", "M2"), ("my phone", "M4"), ("Buttons", "M5"), ("her hand", "M3"), ("a voice", "M6"), ("I held on", "M7"), ("Footsteps", "M8"), ("the cake", "s_cake")])
def test_english_words_bring_back_the_right_memory(forgetful, word, mem):
    with using("en"):
        best = dict(forgetful.memory.feel(word))
        assert best[mem] >= 0.8 and best[mem] == max(best.values()), (word, best)


@pytest.mark.parametrize("npc,text,clue", [
    ("doyun", "The front door log shows you coming in", "GATE"), ("doyun", "You came in at 9 p.m.", "GATE"), ("sera", "You texted Dain about the deposit", "RESTORE"),
    ("mansu", "She sent you three messages about it", "RESTORE"), ("mansu", "You weren't even out of breath", "BREATH"), ("mansu", "You were already there at the door", "BREATH")])
def test_a_lie_breaks_when_english_words_name_the_evidence(forgetful, npc, text, clue):
    with using("en"):
        s = forgetful.new()
        assert forgetful._spoken(s, npc, text) is None           # 없는 증거는 넘겨짚어도 안 통한다
        s.clues.append(clue)
        assert forgetful._spoken(s, npc, text) == clue
        assert forgetful._spoken(s, npc, "How are you feeling today?") is None


# ------------------------------------------------------------------ 언어 바꾸기
def test_server_answers_in_the_language_of_the_request(client):
    sid = client.post("/api/new").json()["sid"]
    ko = client.get("/api/state", params={"sid": sid}).json()
    en = client.get("/api/state", params={"sid": sid}, headers=EN).json()
    assert HANGUL.search(json.dumps(ko, ensure_ascii=False)) and not HANGUL.search(json.dumps(en, ensure_ascii=False))
    assert client.get("/api/state", params={"sid": "zz"}, headers=EN).json()["detail"] == tr("err.session", "en")
    assert client.get("/api/state", params={"sid": "zz"}, headers={"X-Lang": "xx"}).json()["detail"] == tr("err.session", "en")
    assert now.get() == "ko"


def test_switching_language_in_the_middle_keeps_the_game(client):
    """한국어로 하다가 영어로, 다시 한국어로. 증언은 그때그때 지금 언어로 보이고, 모순도 그대로 잡힌다"""
    sid = client.post("/api/new").json()["sid"]
    post = lambda url, h=None, **k: client.post(url, json={"sid": sid, **k}, headers=h or {}).json()
    post("/api/talk", npc="boss", choice="last_night")
    post("/api/open_doc", EN, doc="d_parking")
    said = client.get("/api/state", params={"sid": sid}, headers=EN).json()["state"]["testimonies"]
    assert [t["text"] for t in said] == [load_content("en").lie("boss", "boss_home")["statement"]]
    found = post("/api/search", EN, query="Kang Taeo")
    assert found["said"] and not HANGUL.search(json.dumps(found, ensure_ascii=False))
    out = post("/api/talk", EN, npc="boss", present={"clue": "P1", "lie_id": "boss_home"})
    assert out["contradiction"] and not HANGUL.search(json.dumps(out, ensure_ascii=False))
    back = client.get("/api/state", params={"sid": sid}).json()["state"]
    assert back["npc"]["boss"]["contradicted"] == ["boss_home"]
    assert all(HANGUL.search(t["text"]) for t in back["testimonies"])
    client.put("/api/slots/1", json={"sid": sid})
    slots = client.get("/api/slots", headers=EN).json()
    assert not HANGUL.search(json.dumps(slots, ensure_ascii=False))
    assert client.post("/api/slots/1/load", headers=EN).json()["state"]["clues"][-1]["name"] == load_content("en").clues["P1"]["name"]


def test_history_from_another_language_still_belongs_to_the_right_person():
    c = load_content("en")
    s = new_state(c)
    s.npc["sua"].history = [{"who": "형사", "text": "어디 있었어요?"}, {"who": "백수아", "text": "카페요."}]
    agent = NpcAgent(c, Memory(c, FakeEmbedder()), MockLLM())
    assert agent._mine({"npc": "sua", "state": s}) == ["카페요."]
    assert every("player.ipo.me") >= {"형사", "Detective"}


def test_witness_plays_in_english_from_the_first_word(client):
    sid = client.post("/api/w/new", headers=EN).json()["sid"]
    post = lambda url, **k: client.post(url, json={"sid": sid, **k}, headers=EN).json()
    seen = [post("/api/w/look", spot="w_hand"), post("/api/w/recall", text="rain"), post("/api/w/next", n=1), post("/api/w/talk", npc="mansu", topic="night"), post("/api/w/recall", text="zzz")]
    assert seen[1]["kind"] == "memory" and seen[2]["event"] == {"type": "chapter", "n": 2}
    assert not HANGUL.search(json.dumps(seen, ensure_ascii=False))
