from PIL import Image
import numpy as np, sys
sys.path.insert(0,'/private/tmp/claude-501/s/604077061137/scratchpad/tools')
from size_dpid import cov, FW, FH, A
OUT='/private/tmp/claude-501/s/604077061137/scratchpad/size/'
def shrink(f,w,h,k,px=0.,py=0.):
    a=np.asarray(f.convert('RGBA')).astype(float)/255; al=a[...,3]; rgb=a[...,:3]; lum=rgb@[.3,.59,.11]
    X=cov(FW,w,px); Y=cov(FH,h,py); W=al*np.exp(-k*lum); al2=Y@al@X.T
    o=np.stack([Y@(rgb[...,c]*W)@X.T for c in range(3)],-1)/np.maximum(Y@W@X.T,1e-9)[...,None]
    return np.dstack([o,(al2>=.5)*1.])
def img(o): return Image.fromarray((np.clip(o,0,1)*255*o[...,3:]).round().astype('uint8'),'RGBA')
def best(f,w,h,k):   # 얼굴(위 절반)이 원본과 제일 닮는 자리를 고른다. 어두운 점(눈·입)이 옅어지면 벌점
    a=np.asarray(f).astype(float)/255; al=a[...,3]; H=int(FH*.6); L=(a[...,:3]@[.3,.59,.11])
    c=None
    for px in np.arange(-.8,.81,.2):
        for py in np.arange(-.8,.81,.2):
            o=shrink(f,w,h,k,px,py); yy=np.clip(((np.arange(FH)+.5-py)/FH*h).astype(int),0,h-1); xx=np.clip(((np.arange(FW)+.5-px)/FW*w).astype(int),0,w-1)
            u=o[np.ix_(yy,xx)]; m=(al>.5)&(u[...,3]>.5); m[H:]=0; m[:int(FH*.18)]=0; d=(u[...,:3]@[.3,.59,.11])-L
            e=(np.where(d>0,2,1)*d**2)[m].mean()+.02*(abs(px)+abs(py))*.1
            if c is None or e<c[0]: c=(e,px,py)
    return c
if __name__=='__main__':
    ids=['det','sua','boss','sunja','jiho','jaekyung','guard','kim','owner']; opts=[('29',29,41,0,0),('29k1.5',29,41,1.5,0),('29 b',29,41,1.5,1),('29 b3',29,41,3,1),('30 b',30,42,1.5,1),('30 b3',30,42,3,1),('31 b',31,44,1.5,1)]
    Z=4; o=Image.new('RGB',(len(ids)*32*Z,(len(opts)+1)*44*Z),'#26356a')
    for i,id in enumerate(ids):
        im=Image.open(A+f'spr_{id}_hi.png').convert('RGBA'); f=im.crop((0,0,48,68)); g=Image.open(A+f'spr_{id}_sm.png').convert('RGBA').crop((2,0,34,44)).resize((32*Z,44*Z),0); o.paste(g,(i*32*Z,0),g)
        for r,(n,w,h,k,b) in enumerate(opts):
            e,px,py=best(f,w,h,k) if b else (0,0.,0.)
            s=img(shrink(f,w,h,k,px,py)).resize((w*Z,h*Z),0); o.paste(s,(i*32*Z,(r+1)*44*Z),s)
    o.save(OUT+'dark.png')
