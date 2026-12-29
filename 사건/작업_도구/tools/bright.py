import sys
from PIL import Image
import numpy as np
def L(p,b):
    a=np.asarray(Image.open(p).convert('RGB').crop(b)).astype(float); return round((a@[.299,.587,.114]).mean(),1), tuple(a.mean((0,1)).round().astype(int))
A={'방 전체':(33,102,1247,560),'바닥 그늘':(760,420,920,540),'벽':(330,110,380,220),'할머니 침대':(890,220,1045,380),'내 침대':(145,220,300,380)}
B={'방 전체':(166,66,1122,600),'바닥 그늘':(700,520,860,590),'벽':(395,80,420,180),'할머니 침대':(845,185,960,375),'내 침대':(258,185,372,375)}
for f in sys.argv[1:]:
    for k,b in (B if f.endswith('/B.png') else A).items(): print(f.split('/')[-1],k,*L(f,b))
