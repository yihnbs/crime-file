import sys,glob
from fontTools.ttLib import TTFont
def enc(c,lo,hi,rng):
    o=set()
    for a in range(*rng[0]):
        for b in range(*rng[1]):
            try:o.add(bytes([a,b]).decode(c))
            except Exception:pass
    return {x for x in o if len(x)==1}
gb=enc('gb2312',0,0,((0xb0,0xf8),(0xa1,0xff))); gb1={bytes([a,b]).decode('gb2312') for a in range(0xb0,0xd8) for b in range(0xa1,0xff) if not(a==0xd7 and b>0xf9)}
j=enc('euc_jp',0,0,((0xb0,0xf5),(0xa1,0xff))); j1=enc('euc_jp',0,0,((0xb0,0xd0),(0xa1,0xff)))
kana={chr(c) for c in [*range(0x3041,0x3097),*range(0x30a1,0x30fb)]}|set('ー、。「」『』…・！？'); lat=set('¿¡áéíóúñüçãõâêôàèùëïœßäöÄÖÜ«»„“”’')
for f in sys.argv[1:]:
    t=TTFont(f); m={chr(c) for c in t.getBestCmap()}
    print(f.split('/')[-1],len(m),*[f'{n} {len(s&m)}/{len(s)}' for n,s in [('GB1급',gb1),('GB전체',gb),('JIS1수준',j1),('JIS1+2',j),('가나',kana),('서유럽',lat)]])
