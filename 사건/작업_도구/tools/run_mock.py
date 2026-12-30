"""테스트용 서버: Claude API를 부르지 않고(mock), 사용자 저장 데이터(game/backend/data)도 건드리지 않는다.
사용: python3 run_mock.py <port> <data_dir>"""
import os, sys
sys.dont_write_bytecode = True
os.environ['LLM_MODE'] = 'mock'
sys.path.insert(0, '/Users/yubin/whiteout/game/backend')
from pathlib import Path
import uvicorn
from app.content import load_content
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store

port, data = int(sys.argv[1]), Path(sys.argv[2])
data.mkdir(parents=True, exist_ok=True)
c = load_content()
app = create_app(content=c, store=Store(data / 'game.db'),
                 memory=Memory(c, FakeEmbedder(), path=str(data / 'chroma')), llm=MockLLM())
uvicorn.run(app, host='127.0.0.1', port=port, log_level='info')
