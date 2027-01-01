"""기억 찾기(VectorDB)를 켰을 때와 껐을 때, 마을 아홉 명이 제 얘기를 얼마나 맞게 답하나. 열쇠말이 답에 들어 있으면 맞은 것으로 센다.
진짜 AI 를 쓴다 (서른여섯 번 묻는다. 돈이 조금 든다): python3 기억_비교.py"""
import os, re, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "game/backend"))
load_dotenv(Path.home() / "whiteout/game/.env")
os.environ.setdefault("WHITEOUT_MODEL", "claude-sonnet-5-6")
from fastapi.testclient import TestClient  # noqa: E402

from app import days, village_minds as V  # noqa: E402
from app.content import load_content  # noqa: E402
from app.llm import get_llm  # noqa: E402
from app.main import create_app  # noqa: E402
from app.memory import FastEmbedder, Memory  # noqa: E402
from app.state import Store  # noqa: E402

C, st = load_content(), Store(Path(tempfile.mkdtemp()) / "a.db")
web, H = TestClient(create_app(content=C, store=st, memory=Memory(days.shelf(C), FastEmbedder()), llm=get_llm())), {"X-Lang": "ko"}
Q=[('suncheol','장기알 없어진 건 뭘로 대신해요?','단추'),
     ('suncheol','밤에 별도 보세요? 몇 개까지 세요?','서른'),
     ('gapsu','허리는 왜 다치셨어요?','자루|감자'),
     ('gapsu','무서운 건 없어요?','벌'),
     ('malsuk','서운할 때는 뭐 하세요?','콩'),
     ('malsuk','안경은 어디 두세요?','이마'),
     ('tak','작년에 없어진 게 뭐예요?','닭'),
     ('tak','화분에는 뭐 키워요?','파'),
     ('eunchan','버스에서 노래는 몇 곡 불러요?','두 곡|두곡'),
     ('eunchan','운전석 옆에는 뭐가 있어요?','사탕'),
     ('jeongsik','안테나는 누가 자꾸 망가뜨려요?','까치'),
     ('jeongsik','의자 다리는 몇 번이나 갈았어요?','세 번'),
     ('chunho','좋아하는 음식이 뭐예요?','남|맛있게'),
     ('chunho','마을 방송은 무슨 얘기를 해요?','밥'),
     ('hyesuk','칭찬 들으면 어떻게 하세요?','빨래'),
     ('hyesuk','비 오는 날 빨래는 어떻게 해요?','줄'),
     ('boksun','비 오는 건 어떻게 아세요?','무릎'),
     ('boksun','남은 밥은 어떻게 하세요?','누룽지|말려')]
real=V._Drawer.recall
def one(q):
    n,text,key=q; sid=web.post('/api/new',json={'case':'village'}).json()['sid']; s=st.load(sid); s.day,s.beat,s.at=2,'v2_day',0; st.save(s)
    a=' '.join(web.post('/api/extra',json={'sid':sid,'npc':n,'text':text},headers=H).json()['lines']); return bool(re.search(key,a)),n,text,a
for name,f in (('기억 찾기 켬',real),
     ('기억 찾기 끔',lambda self,q,sid:[])):
    V._Drawer.recall=f
    with ThreadPoolExecutor(6) as p: r=list(p.map(one,Q))
    print('##',name,sum(x[0] for x in r),'/',len(r)); [print('  ','O' if x[0] else 'X',*x[1:],sep=' | ') for x in r]
