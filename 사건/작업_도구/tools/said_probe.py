import json,sys,urllib.request as r
def post(p,b=None):
    q=r.Request('http://localhost:8866'+p,data=json.dumps(b or {}).encode(),headers={'content-type':'application/json'}); return json.load(r.urlopen(q))
def fresh():
    m=post('/api/new'); sid=m['sid']; st=m['state']
    for o in ('trophy','diary','clock','phone','sua_desk'): post('/api/investigate',{'sid':sid,'object':o})
    for n in ('sua','boss'):
        for _ in range(3):
            t=next((t for t in st['suspects'][n]['topics'] if not t.get('heard')),None)
            if t: st=post('/api/talk',{'sid':sid,'npc':n,'choice':t['id']})['state']
    return sid
sid=fresh()
for i,q in enumerate(['ㅁㄴㅇㄹ','ㅋㅋㅋ','asdf','가나다라','뷁뷁','!!!','123','으아아','퇴근','집','카페','인사']):
    if i%6==5: sid=fresh()
    x=post('/api/search',{'sid':sid,'query':q}); print(q,'문서',len(x['results']),'들은말',[s['text'][:14] for s in x['said']],'무료',x['free'],x['state']['searches_left'])
