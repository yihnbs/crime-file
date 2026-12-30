# 색을 섞지 않고 줄이기: 원본 색을 몇 가지로 정리한 뒤, 칸마다 '제일 많이 차지한 진짜 색' 하나만 고른다
from PIL import Image
import numpy as np, sys
A='/Users/yubin/whiteout/game/frontend/assets/'; OUT='/private/tmp/claude-501/s/604077061137/scratchpad/size/'
FW,FH=48,68; LUM=np.array([.3,.59,.11])
def cover(n,m,off):
    s=n/m; lo=np.arange(m)[:,None]*s+off; j=np.arange(n)[None]; return np.clip(np.minimum(lo+s,j+1)-np.maximum(lo,j),0,None)/s
def palette(px,k,it=25):
    # 어두운 점·드문 색(눈, 넥타이, 머리핀)이 안 묻히게 멀리 떨어진 색부터 고르고 k-means
    u,c=np.unique((px*31).round().astype(int),axis=0,return_counts=True); u=u/31; w=c**.5
    C=[u[np.argmax(w)]]
    for _ in range(k-1):
        d=np.min([((u-q)**2@[.3,.59,.11]) for q in C],0); C.append(u[np.argmax(d*w)])
    C=np.array(C)
    for _ in range(it):
        l=np.argmin((((u[:,None]-C[None])**2)@[.3,.59,.11]),1)
        for i in range(k):
            m=l==i
            if m.any(): C[i]=(u[m]*w[m,None]).sum(0)/w[m].sum()
    return C
def vote(a,lab,C,w,h,px,py,dark):
    X=cover(FW,w,px); Y=cover(FH,h,py); al=a[...,3]; L=C@LUM; boost=np.exp(-dark*L)
    s=np.stack([Y@((lab==i)*al)@X.T for i in range(len(C))],-1)*boost; k=s.argmax(-1)
    return np.dstack([C[k],(Y@al@X.T>=.5)*1.])
def best(a,lab,C,w,h,dark):
    L=a[...,:3]@LUM; al=a[...,3]; f=None
    for px in np.arange(-.8,.81,.2):
        for py in np.arange(-.8,.81,.2):
            o=vote(a,lab,C,w,h,px,py,dark); yy=np.clip(((np.arange(FH)+.5-py)/FH*h).astype(int),0,h-1); xx=np.clip(((np.arange(FW)+.5-px)/FW*w).astype(int),0,w-1); u=o[np.ix_(yy,xx)]
            m=(al>.5)&(u[...,3]>.5); m[int(FH*.6):]=0; m[:int(FH*.18)]=0; d=u[...,:3]@LUM-L; e=(np.where(d>0,2,1)*d**2)[m].mean()
            if f is None or e<f[0]: f=(e,px,py)
    return f[1:]
def make(id,w,h,k,dark):
    im=np.asarray(Image.open(A+f'spr_{id}_hi.png').convert('RGBA')).astype(float)/255; m=im[...,3]>.5; C=palette(im[m][:,:3],k)
    lab=np.argmin((((im[...,None,:3]-C)**2)@[.3,.59,.11]),-1); lab[~m]=-1; out=np.zeros((h*3,w*3,4))
    for r in range(3):
        c=[(slice(r*FH,(r+1)*FH),slice(i*FW,(i+1)*FW)) for i in range(3)]; p=best(im[c[0]],lab[c[0]],C,w,h,dark) if r<2 else (0,0)
        for i in range(3): out[r*h:(r+1)*h,i*w:(i+1)*w]=vote(im[c[i]],lab[c[i]],C,w,h,*p,dark)
    return Image.fromarray((out*255*np.dstack([out[...,3:]]*4)).round().astype('uint8'),'RGBA')
if __name__=='__main__':
    ids=['det','sua','boss','sunja','jiho','jaekyung','guard','kim','owner']; Z=4; rows=[('sm',None)]+[(k,d) for k,d in ((20,1.),(28,1.),(28,2.),(40,1.5))]+[('avg',None)]
    o=Image.new('RGB',(len(ids)*36*Z,(51+42*5+6)*Z),'#26356a')
    for i,id in enumerate(ids):
        y=0
        for a,d in rows:
            if a=='sm': g=Image.open('/Users/yubin/whiteout/game/frontend/assets/'+f'spr_{id}_sm.png').convert('RGBA').crop((0,0,36,51))
            elif a=='avg': g=Image.open(OUT+f'sm/spr_{id}_sm.png').crop((0,0,30,42))
            else: g=make(id,30,42,a,d).crop((0,0,30,42))
            g=g.resize((g.width*Z,g.height*Z),0); o.paste(g,(i*36*Z,y),g); y+=g.height+Z
    o.save(OUT+'crisp.png')
