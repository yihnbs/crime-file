# 아침 뉴스 그림: 첫 화면의 밤 도시를 층마다 아침 색으로 다시 칠하고, 숨진 사람의 사진을 제 크기로 줄여 색을 정리한다
from PIL import Image, ImageFilter
import numpy as np, sys
T='assets/title/'; W,H=640,360
B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]); by=(np.tile(B,(90,160))+.5)/16
hx=lambda s:np.array([int(s[i:i+2],16) for i in(1,3,5)],float)
def ramp(v,cols,d=True):          # v 0~1 을 정해진 색들로. 사이는 점 무늬
    k=np.clip(v,0,.9999)*(len(cols)-1); i=k.astype(int); f=k-i; j=np.minimum(i+(f>(by if d else .5)),len(cols)-1); return np.array([hx(c) for c in cols])[j]
y,x=np.mgrid[0:H,0:W]
sky=ramp(np.clip(y/235,0,1)*.92+np.clip(1-np.hypot((x-300)/420,(y-215)/150),0,1)*.13,['#3d5590','#4d6aa6','#6685ba','#86a2cc','#aebcd8','#d3cbd6','#f0cdb9','#f9d9b0'])
out=sky.copy()
# 가로로 긴 아침 구름
rng=np.random.default_rng(4)
for cx,cy,w,h in [(110,62,120,9),(180,74,90,6),(330,44,100,7),(380,54,70,5),(590,70,90,8),(40,120,80,6),(330,112,120,6),(230,140,90,5)]:
    v=np.zeros((H,W))
    for _ in range(9): dx=rng.uniform(-w*.7,w*.7); r=h*rng.uniform(.6,1.25)*(1-abs(dx)/w*.6); v=np.maximum(v,1-np.hypot((x-cx-dx)/(w*.36),(y-cy-rng.uniform(-1,1)*h*.3)/r))
    m=v>by*.45; lit=(y>cy); out[m&lit]=hx('#f6d6c4'); out[m&~lit]=hx('#c9d0e4')
P={'far':['#8c9cc2','#9aa8ca','#a9b4d1','#c2c6da','#e9d3cc'],'mid0':['#5f719f','#6d7fab','#7f8fb7','#9ba7c8','#e6d2cf'],'mid1':['#465887','#536696','#6577a5','#8794ba','#f0dcd2'],'tower':['#2c3a66','#3a4a7a','#4c5e90','#6a7cac','#a9b6d6','#fbeadb'],'near':['#1b2546','#27335a','#374672','#5a6a96','#a8b4d2','#fff1e2']}
for n in ('far','mid0','mid1','tower','near'):
    a=np.array(Image.open(T+n+'.png').convert('RGBA')).astype(float); al=a[...,3]>127; rgb=a[...,:3]; l=(rgb@[.3,.5,.2]); vals=np.unique(np.round(l[al])); lo,hi=np.percentile(l[al],1),np.percentile(l[al],99.7)
    c=ramp(np.clip((l-lo)/(hi-lo+1e-6),0,1)**.8,P[n],d=False)
    red=(rgb[...,0]>rgb[...,2]+30)&al; c[red]=hx('#c23b46')
    out[al]=c[al]
o=Image.fromarray(out.astype('uint8'))
px=o.load()
rx,ry,rw,rh=511,161,18,9       # 불이 안 꺼진 12층
for j in range(rh):
    for i in range(rw): px[rx+i,ry+j]=(255,226,158) if j<4 else (255,204,120)
for j in range(rh): px[rx+9,ry+j]=(190,128,74)
o.save(T+'news.png',optimize=True)
# 사진
f=Image.open('assets/portraits/jaegyeong_normal.png').convert('RGBA'); print('사진 칸',f.getbbox())
fw,fh=112,126; box=(f.getbbox()); cx=(box[0]+box[2])//2; top=max(0,box[1]-34); h=372; w=round(h*fw/fh); crop=f.crop((cx-w//2,top,cx-w//2+w,top+h))
bg=Image.new('RGBA',crop.size,(150,166,196,255)); bg.alpha_composite(crop); s=bg.convert('RGB').resize((fw,fh),Image.LANCZOS).filter(ImageFilter.UnsharpMask(.6,70,0)); s=s.quantize(40,method=Image.MEDIANCUT,dither=Image.NONE).convert('RGB'); s.save(T+'news_face.png',optimize=True)
z=o.convert('RGB').copy(); z.paste((241,237,226),(28,84,28+fw+6,84+fh+6)); z.paste(s,(31,87)); z.resize((1280,720),0).save(sys.argv[1])
