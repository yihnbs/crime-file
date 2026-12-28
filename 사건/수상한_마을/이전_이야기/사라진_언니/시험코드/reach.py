"""설계.md 의 때·행동력·소문·반찬 규칙을 그대로 옮겨 갈 수 있는 상태를 모두 훑는다."""
from collections import deque
from itertools import product
import time; T=time.time()
# 때: (이름, 행동력, 낮인가)
SLOT=[("금 오후",2,1),("금 밤",1,0),("토 오전",2,1),("토 오후",2,1),("토 밤",1,0),("일 오전",2,1),("일 오후",1,1)]
W=("hs","tak","jang")            # 혜숙, 탁 형사, 이장
# 상태: (때, 남은 행동력, 반찬, 다음 밥때에 늘 반찬, 지금 자리 비운 사람, 다음 때 비울 사람, 단서, 오빠에게 한 말, 집에 간다 썼나)
def nxt(s):
    t,ap,d,pend,away,plan,cl,told,bus=s
    d=max(3,min(12,d+pend)); t+=1
    if t==len(SLOT): return ("dusk",d,away|plan,cl,told)   # 일요일 오후에 비운 자리는 해 질 녘까지 간다
    if t==1: plan=plan|{"tak"}                            # 금요일 저녁밥에 탁 형사가 "내일은 어디로 갑니까" 하고 묻는다
    ap=SLOT[t][1]
    if SLOT[t][2]: away,plan=plan,frozenset()
    else: away=frozenset()
    if not SLOT[t][2] and d>=7: ap=0                      # 신발을 빨아 놨다
    if SLOT[t][0].endswith("오전") and 9<=d<12: ap-=1       # 혜숙 씨와 같이 잤다
    if d>=12: ap=0; d=9                                   # 잔치
    if t==6: ap=max(ap,1)                                 # 부탁 한 번은 늘 남긴다
    return (t,ap,d,0,away,plan,cl,told,bus)
def acts(s):
    t,ap,d,pend,away,plan,cl,told,bus=s
    if ap==0: return [("다음 때",nxt(s))]
    o=[]; day=SLOT[t][2]
    def go(n,**k):
        v=dict(d=d,pend=pend,plan=plan,cl=cl,told=told,bus=bus); v.update(k)
        o.append((n,(t,ap-1,v["d"],v["pend"],away,v["plan"],v["cl"],v["told"],v["bus"])))
    if t==6: return [("부탁:"+w,(t,0,d,pend,away,plan,cl|{"ask_"+w},told,bus)) for w in ("eun",)+W]
    go("은찬과 말하기")
    if day:
        for w in W:
            if w in away: continue
            for add in (0,1,3): go(f"{w}에게 말",pend=pend+add)
            go(f"{w}에게 갈 곳",plan=plan|{w})
        go("낯선 남자",plan=frozenset(W),pend=pend+3) if any(w not in away for w in W) else None
        if not bus and any(w not in away for w in W): go("집에 간다",pend=pend-2,bus=1)
        if "tak" in away:
            go("신고서",cl=cl|{"forms"})
            for add in ((),("name",),("hair",),("up",),("name","hair"),("name","hair","up")): go("언덕",cl=cl|{"hill"},told=told|set(add))
        if "jang" in away: go("방송 공책",cl=cl|{"book"})
        if "hs" in away: go("배추 움",cl=cl|{"hole"})
        if len(away)<3: go("막힌 곳에 억지로",pend=pend+1)
    elif d>=5: go("밤에 나감",d=min(12,d+1))
    o.append(("쉰다",nxt(s)))
    return o
def finals(s):
    """해 질 녘부터 결말까지. 닿을 수 있는 결말과, 가장 짧은 굽이 수를 돌려준다."""
    _,d,away,cl,told=s; E=set(); worst=0; low=99
    ask=next(c for c in cl if c.startswith("ask_"))
    for name,hair in product({1} if "name" in told else {0,1},{1} if "hair" in told else {0,1}):   # 해 질 녘 통화에서 새로 말할 수도 있다
        for run in ("윗집","딴 곳"):
            if ask!="ask_eun" and run=="딴 곳": E.add("C"); continue
            n=7-2*name-(ask!="ask_eun")-("tak" not in away); low=min(low,n); best=99
            F=("hong","jang","tak","hs","bus")
            for pick in product((0,1),repeat=5):
                if sum(pick)>n: continue
                g=dict(zip(F,pick)); 
                for say in ("없다","머리끈 내밀며 없다","떠났다","실토"):
                    q=0
                    if hair and say=="없다": q+=1
                    if say=="실토": q+=3
                    if "up" in told and not g["bus"]: q+=2
                    q+=not g["hs"]; q-=g["tak"]
                    for frost,cab in product(("저수지","윗집","아랫길"),repeat=2):
                        if not g["jang"] and (frost,cab)!=("아랫길","윗집"): continue      # 털어놓지 않으면 이장이 직접 방송한다
                        if cab=="아랫길" and not(g["hong"] and g["jang"]): continue
                        if q>=3: E.add("B"); continue
                        r={("저수지","아랫길"):"A",("저수지","윗집"):"C",("아랫길","윗집"):"C",("아랫길","저수지"):"C"}.get((frost,cab),"B"); E.add(r)
                        if r=="A": best=min(best,sum(pick))
            worst=max(worst,best)
    return E,worst,low
s0=(0,2,3,0,frozenset(),frozenset(),frozenset(),frozenset(),0)
seen={s0}; q=deque([s0]); N={}
while q:
    s=q.popleft()
    if s[0]=="dusk": continue
    N[s]=[x for _,x in acts(s)]
    for x in N[s]:
        if x not in seen: seen.add(x); q.append(x)
R={s:(finals(s)[0] if s[0]=="dusk" else set()) for s in seen}
order=sorted(seen,key=lambda s:(9,0) if s[0]=="dusk" else (s[0],-s[1]),reverse=True); ch=True
while ch:
    ch=False
    for s in order:
        if s in N:
            r=R[s].union(*[R[x] for x in N[s]])
            if r!=R[s]: R[s]=r; ch=True
dusk=[s for s in seen if s[0]=="dusk"]; sun=[s for s in seen if s[0]==5]
print("상태",len(seen),"| 처음에서 닿는 결말",sorted(R[s0]),"| 결말에 못 닿는 상태",sum(not r for r in R.values()))
print("일요일 오전 상태",len(sun),"중 A에 못 닿는 것",sum("A" not in R[s] for s in sun),"| 해 질 녘 상태",len(dusk),"중 A에 못 닿는 것",sum("A" not in finals(s)[0] for s in dusk))
print("마지막 굽이 수: 가장 적을 때",min(finals(s)[2] for s in dusk),"| A에 꼭 필요한 굽이",max(finals(s)[1] for s in dusk),"(99면 못 닿는 갈래가 있다)")
big={"forms","book","hole","hill"}
print("큰 단서 넷을 한 판에 다 볼 수 있나",any(big<=s[3] for s in dusk),"| 하나도 못 보고 끝낼 수도 있나",any(not big&s[3] for s in dusk))
print("넷 다 보면서 반찬이 가장 적을 때",min(s[1] for s in dusk if big<=s[3]))
print("A에 닿는데 큰 단서가 하나도 없는 상태",sum("A" in finals(s)[0] and not big&s[3] for s in dusk))
print(round(time.time()-T,1),"초")
