import sys
from PIL import Image
d,o=sys.argv[1:3]
R=[('gukbap',(40,55,340,125)),('gukbap',(340,55,640,125)),('office',(260,60,360,130)),('office',(415,100,635,205)),('lobby',(40,55,420,130)),('lobby',(40,170,240,250)),('hall',(60,55,250,125)),('hall',(340,55,430,85)),('ward',(60,170,160,205)),('ward',(540,60,630,90))]
ims=[]
for n,b in R:
    im=Image.open(f'{d}/{n}.png').convert('RGB').resize((640,360),Image.NEAREST).crop(b); ims.append(im.resize((im.width*4,im.height*4),Image.NEAREST))
W=1540; x=y=row=0; S=Image.new('RGB',(W,2400))
for i in ims:
    if x+i.width>W: x=0;y+=row+8;row=0
    S.paste(i,(x,y)); x+=i.width+8; row=max(row,i.height)
S.crop((0,0,W,y+row)).save(o)
