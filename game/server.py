"""Vercel 이 켜는 서버. 내 컴퓨터에서는 쓰지 않는다 (그때는 '게임 시작.command').

필요한 환경 변수: DATABASE_URL (Neon 을 붙이면 저절로 생긴다).
진짜 AI 는 PUBLIC_AI=on 과 ANTHROPIC_API_KEY 를 둘 다 넣어야 켜진다. 키만 넣으면 정해진 대사로만 놀고 돈이 안 나간다.
켜면 하루 제한이 걸린다 (app/limit.py: AI_DAY_ONE, AI_DAY_ALL).
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "backend"))

import app.memory as memory  # noqa: E402
from app.cloud import CloudStore, Visitor, who  # noqa: E402
from app.content import load_content  # noqa: E402
from app.limit import LimitedLLM  # noqa: E402
from app.llm import MockLLM  # noqa: E402
from app.main import create_app  # noqa: E402
from app.witness import WORD_MODEL  # noqa: E402

MODELS = HERE / "models"                        # 올릴 때 build.py 가 받아 둔다

store = CloudStore(os.environ.get("DATABASE_URL") or os.environ["POSTGRES_URL"])
memory.Memory.diary = store
memory.MODEL_CACHE = tempfile.gettempdir()       # 여기서는 임시 폴더에만 쓸 수 있다. 모델은 models/ 에서 읽으니 비어 있어도 된다
words = memory.FastEmbedder(WORD_MODEL, mmap=True, specific_model_path=str(MODELS / "words"))      # 500MB 를 통째로 올리지 않고 쓰는 줄만 읽는다
sentences = memory.FastEmbedder(specific_model_path=str(MODELS / "sentences"), enable_cpu_mem_arena=False)
content = load_content()
# 링크를 아는 아무나 들어와 그 키로 돈을 쓴다. 그래서 일부러 켰을 때만, 하루 제한을 걸고 부른다
ai = os.environ.get("PUBLIC_AI") == "on" and os.environ.get("ANTHROPIC_API_KEY")
app = create_app(content=content, store=store, llm=LimitedLLM(store.spend, who.get) if ai else MockLLM(), memory=memory.Memory(content, sentences), words=words)
app.add_middleware(Visitor)
