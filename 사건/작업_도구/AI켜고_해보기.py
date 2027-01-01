"""새 게임을 진짜 AI 로 켠다. 이 컴퓨터에서만 열린다 (http://localhost:8750). 끄려면 Ctrl+C.
사용: /opt/anaconda3/envs/fintech/bin/python3 AI켜고_해보기.py
열쇠와 낱말 모델은 ~/whiteout 것을 쓴다. 저장은 game/backend/data/play 에 남는다 (깃에는 안 올라간다).
뒤에 "시연" 을 붙이면 녹화용 저장이 든 게임을 따로 켠다 (http://localhost:8751, 저장은 data/demo). 하던 저장은 안 건드린다."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[2] / "game" / "backend"
OLD = Path.home() / "whiteout" / "game"
sys.path.insert(0, str(HERE))
from dotenv import load_dotenv  # noqa: E402

os.environ.setdefault("WHITEOUT_MODEL", "claude-sonnet-5-6")      # 발표용은 Sonnet. 답 100번에 1.8달러쯤. 공개 게임은 대본이라 상관없다
load_dotenv(OLD / ".env")
os.environ["LLM_MODE"] = "claude"
import uvicorn  # noqa: E402

import app.memory as mm  # noqa: E402

mm.MODEL_CACHE = OLD / "backend" / "data" / "model_cache"
from app import days, main, witness  # noqa: E402
from app.state import Store  # noqa: E402

DEMO = "시연" in sys.argv[1:]
PORT = 8751 if DEMO else 8750
data = HERE / "data" / ("demo" if DEMO else "play")
data.mkdir(parents=True, exist_ok=True)
c = main.load_content()
print("AI:", os.environ["WHITEOUT_MODEL"], flush=True)
app = main.create_app(content=c, store=Store(data / "game.db"), memory=mm.Memory(days.shelf(c), mm.FastEmbedder(), path=str(data / "chroma")), words=mm.FastEmbedder(witness.WORD_MODEL), show_mind=True)
print(f"http://localhost:{PORT}", flush=True)
print(f"AI 생각 과정 (시연용): http://localhost:{PORT}/mind.html", flush=True)
uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
