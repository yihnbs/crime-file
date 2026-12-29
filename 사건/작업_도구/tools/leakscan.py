"""1일차에 플레이어가 볼 수 있는 글과 AI에게 넘어가는 글에서 새는 말을 찾는다.
사용: python3 leakscan.py <backend_dir>
판정은 사람이 한다. 여기서는 '어디에 있는지'만 보여 준다."""
import json, re, sys
from pathlib import Path
C = Path(sys.argv[1]) / 'content'
J = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in C.glob('*.json')}

# (이름, 정규식) — v3에서 2일차 이후에야 나와야 하는 것
RULES = [
  ('손 씻기', r'손을 (한참|10분|십 분)|물소리가 10분|물비누|종이 타월'),
  ('됐다/시계 보기', r"'됐다'|몇 시냐고|폰 시계"),
  ('도망치듯 퇴근', r'뛰다시피|장갑까지|얼굴을 반쯤'),
  ('갑작스런 회식', r'회식 제일 싫어|갑자기 국밥|혼자 쏘더|웬일이세요'),
  ('결재자가 수아', r'대리님 이름으로|승인자가 모두|대리 결재로 일괄|시키는 대로 결재|결재판|네 결재|내 이름으로 올라'),
  ('목소리 합성', r'음성 생성|음성 신호|녹음 파일 백업|회의 녹음|발언 모음|목소리를 AI|복제|변작|인터넷전화|예약 (전화|발신)|생성형 AI'),
  ('여자 목소리', r'여자 목소리|제 이름으로 다 해놓고|젊은 목소리'),
  ('옛 시각', r'21:50|21시 50분|9시 50분|21:48|21시 48분'),
  ('살인 사실', r'때려 죽|내리쳤|트로피로 이사'),
  ('떠보기/알리바이 내밀기', r'영수증을 (갖고|일부러)|뭐 나온 거|떠보|떠본다|알리바이 증명|슬며시 돌리'),
  ('수아 이름이 붙은 화제·문서', r'^백수아( 대리)?$|\(백수아\)|: 백수아$'),
]

def strings(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from strings(v, f'{path}.{k}' if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            tag = v.get('id', i) if isinstance(v, dict) else i
            yield from strings(v, f'{path}[{tag}]')
    elif isinstance(o, str): yield path, o

total = 0
for name, rx in RULES:
    hits = [(f, p, s) for f, d in J.items() for p, s in strings(d) if re.search(rx, s) and not p.endswith(('.q',))]
    total += len(hits)
    print(f'\n■ {name}: {len(hits)}곳')
    for f, p, s in hits:
        m = re.search(rx, s); a = max(0, m.start() - 22); print(f'   {f}.json {p} … {s[a:m.end() + 22]!r}')
print(f'\n합계 {total}곳')

# 문서 링크가 끊기면 '관련 문서'에서 서버가 죽는다
ids = {d['id'] for d in J['docs']}
bad = [(d['id'], l) for d in J['docs'] for l in d.get('links', []) if l not in ids]
print('끊긴 문서 링크:', bad or '없음')
body = ' '.join(d['title'] + ' ' + d['body'] for d in J['docs'])
print('글에 안 나오는 용어집 낱말:', [g['term'] for g in J['glossary'] if g['term'] not in body] or '없음')
