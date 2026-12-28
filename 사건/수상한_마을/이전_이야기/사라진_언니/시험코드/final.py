"""설계.md 9장의 숫자. says.py(얼려 둔 말) + 뒤늦게 더한 'look' 소문의 말."""
import time; T=time.time()
from engine import *; from rumors import R,CHAT; import says as Y; from norm import norm
from fastembed import TextEmbedding
TH,MG,LX=.4,.02,.6
e=FastEmbedder()
LOOK=("언니를 찾으러 왔어요","언니를 찾으러 온 아가씨래. 밥부터 먹여야지.",["사람을 찾는다","이 사람을 본 적이 있는가","언니를 찾으러 왔다","언니가 어디 있는지 묻는다","언니가 사라졌다","언니와 연락이 끊겼다","사진을 봐 달라"])
LT=["언니를 찾으러 왔어요","이 사람 보신 적 있어요?","사진 한 번만 봐 주세요","언니가 어디 있는지 아세요?","석 달째 연락이 안 돼요"]
LH=["사람을 찾고 있는데요","이 언니 본 적 없으세요?","언니가 실종됐어요","여기 온 여자 손님 없었어요?","저희 언니를 아세요?"]
MUST={"up":r"집|위|연기|굴뚝","man":r"남자|아저씨|모르는|낯선|수상|외지|누가","oppa":r"오빠|남편|가족|데리러|태우러","bus":r"집|버스|막차|첫차|서울|떠나|돌아|짐|가야|갈게"}
D={k:[norm(Y.ORIG[k]),R[k][0]]+R[k][3] for k in R}; D["oppa"]+=D.pop("pick"); D["look"]=[norm(LOOK[0]),LOOK[1]]+LOOK[2]
fam=lambda k:"oppa" if k=="pick" else k
F=Find(D,[norm(c) for c in CHAT],e=e)
def ask(qs):
    out=[]
    for q,(row,c) in zip(qs,F([norm(q) for q in qs])):
        row=[r for r in row if r[1] not in MUST or re.search(MUST[r[1]],q)]
        r=row[0]; out.append((r[1] if r[0]>=TH and (r[2]>=c+MG or r[3]>=LX) else None,row))
    return out
def rep(nm,S,N,show=False):
    a=b=g=w=z=n=0
    for k,qs in S.items():
        for q,(h,row) in zip(qs,ask(qs)):
            ok={fam(k)}|{fam(x) for x in Y.ALT.get(q,set())}; ids=[r[1] for r in row]; p=min([ids.index(x) for x in ok if x in ids] or [99]); n+=1; a+=p==0; b+=p<3
            g+=h in ok; w+=h is not None and h not in ok; z+=h is None
            if show and h not in ok: print("   ","안 걸림" if h is None else "딴 소문",k,q,[(r[1],round(float(r[0]),2)) for r in row[:3]])
    f=[(q,h) for q,(h,_) in zip(N,ask(N)) if h]
    print(f"{nm}: 1등 {a}/{n} 3등안 {b}/{n} | 기준 켬 맞음 {g} 딴 소문 {w} 안 걸림 {z} | 상관없는 말 걸림 {len(f)}/{len(N)} {f}")
if __name__=="__main__":
    rep("조정용",Y.TUNE|{"look":LT},Y.NONE_T); rep("채점용",Y.HOLD|{"look":LH},Y.NONE_H,True)
    print("소문마다 채점용 5개 중 3등 안:",{k:sum(any(r[1] in {fam(k)}|{fam(x) for x in Y.ALT.get(q,set())} for r in row[:3]) for q,(h,row) in zip(qs,ask(qs))) for k,qs in (Y.HOLD|{"look":LH}).items()})
    demo=["언니 머리끈을 찾았어요","방에서 뭘 찾았는데요","그 머리끈 말인데요","어제 잠을 잘 못 잤어요","오빠가 곧 온대요","오빠한테 전화하고 싶어요","저 위에 연기 나는 집은 누구네예요?","저수지에 가 볼까 해요","낯선 남자를 봤어요","버섯은 못 먹어요","언니를 찾으러 왔어요","이 사람 보신 적 있어요?","집에 갈래요","형사님 좀 이상하지 않아요?","빨랫줄에 애기 양말 있던데요","무덤은 누구 거예요?","맛있어요"]
    for q,(h,row) in zip(demo,ask(demo)): print("  ",q,"→",h,round(float(row[0][0]),2))
    print("전체",round(time.time()-T,1),"초"); t=time.time(); [ask(["언니 꿈을 꿨어요"]) for _ in range(20)]; print("말 하나",round((time.time()-t)*50,1),"ms")
