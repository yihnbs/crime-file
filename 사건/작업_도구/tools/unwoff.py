import sys, os
sys.path.insert(0, sys.argv[1])
from fontTools.ttLib import TTFont
src, out = sys.argv[2:4]
os.makedirs(out, exist_ok=True)
for n in ('Galmuri9', 'Galmuri11'):
    f = TTFont(f'{src}/{n}.woff2'); f.flavor = None; f.save(f'{out}/{n}.ttf'); print(n, os.path.getsize(f'{out}/{n}.ttf'))
