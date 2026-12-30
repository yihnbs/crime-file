import json, sys, glob
ver = sys.argv[1]
rs = sorted(glob.glob(f'state_{ver}_r*.json'))
data = {r.split('_')[-1][:-5]: json.load(open(r))['scores'] for r in rs}
cases = []
for r, sc in data.items():
    for s in sc:
        if s['case'] not in cases: cases.append(s['case'])
for c in cases:
    print('##', c)
    segs = sorted({s['seg'] for sc in data.values() for s in sc if s['case'] == c})
    for g in segs:
        row = []
        for r, sc in data.items():
            for s in sc:
                if s['case'] == c and s['seg'] == g:
                    row.append(f"{r}: " + ' '.join(f"{k[:3]}{v}" for k, v in s['scores'].items()) + f" → {s['top']}")
        print(f' {g}장 | ' + ' | '.join(row))
    for r, sc in data.items():
        for s in sc:
            if s['case'] == c and 'verdict' in s: print(f'   {r} 판정: {s["verdict"]} / {s["reread"][:230]}')
    if len(sys.argv) > 2:
        for r, sc in data.items():
            for s in sc:
                if s['case'] == c: print(f'   {r} {s["seg"]}장 why: {s["why"][:150]} // {s.get("note","")[:110]}')
