"""정답을 모르는 풀이꾼. 빈 폴더, 도구 없음, 기억 없음. 플레이어 화면에 보이는 것만 글로 준다. python3 solve.py <번호>"""
import sys, os, json, re, subprocess, tempfile, time
S='/private/tmp/claude-501/s/604077061137/scratchpad/'; os.environ['LLM_MODE']='mock'; os.environ['ANTHROPIC_API_KEY']=''; sys.dont_write_bytecode=True
sys.path.insert(0,S+'wt_cs/game/backend'); n=sys.argv[1]
from fastapi.testclient import TestClient
from app.content import load_content
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store
tmp=tempfile.mkdtemp(); env={k:v for k,v in os.environ.items() if not k.startswith(('CLAUDE','ANTHROPIC'))}
def claude(system,p):
    for _ in range(3):
        r=subprocess.run(['claude','-p','--model','opus','--effort','low','--safe-mode','--tools','','--no-session-persistence','--system-prompt',system,'--output-format','json'],input=p,capture_output=True,text=True,cwd=tmp,env=env,timeout=120)
        try:
            j=json.loads(r.stdout); j=j if isinstance(j,dict) else [x for x in j if x.get('type')=='result'][-1]; assert not j.get('is_error'); return j['result']
        except Exception: err=(r.stdout+r.stderr)[:300]; time.sleep(3)
    sys.exit('실패 '+err)
class Judge:      # 게임과 같은 판정 지시문을 게임 열쇠 없이 돌린다
    name='cli'; model='opus'
    def choose(self,system,prompt,shape):
        f=next(iter(shape.model_fields)); t=claude(system,prompt+'\n\nJSON 하나만: {"%s": "..."}'%f); return shape(**json.loads(re.search(r'\{.*?\}',t,re.S).group()))
    def reply(self,spec): raise NotImplementedError
c=TestClient(create_app(store=Store(__import__('pathlib').Path(tmp)/'d.db'),memory=Memory(load_content(),FakeEmbedder()),llm=Judge()))
j=c.post('/api/w/duel/new',json={}).json(); st=j['state']; sid=st['sid']; ppl=st['people']; nm=lambda w:{'me':'나(한여름)','det':'민상혁 형사','':'(지문)'}.get(w) or ppl[w]['name']
book=[]; ids={}
for k in st['clues']: ids[len(book)+1]=k['id']; book.append(f"{len(book)+1}. [{'기억' if k['kind']=='memory' else '모은 것'}] {k['name']}: {k['text']}")
for t in st['testimonies']: ids[len(book)+1]=t['id']; book.append(f"{len(book)+1}. [들은 말] {ppl[t['npc']]['name']}: {t['text']}")
SYS='너는 추리게임을 하는 플레이어다. 화면에 보이는 것만 보고 스스로 푼다. 답은 JSON 하나만 쓴다.'
RULE='''너는 기억을 잃고 입원한 대학생 한여름이다. 친구 다인이가 비 오는 밤 옥상에서 떨어져 죽었고, 너는 옆에 쓰러져 있었다. 지금은 밤 병실, 건물 관리인 강만수와 마주 앉아 있다.
상대의 증언을 한 줄씩 보며 고른다. 거짓말이라고 생각하는 줄에 수첩의 것을 내밀면 된다. 어디가 거짓인지, 내민 것이 맞았는지는 따로 알려 주지 않는다. 엉뚱한 것을 내밀면 경계심이 오르고 5가 되면 처음부터 다시다.
할 수 있는 것: {"do":"press","line":줄번호} 캐묻기 / {"do":"show","line":줄번호,"item":수첩번호} 내밀기 / {"do":"hint"} 막혔을 때만 힌트. 고른 까닭을 "think" 에 한 문장으로 붙인다.'''
log=[]; hear=lambda ls: log.extend(f"{nm(l['who'])}: {l['text']}" for l in ls); hear(j['lines']); rec=[]; rnd=None
for turn in range(60):
    d=st['duel']
    if d['stage']=='won': break
    if d['stage']=='full': j=c.post('/api/w/duel/again',json={'sid':sid}).json(); st=j['state']; log.append('[경계심이 가득 차 처음부터 다시]'); hear(j['lines']); rec.append('AGAIN'); continue
    if d['stage']=='say':
        now='\n'.join(f"{i+1}. {l['text']}{' (캐물어 봤다)' if l['pressed'] else ''}" for i,l in enumerate(d['lines']))
        ask=f"[지금 증언: {d['title']}]\n{now}\n경계심 {d['wary']}/5"
    else: ask='형사가 직접 말해 보라고 한다. 왜 거짓말인지 네 말로 한두 문장 쓴다: {"do":"why","text":"..."} . 그만두려면 {"do":"back"}, 막히면 {"do":"hint"}'
    a=json.loads(re.search(r'\{.*\}',claude(SYS,RULE+'\n\n[수첩]\n'+'\n'.join(book)+'\n\n[지금까지]\n'+'\n'.join(log)+'\n\n'+ask),re.S).group())
    do=a['do']; b={'sid':sid}
    try:
        if do in('press','show'): b['line']=d['lines'][int(a['line'])-1]['id']
        if do=='show': b['clue']=ids[int(a['item'])]; log.append(f"[내밀었다: {book[int(a['item'])-1][:40]} → \"{d['lines'][int(a['line'])-1]['text']}\"]")
        if do=='why': b['text']=a['text']; log.append('나(한여름): '+a['text'])
        r=c.post('/api/w/duel/'+do,json=b); j=r.json(); assert r.status_code==200,j
    except Exception as e: log.append(f'[할 수 없다] {e}'[:120]); rec.append('BAD '+str(a)); continue
    st=j['state']; rec.append(f"{d['title']} | {do} {b.get('line','')} {b.get('clue','')} → {j['kind']} | {a.get('text') or a.get('think','')}")
    if do=='press': log.append(f"[캐물었다: {d['lines'][int(a['line'])-1]['text']}]")
    hear(j['lines']); hear(j.get('then') or [])
json.dump({'rec':rec,'log':log,'stats':st['duel']['stats'],'stage':st['duel']['stage']},open(S+f'duel/runs/solver{n}.json','w'),ensure_ascii=False,indent=1)
print(n,st['duel']['stage'],st['duel']['stats']); print('\n'.join(rec))
