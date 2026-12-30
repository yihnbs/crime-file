"""Vercel 이 켜는 서버. 내 컴퓨터에서는 쓰지 않는다 (그때는 '게임 시작.command').

필요한 환경 변수: DATABASE_URL (Neon 을 붙이면 저절로 생긴다).
진짜 AI 는 꺼 두었다. ANTHROPIC_API_KEY 를 넣어도 정해진 대사로만 놀고 돈이 안 나간다.
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "backend"))

import app.memory as memory  # noqa: E402
from app.cloud import CloudStore, Visitor  # noqa: E402
from app.content import load_content  # noqa: E402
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
# 링크를 아는 아무나 들어오니 늘 정해진 대사로 돌린다. 일부러 진짜 AI 를 켜려면 llm=MockLLM() 을 빼고 키를 넣는다 (들어오는 사람 모두가 그 키로 돈을 쓴다)
app = create_app(content=content, store=store, llm=MockLLM(), memory=memory.Memory(content, sentences), words=words)
app.add_middleware(Visitor)
