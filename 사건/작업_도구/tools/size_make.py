# hi(48×68) → 여러 크기 시트. 기본 BOX 와, 줄인 뒤 또렷하게 한 것(_x) 두 가지
from pathlib import Path
from PIL import Image, ImageFilter
import numpy as np, sys
A=Path(sys.argv[1]); FW,FH=48,68
def shrink(f,w,h,sharp):
    s=f.convert('RGBa').resize((w,h),Image.BOX).convert('RGBA'); a=np.array(s); al=a[...,3]
    if sharp:
        rgb=Image.fromarray(a[...,:3]).filter(ImageFilter.UnsharpMask(radius=0.8,percent=60,threshold=2)); a[...,:3]=np.where(al[...,None]>=250,np.array(rgb),a[...,:3])
    a[...,3]=np.where(al>=128,255,0); return Image.fromarray(a,'RGBA')
for w,h in [(36,51),(31,44),(29,41),(27,38)]:
    for sharp in (0,1):
        for p in sorted(A.glob('spr_*_hi.png')):
            im=Image.open(p).convert('RGBA'); o=Image.new('RGBA',(w*3,h*3))
            for r in range(3):
                for c in range(3): o.paste(shrink(im.crop((c*FW,r*FH,(c+1)*FW,(r+1)*FH)),w,h,sharp),(c*w,r*h))
            o.save(A/p.name.replace('_hi','_%d%s'%(w,'x' if sharp else '')))
