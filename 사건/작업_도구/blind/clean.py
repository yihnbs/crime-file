"""배경 정보가 전혀 없는 독자. 빈 폴더, 도구 없음, 설정·기억 없음. 한 장씩만 준다."""
import sys, json, subprocess, tempfile, re, os, importlib
ver, rid, case = sys.argv[1:4]
d = importlib.import_module('segs_'+ver).CASES[case]
SYS = ('너는 추리게임 줄거리를 처음 읽는 독자다. 정답은 모른다. 한 장씩 받아 읽고, 장마다 누가 범인 같은지 점수를 매긴다. '
 '추리소설 독자답게 날카롭게 읽되 그 장까지 나온 사실과 증거의 무게로만 판단한다. "작가라면 이 사람을 범인으로 했겠지" 같은 장르 감으로 찍지 않는다. '
 '앞 장에 매긴 점수는 고치지 않는다. 답은 JSON 하나만 쓴다.')
tmp = tempfile.mkdtemp(); env = {k:v for k,v in os.environ.items() if not k.startswith(('CLAUDE','ANTHROPIC'))}
def ask(p):
    r = subprocess.run(['claude','-p','--model','opus','--safe-mode','--tools','','--no-session-persistence','--system-prompt',SYS,'--output-format','json'],input=p,capture_output=True,text=True,cwd=tmp,env=env,timeout=280)
    try:
        j = json.loads(r.stdout); j = j if isinstance(j, dict) else [x for x in j if x.get('type')=='result'][-1]
        assert not j.get('is_error'); return j['result']
    except Exception: sys.exit('실패: '+(r.stdout+r.stderr)[:400])
if rid == 'probe':
    print(ask('시험이 아니다. 지금 받은 정보에 게임, 사건, 사용자 이름, 등장인물에 관한 것이 하나라도 있으면 전부 적고, 없으면 "없음"이라고만 써라.')); sys.exit()
hist, out = d['intro']+'\n', []
n = len(d['segs'])
for i, s in enumerate(d['segs'], 1):
    hist += f'\n=== {s}\n'
    form = '{"scores": {'+', '.join(f'"{w}": 0~100' for w in d['who'])+'}, "top": "제일 의심되는 한 사람", "why": "한두 문장", "note": "놀란 점이나 걸리는 점 한 문장"'
    if i == n: form += ', "verdict": "억지다 | 그래서 그랬구나 | 그저 그렇다 중 하나", "reread": "앞 장에서 다르게 읽혔다가 뜻이 바뀐 것, 그리고 억지스럽거나 구멍인 곳"'
    a = ask(hist+f'\n(전체 {n}장 중 {i}장까지 읽었다.) 점수의 뜻: {d["ask"]}. 아래 모양의 JSON 으로만 답하라.\n'+form+'}')
    o = json.loads(re.search(r'\{.*\}', a, re.S).group()); o.update(case=case, seg=i); out.append(o)
    hist += f'\n[{i}장에서 네가 매긴 점수] '+json.dumps(o['scores'],ensure_ascii=False)+' / '+o['why']+'\n'
json.dump({'shown':n,'scores':out}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),f'state_{ver}{"i" if case=="상장 전야" else "w"}_{rid}.json'),'w'), ensure_ascii=False, indent=1)
for o in out: print(case[:2], rid, o['seg'], o['scores'], '→', o['top'])
