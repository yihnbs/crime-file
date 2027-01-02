# 「수상한 마을」 제목 도트 시안. 글자를 획으로 직접 찍는다. 한 칸 = 2px (640x360 기준)
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
h=lambda s:tuple(int(s[i:i+2],16) for i in (1,3,5))
# 글자: [획], 획 = ('l', 굵기, 점들) 또는 ('o', 굵기, cx, cy, rx, ry). 칸 24 x 32
G={'수':[('l',4,(12,1),(12,5),(3,15)),('l',4,(12,5),(21,15)),('l',4,(0,20),(24,20)),('l',4,(12,20),(12,31))],
'상':[('l',4,(8,1),(8,5),(1,15)),('l',4,(8,5),(14,15)),('l',4,(19,0),(19,17)),('l',4,(19,8),(25,8)),('o',4,12,25,9,6)],
'한':[('l',3,(5,1),(11,1)),('l',3,(0,6),(16,6)),('o',3,8,13,6,4.5),('l',4,(20,0),(20,20)),('l',4,(20,10),(25,10)),('l',4,(4,22),(4,30),(22,30))],
'마':[('l',4,(2,6),(13,6),(13,24),(2,24),(2,6)),('l',4,(20,0),(20,32)),('l',4,(20,14),(26,14))],
'을':[('o',4,12,5.5,8,5.5),('l',4,(0,15),(24,15)),('l',3,(3,20),(20,20),(20,25),(3,25),(3,30.5),(21,30.5))]}
ADV={'수':28,'상':30,'한':30,' ':9,'마':31,'을':26}
PAD=6; W=sum(ADV[c] for c in '수상한 마을')+PAD*2; H=32+PAD*2+4
def raster(wob=0):
    a=np.zeros((H,W),bool); ring=[]; x0=PAD; r=random.Random(4)
    for c in '수상한 마을':
        dy=r.choice([-1,0,1])*wob
        for s in G.get(c,[]):
            w=s[1]/2
            if s[0]=='o':
                _,_,cx,cy,rx,ry=s; ring.append((x0+cx,PAD+cy+dy,rx-w,ry-w))
                for y in range(H):
                    for x in range(W):
                        u,v=x+.5-x0-cx,y+.5-PAD-cy-dy
                        if (abs(u)/(rx+w))**2.5+(abs(v)/(ry+w))**2.5<=1 and (abs(u)/(rx-w))**2.5+(abs(v)/(ry-w))**2.5>1: a[y,x]=1
            else:
                P=s[2:]
                for (ax,ay),(bx,by) in zip(P,P[1:]):
                    L=math.hypot(bx-ax,by-ay); ux,uy=(bx-ax)/L,(by-ay)/L; flat=ax==bx or ay==by; e=w if len(P)>2 and flat else (w if flat else w*.4)
                    for y in range(H):
                        for x in range(W):
                            u,v=x+.5-x0-ax-.0,y+.5-PAD-ay-dy
                            t=u*ux+v*uy; n=abs(-u*uy+v*ux)
                            if -e*.6<=t<=L+e*.6 and n<=(w if flat else w*1.02): a[y,x]=1
        x0+=ADV[c]
    return a,ring
def grow(a,n=1,sq=True):
    for _ in range(n):
        b=a.copy(); b[1:]|=a[:-1]; b[:-1]|=a[1:]; b[:,1:]|=a[:,:-1]; b[:,:-1]|=a[:,1:]
        if sq: b[1:,1:]|=a[:-1,:-1]; b[1:,:-1]|=a[:-1,1:]; b[:-1,1:]|=a[1:,:-1]; b[:-1,:-1]|=a[1:,1:]
        a=b
    return a
def sh(a,dx,dy): b=np.zeros_like(a); b[max(0,dy):,max(0,dx):]=a[:H-dy,:W-dx]; return b
def canvas(): return np.zeros((H,W,4),np.uint8)
def put(c,m,col): c[m]=(*h(col),255)
def below(a,n): return a&~sh(np.roll(a,-n,0)&a,0,0)        # 아래쪽 n칸
def dusk(off=False):        # 1: 노을이 물든 글씨
    a,ring=raster(); c=canvas(); deep=a.copy()
    for k in range(1,4): deep|=sh(a,0,k)
    put(c,grow(deep),'#12081c'); put(c,deep,'#5e1f45'); put(c,sh(a,0,1)&deep,'#8a2f4c')
    R=['#fff4d2','#ffe3a0','#ffc96f','#ffa653','#f47e4c','#dc5a4e']; B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16
    for y in range(H):
        for x in range(W):
            if a[y,x]: v=max(0,(y-PAD-3)/32*5.6); i=int(v); c[y,x]=(*h(R[min(5,i+(v-i>B[y%4,x%4]))]),255)
    top=a&~sh(a,0,1); put(c,top,'#fffdf0')
    if off:
        c[a]=(c[a]*np.array([.62,.55,.66,1])).astype(np.uint8)
        for cx,cy,rx,ry in ring:
            for o in(-3,2): X,Y=int(cx+o),int(cy-1); c[Y:Y+2,X:X+1]=(*h('#fffdf0'),255)
    return c
def eyes(off=False):        # 2: 동그라미마다 안에서 누가 본다
    a,ring=raster(); c=canvas(); deep=a|sh(a,1,1)|sh(a,2,2); hole=np.zeros_like(a)
    for cx,cy,rx,ry in ring:
        for y in range(H):
            for x in range(W):
                if ((x+.5-cx)/(rx+.6))**2+((y+.5-cy)/(ry+.6))**2<=1.15 and not a[y,x]: hole[y,x]=1
    put(c,grow(deep),'#12081c'); put(c,deep,'#4a1c48'); put(c,a,'#f3e3c4'); put(c,a&~np.roll(a,-1,0),'#c9977f'); put(c,a&~sh(a,0,1),'#fffaf0')
    put(c,hole,'#0b0512' if off else '#ffb84d')
    if not off: put(c,hole&~sh(hole,0,2),'#ffdf8a')
    for cx,cy,rx,ry in ring:
        if not off: continue
        for o in(-3,2): X,Y=int(cx+o),int(cy-1); c[Y:Y+2,X:X+1]=(*h('#fffdf0' if off else '#2a1020'),255)
    return c
def wood():        # 3: 판자를 잘라 못 박은 글씨
    a,_=raster(1); c=canvas(); deep=a|sh(a,0,1)|sh(a,0,2); r=random.Random(9)
    put(c,grow(deep),'#12081c'); put(c,deep,'#4a2230'); put(c,a,'#b9774a')
    for y in range(H):
        x=0
        while x<W:
            n=r.randrange(3,12); k=r.random(); col='#9a5c3c' if k<.3 else '#cf9058' if k<.5 else None
            if col: 
                for q in range(x,min(W,x+n)):
                    if a[y,q]: c[y,q]=(*h(col),255)
            x+=n
    put(c,a&~sh(a,0,1),'#f2c582'); put(c,a&~np.roll(a,-1,0),'#7a4232')
    x0=PAD
    for ch in '수상한 마을':
        for s in G.get(ch,[]):
            if s[0]=='l' and len(s)==4:
                for (x,y),d in((s[2],1),(s[3],-1)):
                    X,Y=int(x0+x),int(PAD+y)
                    if 0<Y<H-1 and a[Y,X]: c[Y,X]=(*h('#2a1420'),255)
        x0+=ADV[ch]
    return c
def img(c): return Image.fromarray(c,'RGBA').resize((W*2,H*2),0)
