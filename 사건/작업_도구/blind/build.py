import sys, json, base64, importlib
ver = sys.argv[1]
m = importlib.import_module(f"segs_{ver}")
open(f"data_{ver}.bin", "wb").write(base64.b64encode(json.dumps(m.CASES, ensure_ascii=False).encode()))
for c, d in m.CASES.items(): print(c, len(d["segs"]), "장", sum(len(s) for s in d["segs"]), "자")
