"""표에 적을 숫자를 한 번에 낸다: 저장 방식 비교, 정해 두지 않은 말, 오빠가 기억하는 말."""
import time; T=time.time()
from test5 import *; from rumors import SEED; from app.memory import Memory
def score(rank):
    out=[]
    for S in (Y.TUNE,Y.HOLD):
        a=b=0
        for k,qs in S.items():
            for q in qs:
                ok={fam(k)}|{fam(x) for x in Y.ALT.get(q,set())}; p=[i for i,x in enumerate(dict.fromkeys(rank(q))) if x in ok]; a+=bool(p and p[0]==0); b+=bool(p and p[0]<3)
        out.append(f"{a}/70 {b}/70")
    return "조정용 "+out[0]+" | 채점용 "+out[1]
class C: pass
def now(i):
    c=C(); c.docs=[{"id":"d","title":"t","body":"b","type":"x"}]
    c.characters={"chief":{"memories":[{"text":t,"importance":x,"belief_align":b} for t,x,b in SEED]}}
    m=Memory(c,e); back={}
    for k in R: m.remember("chief","s",R[k][i],importance=4); back[R[k][i]]=fam(k)
    r=score(lambda q:[back.get(x["text"],"-"+x["text"]) for x in m.recall("chief",q,"s",.35,k=4)]); m.client.delete_collection("mem_chief"); return r
for i,n in enumerate(("혜숙이 옮긴 말","탁 형사가 옮긴 말","이장 방송 문장")): print("지금 있는 recall 그대로,",n+"만 저장:",now(i))
print("새 방식:",score(lambda q:[r[1] for r in F([norm(q)])[0][0]]))
FREE={"언니는 해바라기를 제일 좋아했어요":["언니가 좋아하던 꽃이 있어요","해바라기 보면 언니 생각나요","꽃 좋아하는 사람이에요"],
"저는 버섯을 못 먹어요":["버섯은 빼 주세요","이거 버섯 들어갔어요?","못 먹는 음식이 있어요"],
"어릴 때 부모님이 돌아가셨어요":["저는 부모님이 안 계세요","오빠가 절 키웠어요","가족은 둘뿐이에요"],
"저 사실 어두운 걸 무서워해요":["밤에 불 켜 놓고 자도 돼요?","깜깜하면 무서워요","혼자 자는 게 겁나요"],
"언니가 만든 계란말이가 먹고 싶어요":["계란말이 좋아해요","언니는 요리를 잘했어요","언니 반찬이 그리워요"],
"저 회사 그만두고 왔어요":["요즘 일 안 해요","회사는 관뒀어요","출근 안 해도 돼요"],
"언니는 왼손잡이예요":["왼손으로 글씨 써요","언니는 왼손을 써요","왼손 쓰는 사람 봤어요?"],
"마을에 개가 한 마리도 없네요":["개 짖는 소리가 안 나요","강아지는 안 키우세요?","왜 개를 안 길러요?"],
"언니는 노래를 흥얼거리는 버릇이 있어요":["어디서 콧노래가 들려요","언니가 부르던 노래예요","누가 노래하는 소리가 났어요"],
"저 다음 달에 시험이 있어요":["공부해야 돼요","시험 준비 중이에요","시험이 얼마 안 남았어요"]}
G=Find({k:[norm(k)] for k in FREE},[norm(c) for c in CHAT],e=e); a=b=g=w=n=0
for k,qs in FREE.items():
    for q,(row,c) in zip(qs,G([norm(q) for q in qs])):
        p=[r[1] for r in row].index(k); a+=p==0; b+=p<3; n+=1; h=row[0][0]>=TH and (row[0][2]>=c+MG or row[0][3]>=LX); g+=h and p==0; w+=h and p>0
f=[q for q,(row,c) in zip(Y.NONE_T+Y.NONE_H,G([norm(q) for q in Y.NONE_T+Y.NONE_H])) if row[0][0]>=TH and (row[0][2]>=c+MG or row[0][3]>=LX)]
print(f"정해 두지 않은 말 10개, 처음 한 말만 저장: 1등 {a}/{n} 3등안 {b}/{n} | 기준 켬 맞음 {g} 틀림 {w} 안 걸림 {n-g-w} | 상관없는 말 {len(f)}/50 {f}")
print("전체",round(time.time()-T,1),"초")
