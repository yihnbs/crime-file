# 수상한 마을 첫 화면 시안. 640x360. 해 진 마을 어귀, 떠나는 막차, 나를 보고 선 사람들
import numpy as np, random, math
from PIL import Image, ImageDraw
W,H=640,360; R=random.Random(7)
B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16
h=lambda s:tuple(int(s[i:i+2],16) for i in (1,3,5))
SKY=[h(c) for c in('#150f2b','#231640','#3a1d55','#5c2660','#8a3260','#b9465a','#e06a50','#f59a55','#ffc873')]
im=Image.new('RGB',(W,H)); px=im.load(); d=ImageDraw.Draw(im)
HZ=222
for y in range(HZ+20):
    for x in range(W):
        gl=math.exp(-((x-430)/210)**2)*.9
        v=(y/HZ)**1.35*(6.2+2.2*gl); i=int(v); px[x,y]=SKY[min(8,i+(v-i>B[y%4][x%4]))]
for _ in range(70):
    x,y=R.randrange(W),R.randrange(95); px[x,y]=R.choice([h('#8f7fb8'),h('#d9c8e6'),h('#5d4a86')])
# 구름 띠
for cy,cx,n,c in((120,500,9,'#a33d5e'),(133,350,8,'#c9525a'),(104,250,8,'#6b2a62'),(150,560,7,'#ea8152'),(147,170,7,'#a33d5e')):
    for k in range(n): w=R.randrange(24,90); x=cx+R.randrange(-70,70); yy=cy+R.randrange(-4,5); d.rectangle((x-w//2,yy,x+w//2,yy+1+(k%3==0)),fill=h(c))
# 해
d.ellipse((402,140,458,196),fill=h('#ffe3a0')); d.ellipse((406,144,454,192),fill=h('#fff2c8'))
for y in(160,167): d.rectangle((400,y,460,y+1),fill=h('#f0804f'))
def ridge(base,amp,col,lit,seed,step=1,trees=False):
    r=random.Random(seed); ph=[(r.uniform(.004,.03),r.uniform(0,6),r.uniform(.3,1)) for _ in range(5)]; top=[]
    for x in range(W):
        y=base-amp*sum(a*math.sin(f*x+p) for f,p,a in ph)/2.2; top.append(int(y))
    for x in range(W):
        t=top[x]
        d.line((x,t,x,H),fill=h(col))
        if lit and top[max(0,x-2)]>t or lit and x%5==0: px[x,t]=h(lit)
    if trees:
        x=0
        while x<W:
            t=top[min(W-1,x)]; n=r.randrange(7,19)
            for k in range(n): w=int(k*.32)+(k%3==2); d.line((x-w,t-n+k+3,x+w,t-n+k+3),fill=h(col))
            x+=r.randrange(4,10)
    return top
ridge(176,26,'#6f2c60','#b9465a',3); ridge(197,20,'#4c2153','#7d3160',11); ridge(214,11,'#331845','#562653',5,trees=True)
# 논밭과 땅
d.rectangle((0,226,W,H),fill=h('#2a1538'))
for k in range(7):
    y=229+k*k+k*3; c=('#3d1c42','#341a3f')[k%2]
    d.polygon([(0,y),(W,y-3+k),(W,y+6+k*2),(0,y+4+k*2)],fill=h(c)); 
    for x in range(0,W,3+k//2):
        if R.random()<.5: d.line((x,y-1-k//2,x,y),fill=h(R.choice(['#6b2f4c','#8a4050','#4c2346'])))
WIN=[]
def house(x,y,w,s=1,lit=(1,),col='#3a1d40'):
    bh=int(22*s); rh=int(17*s); o=int(9*s)
    d.rectangle((x,y-bh,x+w,y),fill=h(col)); d.rectangle((x,y-4,x+w,y),fill=h('#261233'))
    # 기와: 줄마다 한 칸씩 넓어지고, 처마 끝이 들린다
    for k in range(rh):
        e=int(o+ (w*.13)*(1-k/rh)**1.5*-1); l=x-e+0; r=x+w+e; f=k/rh
        l=int(x+w*.13*(1-f)**1.4-o*f); r=int(x+w-w*.13*(1-f)**1.4+o*f)
        d.line((l,y-bh-rh+k,r,y-bh-rh+k),fill=h('#2b1738' if k%4 else '#4a2650'))
        for t in range(l+(k//4%2)*3,r,6): px[min(W-1,max(0,t)),y-bh-rh+k]=h('#1c0f2a')
    d.line((x+int(w*.13),y-bh-rh-1,x+w-int(w*.13),y-bh-rh-1),fill=h('#8a4058')); d.rectangle((x+int(w*.13)-2,y-bh-rh-3,x+int(w*.13)+1,y-bh-rh),fill=h('#4a2650')); d.rectangle((x+w-int(w*.13)-1,y-bh-rh-3,x+w-int(w*.13)+2,y-bh-rh),fill=h('#4a2650'))
    d.line((x-o,y-bh,x+w+o,y-bh),fill=h('#170b22')); d.point([(x-o-1,y-bh-1),(x+w+o+1,y-bh-1)],fill=h('#4a2650'))
    n=max(2,w//22); g=w//n
    for i in range(n):
        wx=x+i*g+g//2-int(5*s); ww=int(10*s); wy=y-bh+int(5*s); hh=int(10*s)
        if i in lit:
            d.rectangle((wx-1,wy-1,wx+ww+1,wy+hh+1),fill=h('#170b22')); d.rectangle((wx,wy,wx+ww,wy+hh),fill=h('#ffb84d')); d.rectangle((wx,wy,wx+ww,wy+hh//3),fill=h('#ffdf8a'))
            d.line((wx+ww//2,wy,wx+ww//2,wy+hh),fill=h('#8a4a2c')); d.line((wx,wy+hh//2,wx+ww,wy+hh//2),fill=h('#8a4a2c')); WIN.append((wx,wy,ww,hh))
            for q in range(4): d.line((wx-q,y+1+q,wx+ww+q,y+1+q),fill=h('#6b3344' if q<2 else '#4c2346'))
        else: d.rectangle((wx,wy,wx+ww,wy+hh),fill=h('#1c0f2a'))
def smoke(x,y):
    for k in range(34):
        xx=x+int(5*math.sin(k/6))+k//4
        for q in range(1+k//9):
            if (k+q)%2==0 and y-k>0: px[xx+q*2,y-k]=h('#7d4468')
for a in((238,232,44,.6,(0,)),(300,229,36,.5,(1,)),(350,233,42,.6,()),(520,231,46,.6,(1,)),(575,234,52,.7,(0,)),(178,238,58,.8,(1,))): house(*a)
smoke(262,207); house(20,258,112,1.35,(1,3)); smoke(104,206); house(508,262,112,1.35,(0,2))
# 길: 마을에서 내 발밑까지
for y in range(234,H):
    t=(y-234)/(H-234); c=372-44*math.sin(t*2.2)*(1-t)-t*18; w=7+t**1.5*190
    for x in range(int(c-w),int(c+w)):
        if 0<=x<W:
            v=.9+ (1-abs(x-c)/w)*1.5 - t*1.2; pal=[h('#3a1c3c'),h('#5a2c44'),h('#7d4048'),h('#a35a4c')]; i=int(max(0,v)); px[x,y]=pal[min(3,i+(v-i>B[y//1%4][x%4]))]
    for s in(-1,1):
        x=int(c+s*w)
        if R.random()<.75 and 0<=x<W: d.line((x,y-R.randrange(2,4+int(t*9)),x,y),fill=h(R.choice(['#2a1538','#4c2346','#8a4050'])))
# 전봇대와 전깃줄
def pole(x,y,t,w): 
    d.rectangle((x,t,x+w-1,y),fill=h('#1c0f2a')); d.line((x,t,x,y),fill=h('#5c2a4a'))
    for k in(6,13): d.rectangle((x-7-w*2,t+k,x+7+w*3,t+k+max(0,w-3)),fill=h('#1c0f2a')); [d.rectangle((x+o,t+k-3,x+o+1,t+k-1),fill=h('#8a5a78')) for o in(-6-w*2,-4,w+3,w*3+5)]
P=[(150,300,56,5),(478,272,112,4),(330,236,172,2)]
def wire(a,b,s):
    for k in range(0,int(abs(b[0]-a[0]))+1):
        t=k/max(1,abs(b[0]-a[0])); x=a[0]+(b[0]-a[0])*t; y=a[1]+(b[1]-a[1])*t+s*4*t*(1-t)
        if 0<=x<W and 0<=y<H: px[int(x),int(y)]=h('#1c0f2a')
for o,k in((-14,6),(14,6),(0,13)): wire((-30,40+k),(150+o,56+k),16); wire((150+o,56+k),(478+o,112+k),26); wire((478+o*.7,112+k),(670,90+k),14); wire((478+o*.7,112+k),(330+o*.4,172+k),9)
for p in P: pole(*p)
# 정류장 표지와 가로등
d.rectangle((560,196,563,318),fill=h('#170b22')); d.rectangle((546,196,563,198),fill=h('#170b22')); d.rectangle((540,198,552,201),fill=h('#170b22')); d.rectangle((541,202,551,203),fill=h('#fff2c8'))
for y in range(204,322):
    w=(y-204)*.34+6
    for x in range(int(546-w),int(546+w)):
        if 0<=x<W and B[y%4][x%4]<.26*(1-(y-204)/150): p=px[x,y]; px[x,y]=tuple(min(255,int(a+(b-a)*.38)) for a,b in zip(p,h('#ffcf7a')))
d.ellipse((498,312,594,328),fill=h('#8a4c48')); d.ellipse((512,315,580,325),fill=h('#b87452'))
d.rectangle((520,258,522,320),fill=h('#170b22')); d.ellipse((508,236,534,262),fill=h('#170b22')); d.ellipse((510,238,532,260),fill=h('#3f8f78')); d.rectangle((514,245,528,253),fill=h('#e9f2d8')); d.rectangle((516,247,520,249),fill=h('#2a5f58')); d.rectangle((522,247,526,249),fill=h('#2a5f58')); d.point([(517,254),(525,254)],fill=h('#e9f2d8'))
d.rectangle((510,266,532,286),fill=h('#170b22')); d.rectangle((511,267,531,285),fill=h('#d8c9a0')); [d.line((513,y,529-(y%3)*3,y),fill=h('#8a6a5a')) for y in range(270,284,3)]
# 사람들: 길을 막고 이쪽을 보는 그림자
EY=[]
def man(x,y,s,hat=0,stoop=0,cane=0,skirt=0,col='#1a0d27',rim='#d9704f'):
    q=lambda v:int(round(v*s)); hx=x+q(stoop*3)
    top=y-q(32)+q(stoop*4)
    sh=y-q(19)+q(stoop*3)
    d.polygon([(x-q(3),sh-q(1)),(x+q(3),sh-q(1)),(x+q(6),sh+q(2)),(x+q(5),y-q(8)),(x-q(5),y-q(8)),(x-q(6),sh+q(2))],fill=h(col))
    d.rectangle((hx-q(2),sh-q(3),hx+q(1),sh),fill=h(col))
    if skirt: d.polygon([(x-q(6),y-q(10)),(x+q(6),y-q(10)),(x+q(9),y),(x-q(9),y)],fill=h(col))
    else: d.rectangle((x-q(5),y-q(9),x-q(1),y),fill=h(col)); d.rectangle((x+q(1),y-q(9),x+q(5),y),fill=h(col))
    for o in(-1,1): d.polygon([(x+o*q(5),sh+q(1)),(x+o*q(7),sh+q(3)),(x+o*q(8),y-q(8)),(x+o*q(6),y-q(7))],fill=h(col))
    d.ellipse((hx-q(5),top,hx+q(5),top+q(11)),fill=h(col))
    if hat==1: d.rectangle((hx-q(5),top-q(1),hx+q(5),top+q(2)),fill=h(col)); d.rectangle((hx-q(8),top+q(3),hx+q(8),top+q(4)),fill=h(col))
    if hat==2: d.ellipse((hx-q(6),top-q(2),hx+q(6),top+q(7)),fill=h(col)); d.ellipse((hx-q(3),top-q(5),hx+q(3),top),fill=h(col))
    if cane: d.line((x+q(11),y-q(13),x+q(11),y),fill=h(col),width=max(1,q(1))); d.rectangle((x+q(7),y-q(13),x+q(11),y-q(12)),fill=h(col))
    EY.append((hx-q(3),top+q(5),q(4)+1))
before=im.copy()
for a in((300,292,1.25,1),(330,287,1.15,0,1,0,1),(357,290,1.3,0),(386,287,1.2,1),(413,290,1.1,2,1,1,1),(441,288,1.28,0),(470,293,1.2,2,0,0,1)): man(*a)
# 해를 등진 테두리 빛
m=np.abs(np.asarray(im).astype(int)-np.asarray(before).astype(int)).sum(2)>0; body=np.all(np.asarray(im)==h('#1a0d27'),2)
for y in range(236,296):
    for x in range(280,492):
        if body[y][x]:
            if not body[y-1][x]: px[x,y]=h('#ffb066')
            elif x<430 and not body[y][x+1]: px[x,y]=h('#d9704f')
            elif x>=430 and not body[y][x-1]: px[x,y]=h('#d9704f')
for x0 in(300,330,357,386,413,441,470):        # 길게 늘어진 그림자
    for k in range(40):
        w=7+k//8; cx=x0+int((x0-430)*k*.006); yy=291+k
        for x in range(cx-w,cx+w):
            if 0<=x<W and B[yy%4][x%4]<.75-k/60 and not body[yy][x]: px[x,yy]=h('#2a1538')
# 앞풀
for x in range(0,W,2):
    b=18+int(10*math.sin(x/37)+6*math.sin(x/11)); 
    if 250<x<500: b-=14
    n=max(0,b+R.randrange(-4,9)); d.line((x+R.randrange(-2,3),H-n,x,H),fill=h(R.choice(['#150a20','#1c0f2a','#1c0f2a','#3a1a38'])))
im.save('v_new.png'); print(EY,WIN)
