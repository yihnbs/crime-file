"""녹화용 저장을 만든다: 수상한 마을 마지막 밤, 어느 굴을 열지 고르기 바로 앞. 여기서 「뒷마당」을 고르면 저녁상 장면이 나온다.
AI 는 안 부른다 (시험 코드가 정해진 대사로 대신 논다). 저장은 game/backend/data/demo 의 1번 칸에만 넣는다.
사용: /opt/anaconda3/envs/fintech/bin/python3 시연_저장_만들기.py  →  켜기: AI켜고_해보기.py 시연"""
import os
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["LLM_MODE"], os.environ["ANTHROPIC_API_KEY"] = "mock", ""
HERE = Path(__file__).resolve().parents[2] / "game" / "backend"
sys.path.insert(0, str(HERE))
from app.state import Store  # noqa: E402
from tests.test_village import Play  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    p = Play(Path(tmp), {"좋아하는 음식": "호박죽 말고 다", "어릴 때 별명": "꼬미"}, ["펜을 내려놓는다", "혜숙"])
    assert p.run(until="v4_where")["id"] == "v4_where"
    s = p.store.load(p.sid)
s.lives = 5
out = Store(HERE / "data" / "demo" / "game.db")
out.save(s)
out.put_slot(1, s.sid, {"spot": None, "seen": [], "time": int(time.time() * 1000)})
print("넣었다:", s.sid, "셋째 날", s.beat, "단서", len(s.clues) if hasattr(s, "clues") else "", "들은 지안 얘기", sum(k.startswith("jian") for k in s.flags))
