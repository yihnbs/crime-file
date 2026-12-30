import sys; S='/private/tmp/claude-501/s/604077061137/scratchpad/'; sys.path.insert(0,S+'wt/design/art_v2')
import numpy as np, logo as L; from PIL import Image,ImageDraw,ImageFont; from title import rgb
W,H=L.W,L.H; X0,Y0=L.X0,L.Y0; yy,xx=L.yy,L.xx; mv=L.move; ROW=(29+L.GAP)*3
def mask(): m=np.zeros((H,W),bool); k=np.kron(L.cells(['CRIME','BOARD']),np.ones((3,3),bool)); m[Y0:Y0+k.shape[0],X0:X0+k.shape[1]]=k; return m
M=mask(); top=yy<Y0+ROW-6; rel=np.where(top,yy-Y0,yy-Y0-ROW)
def base(depth=6,side='#5a1630',side2='#8e2438'):
    a=L.Layer(); s=np.zeros_like(M)
    for i in range(1,depth+1): s|=mv(M,0,i)
    f=L.grow(M|s); a.shadow(mv(f,-3,5)&~f); a.put(f,'#07060f')
    if depth: a.put(s,side); a.put(mv(M,0,1)|mv(M,0,2),side2)
    return a
def edge(a,c): a.put(M&~mv(M,0,3),c)
def v1(): a=base(); a.put(M,'#efe6d6'); edge(a,'#fffaf0'); return a.image()
def v2(): a=base(); a.put(M,'#efe6d6'); a.put(M&(rel>=45),'#cbb9a4'); edge(a,'#fffaf0'); return a.image()
def v3():
    a=base(); a.put(M,'#efe6d6'); edge(a,'#fffaf0'); b=M&~top; s=np.zeros_like(M)
    for i in range(1,7): s|=mv(b,0,i)
    a.put(s,'#4a0f1e'); a.put(b,'#d8303f'); a.put(b&~mv(b,0,3),'#ff6a66'); return a.image()
def v4():
    a=base(0); inner=M.copy()
    for d in ((3,0),(-3,0),(0,3),(0,-3)): inner&=mv(M,*d)
    a.put(M,'#efe6d6'); a.put(inner,'#14101f'); a.put(mv(inner,0,0)&(rel>=54),'#7d1d30'); return a.image()
def boxes():
    out=[]
    for r in (0,1):
        y=Y0+r*ROW; cols=M[y:y+87].any(0); xs=np.where(np.diff(np.r_[0,cols.astype(int),0])!=0)[0]
        out+=[(xs[i],xs[i+1],y) for i in range(0,len(xs),2)]
    return out
def v5():
    im=Image.new('RGBA',(W,H)); P=[('#e9dfc8','#1a1420'),('#b8303c','#f6eedd'),('#d9c07a','#1a1420'),('#2a2636','#efe6d6'),('#cfd3d6','#8e1f30'),('#2a2636','#e8c45a'),('#e9dfc8','#8e1f30'),('#cfd3d6','#1a1420'),('#b8303c','#f6eedd'),('#e9dfc8','#1a1420')]
    for i,(x0,x1,y) in enumerate(boxes()):
        g=M[y:y+87,x0:x1]; k=np.array(Image.fromarray(g).resize((round((x1-x0)*.72/3)*3,66),0)); h,w=k.shape; bw=(x1-x0)+5; bh=86; t=[-3,2,-2,3,-2,2,-3,2,-2,3][i]
        p,c=P[i]; ox=x0-3; oy=y+[0,3,1,4,0,3,0,3,1,2][i]; px=np.zeros((H+8,W+8,4),'uint8')
        for yi in range(bh):
            dx=round(t*(yi/bh-.5)); 
            for lay,(ddx,ddy) in ((0,(-2,4)),(1,(0,0))):
                Y=oy+yi+ddy; a,b=ox+dx+ddx,ox+dx+ddx+bw
                if Y<H: ImageDraw.Draw(im).line((a,Y,b-1,Y),fill=(4,5,13,255) if lay==0 else tuple(rgb(p))+(255,)) if lay==1 or yi>bh-6 or True else None
        d=ImageDraw.Draw(im)
        for yi in range(h):
            dx=round(t*((yi+10)/bh-.5))
            for xi in range(w):
                if k[yi,xi]: d.point((ox+dx+(bw-w)//2+xi,oy+10+yi),fill=tuple(rgb(c))+(255,))
    return im
def v6():
    im=v1(); d=ImageDraw.Draw(im); b=boxes(); pts=[(b[0][0]+8,Y0+8),(b[2][0]+9,Y0+78),(b[4][1]-8,Y0+8),(b[7][0]+20,Y0+ROW+8),(b[9][1]-8,Y0+ROW+78)]
    for p,q in zip(pts,pts[1:]):
        for dy,c in ((3,'#2a1016'),(1,'#b3202f'),(0,'#ff4a4f')):
            pr=None
            for i in range(41):
                t=i/40; x=p[0]+(q[0]-p[0])*t; y=p[1]+(q[1]-p[1])*t+5*4*t*(1-t)+dy; 
                if pr: d.line((*pr,x,y),fill=c)
                pr=(x,y)
    for x,y in pts: d.rectangle((x-3,y-3,x+3,y+4),fill='#5a1018'); d.rectangle((x-3,y-3,x+2,y+2),fill='#e03a44'); d.rectangle((x-2,y-2,x-1,y-1),fill='#ffb0a8')
    return im
wall=Image.open(S+'wt/game/frontend/assets/home/wall.png').convert('RGBA'); f=ImageFont.truetype(S+'fonts_dl/dohyeon_DoHyeon-Regular.ttf',30)
o=Image.new('RGB',(1300,3*510),'#2b2b33')
for i,v in enumerate((v1,v2,v3,v4,v5,v6)):
    w=wall.copy(); l=Image.new('RGBA',w.size); l.paste(v(),(-20,2)); w.alpha_composite(l); x,y=(i%2)*655,(i//2)*510
    o.paste(w.crop((0,0,322,228)).resize((644,456),0).convert('RGB'),(x,y+42)); ImageDraw.Draw(o).text((x+8,y+6),f'{i+1}번',font=f,fill='white')
o.save(S+'logo2/로고_시안.png')
