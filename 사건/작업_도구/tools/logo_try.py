from PIL import Image, ImageDraw, ImageFont
F='/private/tmp/claude-501/s/604077061137/scratchpad/intro/fonts/'
C=[('SongMyung-Regular',None),('NanumMyeongjo-ExtraBold',None),('GowunBatang-Bold',None),('Hahmlet',900),('NotoSerifKR',900),('BlackHanSans-Regular',None),('DoHyeon-Regular',None),('YeonSung-Regular',None),('EastSeaDokdo-Regular',None),('Gugi-Regular',None)]
o=Image.new('RGB',(1300,5*230),'#0b1024'); d=ImageDraw.Draw(o); lab=ImageFont.truetype(F+'DoHyeon-Regular.ttf',18)
for i,(n,w) in enumerate(C):
    size=60
    while True:
        f=ImageFont.truetype(F+n+'.ttf',size)
        if w: f.set_variation_by_axes([w])
        b=f.getbbox('상장전야')
        if b[3]-b[1]>=58: break
        size+=1
    im=Image.new('L',(320,90)); g=ImageDraw.Draw(im); g.fontmode='L'; g.text((10,10-b[1]),'상장 전야',font=f,fill=255)
    m=im.point(lambda v:255 if v>118 else 0); x=(i%2)*650; y=(i//2)*230
    o.paste(Image.new('RGB',(640,180),'#e7b64c'),(x+5,y+30),m.resize((640,180),0)); d.text((x+10,y+6),f'{i+1}. {n} {size}',font=lab,fill='#8fa0d0')
o.save('logo_try.png')
