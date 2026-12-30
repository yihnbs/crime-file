# 큰 원본에서 바로 60×85 칸(키 80)으로 뽑아서, 사람 없는 방 그림(1280×720)에 1:1 로 얹어 본다
import sys; sys.argv=['x']; sys.path.insert(0,'/Users/yubin/whiteout/design/art_v2')
sys.dont_write_bytecode=True
from PIL import Image
import sprites_ai as sa
O='/private/tmp/claude-501/s/604077061137/scratchpad/size/'
SRC={'det':'det_v2.png','sua':'sua.png','boss':'boss_v2.png','sunja':'sunja_v2.png','jiho':'jiho_v2.png','jaekyung':'jaekyung_v2.png'}
import os; os.makedirs(O+'n',exist_ok=True)
for k,f in SRC.items():
    sa.convert_hi(f,th=80,fw=60,fh=85,keep_green=k=='sunja').save(O+f'n/{k}.png')
G='/Users/yubin/whiteout/game/frontend/assets/'
o=Image.new('RGB',(6*200,2*300),'#26356a')
for i,k in enumerate(SRC):
    a=Image.open(O+f'n/{k}.png').crop((0,0,60,85)); a=a.resize((180,255),0); o.paste(a,(i*200+10,30),a)
    b=Image.open(G+f'spr_{k}_sm.png').convert('RGBA').crop((0,0,36,51)); b=b.resize((216,306),0).resize((180,255),0); o.paste(b,(i*200+10,330),b)
o.save(O+'native.png')
