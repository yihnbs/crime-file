import sys,re; S='/private/tmp/claude-501/s/604077061137/scratchpad/'; sys.path.insert(0,S+'tools'); sys.path.insert(0,S+'wt/design/art_v2')
from PIL import Image,ImageDraw,ImageFont
src=open(S+'tools/logo2.py').read(); exec(src[:src.index("wall=Image.open")])
import logo_cut as C
t=open(S+'tools/logo_cut.py').read(); ns={}
for n in ('Bc','Cc','D'): exec(re.search(rf"^    {n}=.*$",t,re.M)[0].strip(),ns)
b=boxes()
def string(im,pts,sag=5,pins=True):
    d=ImageDraw.Draw(im)
    for p,q in zip(pts,pts[1:]):
        for dy,c in ((3,'#1c0a10'),(1,'#b3202f'),(0,'#ff4a4f')):
            pr=None
            for i in range(61):
                k=i/60; x=p[0]+(q[0]-p[0])*k; y=p[1]+(q[1]-p[1])*k+sag*4*k*(1-k)+dy
                if pr: d.line((*pr,x,y),fill=c)
                pr=(x,y)
    if pins: pin(im,pts)
def pin(im,pts):
    d=ImageDraw.Draw(im)
    for x,y in pts: d.rectangle((x-3,y-2,x+3,y+4),fill='#5a1018'); d.rectangle((x-3,y-3,x+2,y+2),fill='#e03a44'); d.rectangle((x-2,y-2,x-1,y-1),fill='#ffb0a8')
E1,E2=Y0+80,Y0+ROW+8
def a(w): put(w,v6())
def put(w,l): f=Image.new('RGBA',w.size); f.paste(l,(-20,2)); w.alpha_composite(f)
def bb(w):      # BOARD 는 빨강, 끝 글자 E 에서 보드로 짧은 실 하나
    put(w,v3()); l=Image.new('RGBA',w.size); P=[(b[4][1]-20-8,Y0+2+8),(361,41)]; string(l,P,9); w.alpha_composite(l)
def c(w):       # 두 줄 사이를 지나 보드로 이어지는 한 줄
    m=v1(); put(w,m); l=Image.new('RGBA',w.size); y=Y0+87+8; string(l,[(8,y+4),(b[9][1]-14,y+6)],3,False); string(l,[(b[9][1]-14,y+6),(361,41)],7,False); pin(l,[(8,y+4),(b[9][1]-14,y+6),(361,41)]); w.alpha_composite(l)
paper=lambda k:(lambda w:put(w,C.draw(ns[k])))
wall=Image.open(S+'wt/game/frontend/assets/home/wall.png').convert('RGBA'); f=ImageFont.truetype(S+'fonts_dl/dohyeon_DoHyeon-Regular.ttf',30); o=Image.new('RGB',(2*980,3*600),'#2b2b33'); shot=Image.open(S+'lines7/끝.png').convert('RGB')
for i,(n,v) in enumerate([('1  깔끔 + 실이 글자 위로 (아까 6번)',a),('2  깔끔 + BOARD 빨강 + 짧은 실',bb),('3  깔끔 + 실 한 줄이 보드까지',c),('4  색종이, 차분한 여러 색 (나)',paper('Bc')),('5  색종이, 빨강 노랑 남색 (다)',paper('Cc')),('6  색종이, 빨강 검정 크림 (라)',paper('D'))]):
    w=wall.copy(); v(w); x,y=(i%2)*980,(i//2)*600; full=w.resize((1280,720),0).convert('RGB'); full.paste(shot.crop((0,440,520,720)),(0,440)); full.paste(shot.crop((900,660,1280,720)),(900,660)); full.save(S+f'logo2/전체_{i+1}.png'); o.paste(full.resize((960,540),Image.LANCZOS),(x+10,y+48)); ImageDraw.Draw(o).text((x+8,y+6),n,font=f,fill='white')
o.save(S+'logo2/로고_전체화면.png')
