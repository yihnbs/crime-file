"""「기억을 잃은 목격자」 5장 판의 흐름표와 강만수 대결 대본을 검사한다.

꼭 필요한 단서를 못 얻어서 막히는 곳이 없는지, 맵마다 할 일이 있는지,
강만수를 가리키는 단서가 마지막 장 전에 나오지 않는지를 본다.
흐름표: 사건/기억을_잃은_목격자/흐름.json · 대결: game/frontend/duel/data.js
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FLOW = json.loads((ROOT / "사건/기억을_잃은_목격자/흐름.json").read_text(encoding="utf-8"))
_raw = (ROOT / "game/frontend/duel/data.js").read_text(encoding="utf-8").strip()
DUEL = json.loads(_raw[_raw.index("{"):].rstrip(";"))

ITEMS = {i["id"]: i for i in FLOW["items"]}
PLACES = {p["id"]: p for p in FLOW["places"]}
LAST = max(c["n"] for c in FLOW["chapters"])


def reachable(chapter: int) -> set[str]:
    """그 장까지 왔을 때 얻을 수 있는 것 전부. 앞 장을 못 넘기면 거기서 멈춘다."""
    have: set[str] = set()
    for c in FLOW["chapters"]:
        if c["n"] > chapter:
            break
        grew = True
        while grew:
            grew = False
            opened = {p["id"] for p in FLOW["places"] if p["chapter"] <= c["n"] and set(p["needs"]) <= have}
            for i in FLOW["items"]:
                if i["id"] not in have and i["chapter"] <= c["n"] and i["place"] in opened and set(i["needs"]) <= have:
                    have.add(i["id"]); grew = True
        if c["n"] < chapter and not set(c["gate"]) | set(c["deduce"]["needs"]) <= have:
            break
    return have


def needed() -> set[str]:
    """장을 넘기거나 추리를 채우거나 대결을 깨는 데 드는 것과, 그것을 얻는 데 드는 것"""
    todo = [x for c in FLOW["chapters"] for x in c["gate"] + c["deduce"]["needs"]]
    todo += [e for r in DUEL["rounds"] for b in r["breaks"] if not b.get("optional") for e in b["evidence"]] + DUEL["last"]["evidence"]
    seen: set[str] = set()
    while todo:
        x = todo.pop()
        if x in seen:
            continue
        seen.add(x); todo += ITEMS[x]["needs"] + PLACES[ITEMS[x]["place"]]["needs"]
    return seen


def test_ids_are_known():
    for i in FLOW["items"]:
        assert i["place"] in PLACES, i["id"]
        assert i["how"] in FLOW["how"], f'{i["id"]}: AI 답변에만 맡긴 단서는 안 된다'
        assert set(i["needs"]) <= set(ITEMS), i["id"]
    for p in FLOW["places"]:
        assert set(p["needs"]) <= set(ITEMS), p["id"]
    for c in FLOW["chapters"]:
        assert set(c["gate"]) | set(c["deduce"]["needs"]) <= set(ITEMS), c["n"]


def test_no_chapter_blocks():
    """장마다, 그 장을 넘기는 데 필요한 것과 추리에 쓸 낱말을 그 장 안에서 다 얻을 수 있다"""
    for c in FLOW["chapters"]:
        have = reachable(c["n"])
        assert not set(c["gate"]) - have, f'{c["n"]}장을 못 넘긴다: {set(c["gate"]) - have}'
        assert not set(c["deduce"]["needs"]) - have, f'{c["n"]}장 추리를 못 채운다: {set(c["deduce"]["needs"]) - have}'


def test_everything_can_be_found():
    """자기 자물쇠 뒤에 든 열쇠가 없다: 끝까지 가면 적어 둔 것을 전부 얻는다"""
    assert not set(ITEMS) - reachable(LAST)


def test_item_never_needs_a_later_one():
    for i in FLOW["items"]:
        for n in i["needs"]:
            assert ITEMS[n]["chapter"] <= i["chapter"], f'{i["id"]} 는 뒤에 나오는 {n} 이 있어야 한다'


def test_every_place_has_work():
    """맵마다 거기서만 얻는 것이 있고, 그 가운데 하나는 끝까지 가는 데 꼭 쓰인다. 여섯 곳이다"""
    assert len(PLACES) == 6
    must = needed()
    for p in PLACES:
        here = [i["id"] for i in FLOW["items"] if i["place"] == p]
        assert here, f"{p}: 할 일이 없는 맵"
        assert set(here) & must, f"{p}: 여기서 얻는 것이 하나도 안 쓰인다"


def test_place_opens_with_something_to_do():
    """맵이 열리는 장에 거기서 할 일이 있다"""
    for p in FLOW["places"]:
        assert any(i["place"] == p["id"] and i["chapter"] == p["chapter"] for i in FLOW["items"]), p["id"]


def test_culprit_stays_hidden():
    """강만수를 가리키는 단서는 마지막 장에만 나온다. 그 앞에는 다르게 읽히는 힌트만 있다"""
    for i in FLOW["items"]:
        if i.get("points") == "mansu":
            assert i["chapter"] == LAST, i["id"]
    for name in ("R_HOLES", "NOBREATH", "EMPTY_OFFICE", "FOOT"):   # 빈 나사 구멍, 숨이 안 찼다, 빈 관리실, 세 줄 발자국
        assert ITEMS[name]["chapter"] == LAST and ITEMS[name]["points"] == "mansu"
    early = reachable(LAST - 1)
    assert not [i for i in early if ITEMS[i].get("points") == "mansu"]


def test_suspect_order_and_memories():
    assert FLOW["suspects"] == ["me", "doyun", "sera", "doyun", "mansu"]
    assert [c["deduce"]["who"] for c in FLOW["chapters"]][1:] == ["최도윤", "오세라", "정다인", "강만수"]
    assert len([i for i in FLOW["items"] if i["how"] == "recall"]) == 8


def test_deduction_has_four_blanks():
    for c in FLOW["chapters"]:
        assert all(c["deduce"][k] for k in ("ask", "who", "when", "where", "why")), c["n"]


# ------------------------------------------------------------------ 강만수 대결
def test_duel_uses_evidence_the_player_has():
    """대결에 나오는 증거는 전부 마지막 장에서 대결 전에 얻을 수 있다"""
    have = reachable(LAST)
    for e in DUEL["evidence"]:
        assert e["id"] in have, e["id"]
        assert e["keys"], f'{e["id"]}: 말로 따질 때 알아들을 낱말이 없다'
    known = {e["id"] for e in DUEL["evidence"]}
    for r in DUEL["rounds"]:
        for b in r["breaks"]:
            assert set(b["evidence"]) <= known, b["id"]
        for s in r["soon"]:
            assert set(s["evidence"]) <= known
    assert set(DUEL["last"]["evidence"]) <= known


def test_duel_can_be_finished():
    """증언마다 꼭 깨야 하는 거짓말을 차례로 깰 수 있다. 숨은 줄은 누가 열어 준다"""
    for r in DUEL["rounds"]:
        lines = {l["id"]: l for l in r["lines"]}
        shown = {i for i, l in lines.items() if not l.get("hidden")}
        done: set[str] = set()
        must = [b for b in r["breaks"] if not b.get("optional")]
        assert must, r["id"]
        grew = True
        while grew:
            grew = False
            for b in r["breaks"]:
                if b["id"] in done or not set(b.get("needs", [])) <= done or not set(b["lines"]) & shown:
                    continue
                done.add(b["id"]); grew = True
                if b.get("reveal"):
                    shown.add(b["reveal"])
        assert {b["id"] for b in must} <= done, f'{r["id"]}: 못 깨는 거짓말 {[b["id"] for b in must if b["id"] not in done]}'
        assert shown == set(lines), f'{r["id"]}: 끝까지 안 나오는 줄이 있다'
        for b in r["breaks"]:
            assert set(b["lines"]) | set(b.get("strike", [])) <= set(lines), b["id"]
            assert b.get("optional") or b.get("hint"), f'{b["id"]}: 막혔을 때 나올 혼잣말이 없다'
            says = b["say"].values() if isinstance(b["say"], dict) else [b["say"]]
            if isinstance(b["say"], dict):
                assert set(b["say"]) == set(b["evidence"]), b["id"]
            assert all(says)
        for l in r["lines"]:
            assert l["press"], f'{l["id"]}: 캐물을 말이 없다'
            assert not (l.get("truth") and any(l["id"] in b["lines"] for b in r["breaks"])), l["id"]


def test_duel_keeps_the_fixed_lines():
    """설계안에서 정해 둔 강만수의 대사가 그대로 들어 있다"""
    text = json.dumps(DUEL, ensure_ascii=False)
    for line in ("하루만 있었으면 됐어", "창문 박아 주려고 들고 왔지. 남은 거니까", "그런데 학생이 불렀잖아. 도와 달라고",
                 "둘 다 올라오면, 내가 거기서 빌고 있었다고 말할 거 아니야", "매일 물어봤지. 뭐 좀 생각나는 거 있냐고"):
        assert line in text, line
