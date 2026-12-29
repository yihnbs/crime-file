"""검사·공개용 서버 (언어 선택이 든 버전). 진짜 Claude 는 부르지 않는다. 사용: python3 run_lang.py <backend_dir> <port> <data_dir>"""
import os, sys
sys.dont_write_bytecode = True
os.environ['LLM_MODE'] = 'mock'; os.environ['ANTHROPIC_API_KEY'] = ''
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import uvicorn
import app.memory as mm
mm.MODEL_CACHE = Path('/Users/yubin/whiteout/game/backend/data/model_cache')
import app.witness as ww, app.main as am, app.llm as L
from app.state import Store
port, data = int(sys.argv[2]), Path(sys.argv[3]); data.mkdir(parents=True, exist_ok=True); c = am.load_content()
app = am.create_app(content=c, store=Store(data / 'game.db'), memory=mm.Memory(c, mm.FastEmbedder(), path=str(data / 'chroma_new')), llm=L.MockLLM(), words=mm.FastEmbedder(ww.WORD_MODEL))
@app.middleware('http')
async def fresh(request, call_next):
    r = await call_next(request); r.headers['Cache-Control'] = 'no-cache'; return r
uvicorn.run(app, host='127.0.0.1', port=port, log_level='warning')
