# 48×68 칸을 29×41 로 줄이되, 주변과 다른 픽셀(눈·입·머리 핀)에 무게를 더 준다 (detail-preserving downscale)
from PIL import Image
import numpy as np, sys
A='/Users/yubin/whiteout/game/frontend/assets/'; FW,FH=48,68
def cov(n,m,ph):   # n → m 겹침 비율 행렬. ph: 칸을 옆으로 미는 양(원본 픽셀)
    s=n/m; M=np.zeros((m,n))
    for i in range(m):
        a=i*s+ph; b=a+s
        for j in range(n): M[i,j]=max(0,min(b,j+1)-max(a,j))
    return M/s
def shrink(f,w,h,lam,px=0,py=0):
    a=np.asarray(f.convert('RGBA')).astype(float)/255; al=a[...,3]; rgb=a[...,:3]
    X=cov(FW,w,px); Y=cov(FH,h,py)
    al2=Y@al@X.T; avg=np.stack([Y@(rgb[...,c]*al)@X.T for c in range(3)],-1)/np.maximum(al2,1e-6)[...,None]
    out=np.zeros((h,w,4))
    for i in range(h):
        js=np.nonzero(Y[i])[0]
        for k in range(w):
            if al2[i,k]<.5: continue
            xs=np.nonzero(X[k])[0]; P=rgb[np.ix_(js,xs)]; W=np.outer(Y[i,js],X[k,xs])*al[np.ix_(js,xs)]
            d=np.linalg.norm(P-avg[i,k],axis=-1); W=W*(d+1e-3)**lam if lam else W
            out[i,k,:3]=(P*W[...,None]).sum((0,1))/W.sum(); out[i,k,3]=1
    return Image.fromarray((out*255).round().astype('uint8'),'RGBA')
if __name__=='__main__':
    ids=['det','sua','boss','sunja','jiho','jaekyung','guard','kim','owner']; opts=[('box',29,41,0,0,0),('l.6',29,41,.6,0,0),('l1',29,41,1,0,0),('l1 px.5',29,41,1,.5,0),('l1 30',30,42,1,0,0),('l.6 30',30,42,.6,0,0),('l1.5 30',30,42,1.5,0,0)]
    Z=4; o=Image.new('RGB',(len(ids)*32*Z,(len(opts)+1)*44*Z),'#26356a')
    for i,id in enumerate(ids):
        im=Image.open(A+f'spr_{id}_hi.png').convert('RGBA'); f=im.crop((0,0,48,68))
        g=Image.open(A+f'spr_{id}_sm.png').convert('RGBA').crop((0,0,36,51)); g=g.crop((2,0,34,44)).resize((32*Z,44*Z),0); o.paste(g,(i*32*Z,0),g)
        for r,(n,w,h,l,px,py) in enumerate(opts):
            s=shrink(f,w,h,l,px,py).resize((w*Z,h*Z),0); o.paste(s,(i*32*Z,(r+1)*44*Z),s)
    o.save('/private/tmp/claude-501/s/604077061137/scratchpad/size/dpid.png'); print(o.size)
