import numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter
S='/private/tmp/claude-501/s/604077061137/scratchpad/'; F=S+'fonts_dl/'
AN,BE,AL,AB,RU,BO,OL=[F+n for n in ('anton_Anton-Regular.ttf','bebasneue_BebasNeue-Regular.ttf','alfaslabone_AlfaSlabOne-Regular.ttf','abrilfatface_AbrilFatface-Regular.ttf','rubikmonoone_RubikMonoOne-Regular.ttf','bowlbyone_BowlbyOne-Regular.ttf','bebasneue_BebasNeue-Regular.ttf')]
MIX=[AL,AN,AB,BO,OL,AB,AN,AL,OL,BO]; W,H,Z=318,226,6; T='CRIMEBOARD'; WD=[46,42,28,56,42,44,46,46,44,42]
K,C,R,N,G,Y,D='#17131f','#ece2cc','#b52a38','#24212f','#c9cbcc','#d9b858','#8a1c2c'
rgb=lambda c:tuple(int(c[i:i+2],16) for i in (1,3,5))
def card(ch,font,w,h,tilt,rag,seed,fill=.74):
    """종이와 글자의 자리 (불 배열 둘). 크게 그려 돌린 뒤 줄인다"""
    r=np.random.default_rng(seed); s=(w+40)*Z; t=(h+40)*Z; p=Image.new('L',(s,t)); a=Image.new('L',(s,t)); x0,y0,x1,y1=20*Z,20*Z,(20+w)*Z,(20+h)*Z; j=lambda n=2.2:r.uniform(-n,n)*Z
    q=[(x0+j(),y0+j()),(x1+j(),y0+j()),(x1+j(),y1+j()),(x0+j(),y1+j())]
    if rag:
        o=[]
        for (ax,ay),(bx,by) in zip(q,q[1:]+q[:1]):
            n=14
            for i in range(n): k=i/n; o.append((ax+(bx-ax)*k+j(rag),ay+(by-ay)*k+j(rag)))
        q=o
    ImageDraw.Draw(p).polygon(q,fill=255); f=ImageFont.truetype(font,300); b=f.getbbox(ch); g=Image.new('L',(b[2]-b[0],b[3]-b[1])); ImageDraw.Draw(g).text((-b[0],-b[1]),ch,font=f,fill=255)
    gh=h*fill*Z; gw=min(g.width*gh/g.height,(w-9)*Z); gw=max(gw,min((w-12)*Z*.8,gw*1.25)); g=g.resize((int(gw),int(gh))); a.paste(g,((s-int(gw))//2,(t-int(gh))//2))
    down=lambda m:np.array(m.rotate(tilt,Image.BICUBIC).resize((s//Z,t//Z),Image.BOX))>127
    return down(p),down(a)
def draw(cols,fonts=MIX,tilts=(5,-4,6,-3,4,-5,4,-3,5,-4),rag=0,lap=1,print_=0,hs=None,edge=True):
    im=np.zeros((H,W,4),float); r=np.random.default_rng(3)
    def put(m,x,y,c,al=255):
        for yy,xx in zip(*np.nonzero(m)):
            Y,X=y+yy,x+xx
            if 0<=Y<H and 0<=X<W:
                if al==255: im[Y,X]=(*c,255)
                elif im[Y,X,3]==255: im[Y,X,:3]*=1-al/255
                else: im[Y,X]=(*c,al)
    for row in (0,1):
        ids=range(row*5,row*5+5); tot=sum(WD[i] for i in ids); gap=(234-tot)/4 if lap else 3; x=28.
        for i in ids:
            w=WD[i]; h=(hs or [86,90,84,88,86,88,84,90,86,88])[i]; m,a=card(T[i],fonts[i],w+(4 if lap else 0),h,tilts[i],rag,i+7); px,ink=cols[i]; X=int(x)-22; Y=(4 if row==0 else 104)-20+[2,0,4,0,3,2,4,0,2,1][i]
            put(m,X-3,Y+4,rgb('#04050d'),140); g=m.copy(); g[1:]|=m[:-1]; g[:-1]|=m[1:]; g[:,1:]|=m[:,:-1]; g[:,:-1]|=m[:,1:]; put(g,X,Y,rgb('#0a0811'))
            base=np.array(rgb(px)); put(m,X,Y,tuple(base))
            if print_:                                   # 신문 뒷면 글줄이 옅게
                l=m&~a; l[np.arange(l.shape[0])%5!=0]=False; l&=r.random(l.shape)>.28; put(l,X,Y,tuple(base*.84))
            if edge: up=m.copy(); up[1:]&=~m[:-1]; put(up,X,Y,tuple(np.minimum(255,base*1.12+10))); lo=m.copy(); lo[:-2]&=~m[2:]; put(lo,X,Y,tuple(base*.8))
            put(a&m,X,Y,rgb(ink)); x+=w+gap
    return Image.fromarray(im.clip(0,255).astype('uint8'),'RGBA')
def sheet(vs,out):
    wall=Image.open(S+'wt/game/frontend/assets/home/wall.png').convert('RGBA'); f=ImageFont.truetype(F+'dohyeon_DoHyeon-Regular.ttf',30); o=Image.new('RGB',(1300,((len(vs)+1)//2)*510),'#2b2b33')
    for i,(n,v) in enumerate(vs):
        w=wall.copy(); l=Image.new('RGBA',w.size); l.paste(v,(-20,2)); w.alpha_composite(l); x,y=(i%2)*655,(i//2)*510; o.paste(w.crop((0,0,322,228)).resize((644,456),0).convert('RGB'),(x,y+42)); ImageDraw.Draw(o).text((x+8,y+6),n,font=f,fill='white')
    o.save(out)
if __name__=='__main__':
    calm=[(C,K),(G,K),(C,R),(G,K),(C,K),(G,K),(C,K),(R,C),(C,K),(G,K)]
    sheet([('5-1  흑백 신문 + 빨강 조금',draw([(C,K),(G,K),(R,C),(C,K),(G,K),(G,K),(C,R),(G,K),(C,K),(G,K)],print_=1)),
     ('5-2  검정 · 빨강 · 크림',draw([(N,C),(R,C),(C,K),(N,C),(C,R),(C,K),(N,C),(R,C),(C,K),(N,C)])),
     ('5-3  종이는 전부 크림, O만 빨강',draw([(C,K)]*6+[(R,C)]+[(C,K)]*3)),
     ('5-4  손으로 찢은 종이',draw([(C,K),(G,K),(C,R),(G,K),(C,K),(C,K),(G,K),(C,K),(G,R),(C,K)],rag=1.5,print_=1)),
     ('5-5  알록달록 잡지',draw([(Y,K),(R,C),(C,K),(N,Y),(G,D),(R,C),(C,D),(Y,K),(G,K),(N,C)])),
     ('5-6  같은 글씨체로 단정하게',draw([(C,K),(N,C),(C,K),(R,C),(C,K),(N,C),(C,K),(R,C),(C,K),(N,C)],fonts=[AN]*10,tilts=(2,-2,2,-1,2,-2,2,-2,1,-2),lap=1))],S+'logo2/5번_시안.png')
