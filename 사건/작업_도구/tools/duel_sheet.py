from PIL import Image
A='wt_cs/game/frontend/assets/'
ims=[Image.open(A+f'bust_{n}.png').convert('RGBA') for n in ('mansu','det','eunchan','jiho','guard')]
W=max(i.width for i in ims); H=sum(i.height for i in ims)
o=Image.new('RGBA',(W,H),(30,36,60,255)); y=0
for i in ims: o.alpha_composite(i,(0,y)); y+=i.height
o.convert('RGB').save('tools/duel_busts.png')
for n in ('ward_bg','witness/m8','witness/end_visitor','witness/end_bruise'):
    print(n, Image.open(A+n+'.png').size)
