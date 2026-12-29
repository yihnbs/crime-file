"""시험 서버 (지금 코드). 진짜 Claude 는 부르지 않는다. POST /test/ai?mode=off|on|down 으로 AI 가 켜진 척, 끊긴 척을 한다.
사용: python3 run_ux.py <port> <data_dir>"""
import os, sys, time
sys.dont_write_bytecode = True
os.environ['LLM_MODE'] = 'mock'; os.environ['ANTHROPIC_API_KEY'] = ''
sys.path.insert(0, '/Users/yubin/whiteout/game/backend')
from pathlib import Path
import uvicorn
import app.memory as mm, app.witness as ww, app.main as am, app.llm as L
from app.state import Store
MODE = {'m': 'off'}
class Fake(L.MockLLM):
    name = 'claude'; model = 'fake'
    def reply(self, spec):
        if MODE['m'] == 'down': time.sleep(.8); raise L.LLMError('network: x')
        time.sleep(1.2); return super().reply(spec)
port, data = int(sys.argv[1]), Path(sys.argv[2]); data.mkdir(parents=True, exist_ok=True)
W = ww.Witness; pot = mm.FastEmbedder(ww.WORD_MODEL); healths = []
am.Witness = lambda st, me, llm, e, h: W(st, me, llm, pot, h)
H = L.Health
class HH(H):
    def __init__(self, llm): super().__init__(llm); healths.append(self)
am.Health = HH
llm = Fake() if len(sys.argv) > 3 else L.MockLLM()
c = am.load_content(); app = am.create_app(content=c, store=Store(data / 'game.db'), memory=mm.Memory(c, mm.FastEmbedder(), path=str(data / 'chroma')), llm=llm)
def mode(mode: str): MODE['m'] = mode; return MODE
app.router.routes.insert(0, __import__('fastapi').routing.APIRoute('/test/ai', mode, methods=['POST']))
@app.middleware('http')
async def fresh(request, call_next):
    r = await call_next(request); r.headers['Cache-Control'] = 'no-store'; return r
uvicorn.run(app, host='127.0.0.1', port=port, log_level='warning')
