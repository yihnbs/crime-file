"""AI 시험장 로컬 서버 테스트 (가짜 대답 모드 전용, 무료)."""
import base64
import sys
from pathlib import Path

from fastapi.testclient import TestClient

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from server import BudgetStore, create_lab_app  # noqa: E402


def test_budget_persistence_and_limits(tmp_path):
    path = tmp_path / "budget.json"
    b = BudgetStore(path, max_calls=200, max_cost=2.0)
    assert not b.is_limited()

    snap, m = b.add(50, 0.25, 100)
    assert snap["used_calls"] == 50
    assert m == 50
    assert not snap["limit_reached"]

    # 껐다 켜도 이어지는지 확인
    b2 = BudgetStore(path, max_calls=200, max_cost=2.0)
    assert b2.snapshot()["used_calls"] == 50
    assert b2.snapshot()["used_cost"] == 0.25

    snap2, _ = b2.add(150, 0.5, 300)
    assert snap2["used_calls"] == 200
    assert snap2["limit_reached"] is True


def make_client(tmp_path: Path, max_calls: int = 200, max_cost: float = 2.0) -> TestClient:
    return TestClient(create_lab_app(data_dir=tmp_path, force_mock=True, max_calls=max_calls, max_cost=max_cost))


def test_characters_and_status(tmp_path):
    c = make_client(tmp_path)
    st = c.get("/api/status").json()
    assert st["mode"] == "mock"
    assert st["budget"]["max_calls"] == 200
    assert st["budget"]["max_cost"] == 2.0

    chars = c.get("/api/characters").json()
    assert len(chars["village"]) == 9
    assert len(chars["ipo"]) == 3
    assert set(chars["village"][0]["hidden_by_day"].keys()) == {"1", "2", "3"}
    assert set(chars["ipo"][0]["hidden_by_day"].keys()) == {"1"}


def test_ask_village_and_ipo_and_save_verdict(tmp_path):
    c = make_client(tmp_path)

    r1 = c.post(
        "/api/ask",
        json={"case": "village", "npc": "chunho", "day": 2, "question": "요즘 마을 분위기 어때요?", "question_type": "떠보기"},
    )
    assert r1.status_code == 200, r1.text
    rec1 = r1.json()["record"]
    assert rec1["npc_name"] == "이장"
    assert rec1["day"] == 2
    assert rec1["answer"]
    assert rec1["mode"] == "mock"

    r2 = c.post(
        "/api/ask",
        json={"case": "ipo", "npc": "sua", "day": 1, "question": "어젯밤에 몇 시에 퇴근했어요?", "question_type": "몰아붙이기"},
    )
    assert r2.status_code == 200, r2.text
    rec2 = r2.json()["record"]
    assert rec2["npc_name"] == "백수아"
    assert rec2["day"] == 1
    assert rec2["answer"]

    p = c.patch(f"/api/records/{rec1['id']}", json={"human_verdict": "괜찮음", "memo": "말투 자연스러움"})
    assert p.status_code == 200
    assert p.json()["record"]["human_verdict"] == "괜찮음"
    assert p.json()["record"]["memo"] == "말투 자연스러움"

    csv_res = c.get("/api/records/export", params={"npc": "chunho", "verdict": "괜찮음"})
    assert csv_res.status_code == 200
    body = csv_res.content.decode("utf-8-sig")
    assert "이장" in body
    assert "백수아" not in body


def test_batch_csv_parse(tmp_path):
    c = make_client(tmp_path)
    csv_text = "캐릭터,일차,질문종류,질문\n이장,2,떠보기,비 많이 오네요\n백수아,1,엉뚱한 질문,점심 뭐 드셨어요?\n"
    b64 = base64.b64encode(csv_text.encode("utf-8")).decode("ascii")
    r = c.post("/api/batch/parse", json={"content_b64": b64})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["count"] == 2
    assert data["items"][0]["npc"] == "chunho"
    assert data["items"][0]["day"] == 2
    assert data["items"][1]["npc"] == "sua"
    assert data["items"][1]["day"] == 1
