"""강만수 대결만 바로 해 보기. 사용: python3 try_duel.py [포트]  →  http://127.0.0.1:<포트>/?duel=mansu

- 이 컴퓨터에서만 열린다. 저장 데이터는 data/duel_try 에 따로 둔다.
- 까닭을 직접 쓰면 Claude 가 뜻이 맞는지 본다. 돈이 나가므로 모두 합쳐 LIMIT 번까지만 부르고, 그다음에는 까닭 카드로 바뀐다.
  부른 횟수는 data/duel_try/ai_count.txt 에 남는다. 지우면 0부터 다시 센다.
- 열쇠는 game/.env 에서 읽는다. 없으면 ~/whiteout/game/.env."""
import os
import sys
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
HOME = Path.home() / "whiteout/game"
LIMIT = 40


def capped(llm, note: Path):
    from app.llm import LLMError
    real = llm._ask

    def ask(*a, **k):
        used = int(note.read_text() or 0) if note.exists() else 0
        if used >= LIMIT:
            raise LLMError("limit")
        note.write_text(str(used + 1))
        return real(*a, **k)
    llm._ask = ask
    return llm


def main():
    for env in (HERE.parent / ".env", HOME / ".env"):
        load_dotenv(env)
    import app.memory as mm
    if not (HERE / "data/model_cache").exists() and (HOME / "backend/data/model_cache").exists():
        mm.MODEL_CACHE = HOME / "backend/data/model_cache"          # 이미 받아 둔 모델을 같이 쓴다
    from app.content import load_content
    from app.llm import ClaudeLLM, get_llm
    from app.main import create_app
    from app.state import Store
    port, data = int(sys.argv[1]) if len(sys.argv) > 1 else 8737, HERE / "data/duel_try"
    data.mkdir(parents=True, exist_ok=True)
    llm = get_llm()
    if isinstance(llm, ClaudeLLM):
        llm = capped(llm, data / "ai_count.txt")
    c = load_content()
    app = create_app(content=c, store=Store(data / "game.db"), memory=mm.Memory(c, mm.FastEmbedder(), path=str(data / "chroma")), llm=llm)
    print(f"http://127.0.0.1:{port}/?duel=mansu  (AI {'켜짐' if isinstance(llm, ClaudeLLM) else '꺼짐, 까닭 카드로 한다'})", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    main()
