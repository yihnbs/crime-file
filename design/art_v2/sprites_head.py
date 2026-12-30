"""(옛 크기: 80도트. 지금 게임에 든 것은 sprites_tall.py 가 뽑는다)
조연 9명의 머리를 주연(형사·수아…)과 같은 비율로 키운 시트를 뽑는다. sprites_fine.py 를 돌린 다음에 돌린다.
원본 큰 그림에서 바로 뽑아서 도트가 안 뭉개진다. python sprites_head.py <저장 폴더>"""
import sys; sys.path.insert(0,str(__import__('pathlib').Path(__file__).parent)); sys.dont_write_bytecode=True
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import sprites_fine as F
from sprites_ai import key_mask, clean, despill
OUT=Path(sys.argv[1]); T,FW,FH=80,60,85
HEAD={'guard':41,'owner':41,'kim':43,'doyun':42,'sera':44,'mansu':41,'hyesuk':42,'eunchan':41,'boksun':42}   # 맞출 머리 폭
def cells(a):
    m=key_mask(a); H,W=m.shape; o=[]
    for j in range(3):
        c=m[:,j*W//3:(j+1)*W//3]; lab,n=nd.label(c); c=lab==np.argmax(nd.sum(c,lab,range(1,n+1)))+1; ys,xs=np.where(c); o.append((a[:,j*W//3:(j+1)*W//3],c,ys.min(),ys.max()+1,(xs.min()+xs.max()+1)/2))
    return o
def chin(c):
    _,m,y0,y1,_=c; w=m.sum(1); h=y1-y0; lo,hi=int(y0+.40*h),int(y0+.54*h); return lo+int(np.argmin(nd.uniform_filter1d(w[lo:hi].astype(float),5)))
def sheet(cid):
    cs=cells(np.array(Image.open(F.HERE/'sprites_ai'/f'{cid}_stand.png').convert('RGB'))); S=Image.new('RGBA',(FW*3,FH*3)); f=cs[0]; ch=chin(f); frac=(ch-f[2])/(f[3]-f[2])
    base=(f[3]-f[2])/T; hw=f[1][f[2]:ch].sum(1).max()/base; k=HEAD[cid]/hw
    for row,(ca,cm,y0,y1,cx) in enumerate(cs):
        H=y1-y0; s=H/T; hr=frac*T*k; br=T-hr; body=(H*(1-frac)/s)/br                      # 몸이 세로로 줄어드는 비율
        r=np.arange(FH)-(FH-T)+.5; t=np.clip((r-hr+3)/6,0,1); t=t*t*(3-2*t); sy=s*((1-t)/k+t*body); fine=np.cumsum(sy); y=y0+fine-sy/2; off=fine[FH-T-1]; y-=off; end=y[-1]+sy[-1]/2; y=y0+(y-y0)*H/(end-y0)
        kx=(1-t)/k+t*1.0/1.02; out=np.zeros((FH,FW,4),np.uint8)
        for i in range(FH):
            for j in range(FW):
                X=int(cx+(j-FW/2+.5)*s*kx[i]); Y=int(y[i])
                if Y<y0 or Y<1 or Y>=ca.shape[0]-1 or X<1 or X>=ca.shape[1]-1: continue
                mk=cm[Y-1:Y+2,X-1:X+2].reshape(-1)
                if mk.mean()<.5: continue
                out[i,j,:3]=np.median(ca[Y-1:Y+2,X-1:X+2].reshape(-1,3)[mk],0); out[i,j,3]=255
        im=F.tidy(Image.fromarray(clean(despill(out))),False)
        d=np.array(im)                                                   # 귀와 머리끝에 남은 어두운 초록 점
        for _ in range(2):
            al=d[...,3]>0; e=al&~nd.binary_erosion(al,np.ones((3,3))); r_,g_,b_=(d[...,q].astype(int) for q in range(3)); d[e&(g_>r_+3)&(g_>b_+6),3]=0
        d[d[...,3]==0]=0; im=Image.fromarray(d)
        for c in range(3): S.paste(im,(c*FW,row*FH))
    print(cid,'턱',round(frac,2),'머리폭',round(hw),'→',HEAD[cid]); return S
if __name__=='__main__':
    for cid in F.EXTRAS: sheet(cid).save(OUT/f'spr_{cid}_fine.png')
