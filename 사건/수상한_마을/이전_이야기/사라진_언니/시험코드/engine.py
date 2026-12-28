import sys; sys.dont_write_bytecode=True
sys.path.insert(0,"/Users/yubin/whiteout/game/backend")
import re, numpy as np
from app.memory import FastEmbedder
def grams(t):
    out=set()
    for w in re.sub(r"[^\w\s]"," ",t).split(): out|={w[i:i+2] for i in range(len(w)-1)} or {w}
    return out
class Find:
    """docs: {id:[문장들]}. 문장마다 벡터 하나, 소문마다 제일 가까운 것."""
    def __init__(s,docs,CHAT,hub=.5,lex=.2,e=None):
        s.e=e or FastEmbedder(); s.ids=list(docs); s.h,s.l=hub,lex
        fl=[(i,d) for i in s.ids for d in docs[i]]
        s.own=np.array([i for i,_ in fl]); s.V=s.emb([d for _,d in fl]); s.C=s.emb(CHAT)
        s.hub=(s.V@s.C.T).mean(1); s.g={i:grams(" ".join(docs[i])) for i in s.ids}
    def emb(s,t):
        v=np.array(s.e.embed(list(t))); return v/np.linalg.norm(v,axis=1,keepdims=True)
    def lexi(s,q,i):
        g=[x for x in grams(q) if len(x)>1]; return sum(x in s.g[i] for x in g)/max(1,len(g))
    def __call__(s,qs,only=None):
        q=s.emb(qs); S=q@s.V.T; chat=(q@s.C.T).max(1); out=[]
        for n,x in enumerate(qs):
            row=[]
            for i in (only or s.ids):
                m=s.own==i; raw=S[n][m].max(); L=s.lexi(x,i)
                row.append(((1-s.l)*(S[n]-s.h*s.hub)[m].max()+s.l*L,i,raw,L))
            row.sort(key=lambda r:-r[0]); out.append((row,chat[n]))
        return out
