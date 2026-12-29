import sys; sys.path.insert(0,'/Users/yubin/whiteout/design/art_v2'); sys.argv=['x','/tmp']
import lines; from pathlib import Path; from PIL import Image
S=Path('/private/tmp/claude-501/s/604077061137/scratchpad'); o=Image.new('RGB',(1280,720),'#333'); A=Path('/Users/yubin/whiteout/game/frontend/assets/home')
for i,f in enumerate(['x']):
    d=S/f'fontcmp/g{i}'; sys.argv=['x',str(d)]; lines.main(); o.paste(Image.open(d/'다붙은모습.png').convert('RGB'),(0,i*730))
    w=Image.open(A/'wall.png').convert('RGBA')
    for n in (d/'tape_back.png',A/'logo.png',d/'tape_front.png'): l=Image.new('RGBA',w.size); l.paste(Image.open(n).convert('RGBA'),(-20,2)); w.alpha_composite(l)
    w.resize((1280,720),0).save(d/'첫화면.png')
o.save(S/'fontcmp/영어.png')
