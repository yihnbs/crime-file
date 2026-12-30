"""대사 확인용 서버: 지정한 백엔드 폴더로 띄운다. Claude API를 부르지 않고(mock), 사용자 저장 데이터도 안 건드린다.
사용: python3 run_mock_at.py <backend_dir> <port> <data_dir>"""
import os, sys
sys.dont_write_bytecode = True
os.environ['LLM_MODE'] = 'mock'
os.environ.pop('ANTHROPIC_API_KEY', None)
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import uvicorn
from app.content import CONTENT_DIR, load_content
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, FastEmbedder, Memory
import app.memory as mm
mm.MODEL_CACHE = Path('/Users/yubin/whiteout/game/backend/data/model_cache')
import app.witness as ww
_W = ww.Witness
import app.main as am
am.Witness = lambda st, me, llm, e=None: _W(st, me, llm, FastEmbedder(ww.WORD_MODEL))
from app.state import Store

port, data = int(sys.argv[2]), Path(sys.argv[3])
data.mkdir(parents=True, exist_ok=True)
print('content:', CONTENT_DIR, flush=True)
c = load_content()
app = create_app(content=c, store=Store(data / 'game.db'),
                 memory=Memory(c, FastEmbedder(), path=str(data / 'chroma_real')), llm=MockLLM())

@app.middleware('http')
async def fresh(request, call_next):          # 브라우저가 옛 화면 파일을 들고 있지 않게
    r = await call_next(request); r.headers['Cache-Control'] = 'no-cache'; return r

uvicorn.run(app, host='127.0.0.1', port=port, log_level='warning')
