"""진짜 Claude 로 까닭 판정 10개. 열쇠는 게임이 읽는 파일에서 읽기만 한다 (출력하지 않는다)"""
import sys, time; S='/private/tmp/claude-501/s/604077061137/scratchpad/'; sys.dont_write_bytecode=True; sys.path.insert(0,S+'wt_cs/game/backend')
from dotenv import load_dotenv; load_dotenv('/Users/yubin/whiteout/game/.env')
import tempfile, pathlib; from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app.content import load_content; from app.main import create_app; from app.memory import FakeEmbedder, Memory; from app.state import Store; from app.llm import ClaudeLLM
llm=ClaudeLLM(); mem=Memory(load_content(),FakeEmbedder()); tests=[('right','문 앞에만 있었으면 제 손에 아저씨 신발 자국이 날 리가 없어요')]
c=TestClient(create_app(store=Store(pathlib.Path(tempfile.mkdtemp())/'d.db'),memory=mem,llm=llm)); print('model',llm.model)
def one(t):
    want,text=t; sid=c.post('/api/w/duel/new',json={}).json()['state']['sid']; do=lambda p,**b:c.post('/api/w/duel/'+p,json={'sid':sid,**b}).json()
    do('show',line='room',clue='T_ROOM'); do('show',line='fine',clue='RESTORE'); do('press',line='door'); r=do('show',line='never',clue='BRUISE'); assert r['kind']=='why',r
    t0=time.time(); r=do('why',text=text); got={'won':'right'}.get(r['kind'],r['kind']); return f"{'OK ' if got==want else 'XX '} 기대 {want} / 결과 {got} / {time.time()-t0:.1f}초 / {text} → {[l['text'] for l in r['lines']]}"
with ThreadPoolExecutor(3) as ex: print('\n'.join(ex.map(one,tests)))
