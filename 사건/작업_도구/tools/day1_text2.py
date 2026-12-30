"""게임을 실제로 돌려서(가짜 AI) 1일차에 플레이어가 볼 수 있는 글을 전부 뽑는다. 만든이 메모·id·거짓말 표시는 뺀다.
사용: python3 day1_text.py <backend_dir> <out_dir>
  1_낮.md : 오프닝 ~ 낮 수사 (행동력 제한 없이 전부 본 경우)
  2_밤.md : 부검 전화 ~ 밤 심문"""
import os, sys, tempfile
sys.dont_write_bytecode = True
os.environ['LLM_MODE'] = 'mock'; os.environ.pop('ANTHROPIC_API_KEY', None)
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from fastapi.testclient import TestClient
from app import rules
from app.content import CONTENT_DIR, load_content
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store

out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
c = load_content(); tmp = tempfile.mkdtemp()
store = Store(Path(tmp) / 'g.db')
api = TestClient(create_app(content=c, store=store, memory=Memory(c, FakeEmbedder()), llm=MockLLM()))
post = lambda p, **b: api.post('/api/' + p, json=b)
sid = post('new').json()['sid']

def cheat(**kw):
    s = store.load(sid)
    for k, v in kw.items(): setattr(s, k, v)
    s.phase = kw.get('phase', s.phase); store.save(s)
def state(): return store.load(sid)

L = []
josa = lambda w: w + ('을' if (ord(w[-1]) - 0xAC00) % 28 else '를')
def h(t): L.extend(['', f'## {t}', ''])
def say(who, text): L.append(f'**{who}**: {text}' if who else f'*{text}*')
def scene(name):
    for l in api.get(f'/api/scene/{name}').json()['lines']: say(l.get('who', ''), l['text'])
def clue(cl):
    if cl: L.append(f'> 수첩에 증거: **{cl["name"]}** — {cl["text"]}')

seen_t = set()
def testimonies():
    for t in state().testimonies:
        if t.id not in seen_t:
            seen_t.add(t.id)
            who = (c.characters.get(t.npc) or c.extras.get(t.npc))['name']
            L.append(f'> 수첩에 증언: {who} "{t.text}"')

def look(place):
    from_js = {'office': '12층', 'lobby': '1층 로비', 'gukbap': '국밥집'}
    h(f'{from_js[place]} — 둘러보기')
    for oid, o in c.objects.items():
        if o['place'] != place: continue
        cheat(ap=6)
        s = state(); s.flags['autopsy_done'] = True; s.phase = 'day'; store.save(s)
        r = post('investigate', sid=sid, object=oid).json()
        L.append(f'**[{r["name"]}]** {r["text"]}'); clue(r['clue'])

topics_done = {}
def extra(npc):
    x = c.extras[npc]; first = npc not in topics_done
    if first:
        h(f'{x["name"]} ({x["role"]})')
        for l in post('extra', sid=sid, npc=npc).json()['lines']: say(x['name'], l)
    done = topics_done.setdefault(npc, set())
    while True:
        s = store.load(sid)
        from app import extras
        todo = [t for t in extras.topics(c, s, npc) if t['id'] not in done]
        if not todo: break
        for t in todo:
            done.add(t['id'])
            say('나', f'({t["label"]}에 대해 묻는다)')
            for l in post('extra', sid=sid, npc=npc, topic=t['id']).json()['lines']: say(x['name'], l)
            testimonies()
    return x

def extra_present(npc):
    x = c.extras[npc]
    lies = [None] + [l['id'] for l in x.get('lies', [])]
    default = x['present']['default']
    for cid in list(state().clues):
        for lie in lies:
            r = post('extra', sid=sid, npc=npc, present={'clue': cid, 'lie_id': lie}).json()
            if r['lines'] == default: continue
            key = (npc, tuple(r['lines']))
            if key in seen_t: continue
            seen_t.add(key)
            say('나', f'({josa(c.clues[cid]["name"])} 보여 준다)')
            for l in r['lines']: say(x['name'], l)
            testimonies()

def topics_now(npc):
    s = state(); return [x for x in c.characters[npc]['topics'] if not x.get('unlock') or s.flags.get(x['unlock'])]

def ask(npc, topic, room):
    s = state(); s.ap = 6; s.talk_session = None; s.phase = 'evening' if room else 'day'; s.flags['autopsy_done'] = True
    if room: s.interro = {'npc': npc, 'left': 5}
    store.save(s)
    return post('talk', sid=sid, npc=npc, choice=topic, **({'room': room} if room else {})).json()

heard = set()
def suspect(npc, room=None, only=None):
    ch = c.characters[npc]
    if not only:
        h(f'{ch["name"]} ({ch["role"]})' + (' — 심문실' if room else ''))
        say(ch['name'], ch['scripted']['night' if room else 'greeting'])
    s = state(); s.npc[npc].trust = 90; store.save(s)           # 친해졌을 때 해 주는 말까지 본다
    for t in topics_now(npc):
        if only and t['id'] != only: continue
        first = True
        for _ in range(6):
            told = set(state().npc[npc].revealed)
            left = [f for f in rules.allowed_facts(c, state(), npc) if f.get('topic') == t['id'] and f['id'] not in told]
            if not first and not left: break
            r = ask(npc, t['id'], room)
            say('나', f'({t["label"]}에 대해 {"묻는다" if first else "더 묻는다"})'); say(ch['name'], r['line']); testimonies(); first = False

def break_lies(npc, room=None):
    ch = c.characters[npc]
    for _ in range(4):
        s = state(); hit = False
        for lie in ch['lies']:
            if lie['id'] in s.npc[npc].contradicted or not any(t.lie_id == lie['id'] for t in s.testimonies): continue
            for cid in lie['contradicted_by']:
                if cid not in s.clues: continue
                s.ap = 6
                if room: s.interro = {'npc': npc, 'left': 5}
                store.save(s)
                r = post('talk', sid=sid, npc=npc, present={'clue': cid, 'lie_id': lie['id']}, **({'room': room} if room else {})).json()
                say('나', f'(「{lie["statement"].split(".")[0]}」라는 말에 {josa(c.clues[cid]["name"])} 들이민다)'); say(ch['name'], r['line']); testimonies()
                hit = True; break
            if hit: break
        if not hit: return

print('content:', CONTENT_DIR)
L.append('# 상장 전야 — 첫날 낮'); h('목요일 밤 11시 40분. 전화'); scene('opening')
h('금요일 아침'); scene('arrival')
look('office')
for n in c.characters: suspect(n)
look('lobby'); look('gukbap')
for n in c.extras: extra(n)
h('노트북 — 검색으로 볼 수 있는 문서')
queue, got = [d['id'] for d in c.docs if not d.get('deep')], set()
while queue:
    i = queue.pop(0)
    if i in got: continue
    got.add(i); r = post('open_doc', sid=sid, doc=i).json(); d = r['doc']
    if d.get('locked'):
        L.append(f'**🔒 {d["title"]}** ({d["date"]}) — 영장이 있어야 볼 수 있다' if d['unlock'] == 'warrant' else f'**🔒 {d["title"]}** ({d["date"]}) — 볼 수 없다')
        if d['unlock'] == 'warrant':
            cheat(ap=6); post('warrant', sid=sid, doc=i); r = post('open_doc', sid=sid, doc=i).json(); d = r['doc']
            L.append('(행동력 1을 써서 영장을 받았다)')
    if not d.get('locked'):
        L.append(f'**{d["title"]}** ({d["date"]})\n\n' + '\n'.join('    ' + x for x in d['body'].split('\n')))
    clue(r['clue']); queue += [x['id'] for x in r['related']]
for n in c.extras: h(f'{c.extras[n]["name"]}에게 증거 보여 주기'); extra_present(n); extra(n)
h('백수아에게 다시 — 서랍 얘기'); break_lies('sua'); suspect('sua', only='drawer')
h('강태오에게 다시 — 집에 있었다는 말'); break_lies('boss')
(out / '1_첫날_낮.md').write_text('\n\n'.join(L) + '\n', encoding='utf-8')

L.clear(); L.append('# 상장 전야 — 첫날 저녁과 밤')
h('저녁. 전화'); scene('autopsy')
before = set(state().clues); s = state(); rules.autopsy_report(s); store.save(s)
for cid in state().clues:
    if cid not in before: clue(c.clues[cid])
L += ['', '(밤에는 한 사람만 부를 수 있다. 여기에는 세 사람을 각각 불렀을 때를 모두 적었다)']
for n in ('sua', 'boss', 'sunja'):
    suspect(n, 'interrogation'); break_lies(n, 'interrogation')
    if n == 'boss': say('나', '(어젯밤 행적에 대해 다시 묻는다)'); say(c.characters[n]['name'], ask(n, 'last_night', 'interrogation')['line'])
(out / '2_첫날_저녁과_밤.md').write_text('\n\n'.join(L) + '\n', encoding='utf-8')
for f in ('1_첫날_낮.md', '2_첫날_저녁과_밤.md'): print(f, len((out / f).read_text(encoding='utf-8')), '자')
