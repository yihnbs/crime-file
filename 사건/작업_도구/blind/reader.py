#!/usr/bin/env python3
"""장별 읽기 도구. next 로 다음 장을 받고, score 로 점수를 적어야 그다음 장이 열린다."""
import sys, json, os, base64
HERE = os.path.dirname(os.path.abspath(__file__))
def load(ver):
    return json.loads(base64.b64decode(open(os.path.join(HERE, f"data_{ver}.bin"), "rb").read()))
def main():
    ver, rid, cmd = sys.argv[1], sys.argv[2], sys.argv[3]
    data = load(ver)
    order = [(c, i) for c in data for i in range(len(data[c]["segs"]))]
    sp = os.path.join(HERE, f"state_{ver}_{rid}.json")
    st = json.load(open(sp)) if os.path.exists(sp) else {"shown": 0, "scores": []}
    if cmd == "next":
        if st["shown"] > len(st["scores"]):
            print("먼저 방금 읽은 장의 점수를 score 로 적어야 다음 장이 열립니다."); return
        if st["shown"] >= len(order):
            print("끝. 더 읽을 장이 없습니다."); return
        c, i = order[st["shown"]]
        d = data[c]
        print(f"=== 사건: {c} / {i+1}장 (전체 {len(d['segs'])}장) ===")
        if i == 0:
            print(d["intro"]); print()
        print(d["segs"][i]); print()
        print("점수를 매길 사람:", ", ".join(d["who"]))
        print("점수의 뜻:", d["ask"], "(0~100)")
        if i == len(d["segs"]) - 1:
            print("이 장은 이 사건의 마지막 장입니다. score 에 verdict 와 reread 도 넣으세요.")
        st["shown"] += 1
        json.dump(st, open(sp, "w"), ensure_ascii=False)
    elif cmd == "score":
        if st["shown"] <= len(st["scores"]):
            print("아직 읽은 장이 없습니다. next 부터 하세요."); return
        c, i = order[st["shown"] - 1]
        d = data[c]
        try: obj = json.load(open(sys.argv[4]))
        except Exception as e: print("JSON 파일을 못 읽었습니다:", e); return
        miss = [w for w in d["who"] if w not in obj.get("scores", {})]
        if miss: print("점수가 빠진 사람:", miss); return
        if "why" not in obj or "top" not in obj: print("why 와 top 이 필요합니다."); return
        if i == len(d["segs"]) - 1 and ("verdict" not in obj or "reread" not in obj):
            print("마지막 장에는 verdict 와 reread 가 필요합니다."); return
        obj["case"], obj["seg"] = c, i + 1
        st["scores"].append(obj)
        json.dump(st, open(sp, "w"), ensure_ascii=False, indent=1)
        print("적었습니다. next 로 다음 장을 여세요.")
main()
