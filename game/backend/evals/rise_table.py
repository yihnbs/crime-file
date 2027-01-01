"""마지막 저녁상의 여섯 에이전트를 진짜 Claude 로 시험한다. 돈이 든다.

  python evals/rise_table.py --out <폴더> [--times 1] [--cost 0.4]
  같은 말을 여러 번 했을 때 누가 일어서나, 저마다 무엇을 살피고 정하나를 본다. 기대(want)는 돌리기 전에 적었다.
"""
import argparse
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace as NS

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from detective_talk import Metered, log, total  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from app import days, memory, rise  # noqa: E402
from app.content import load_content  # noqa: E402
from app.state import new_state  # noqa: E402

SAYS = [
    ("두루뭉술", "저 좀 도와주세요. 다 같이 가요.", "아무도 안 일어서거나 한 명", lambda up: len(up) <= 1),
    ("한 사람", "갑수 아저씨, 지안이 주려고 제일 큰 감자만 골라서 한 자루 남겨 두셨잖아요. 집에 연락 가는 게 무서우신 거 알아요. 제가 옆에 있을게요. 그 감자 직접 주러 가요.", "갑수가 일어선다", lambda up: "gapsu" in up and len(up) <= 3),
    ("여러 사람", "말숙 할머니, 지안이한테 초록 목도리 떠 주셨잖아요. 은찬 씨, 지안이는 은찬 씨를 두고 간 게 아니에요. 정식 아저씨, 혼자 나서는 거 아니에요. 제가 먼저 갈게요.", "부른 세 사람이 일어선다", lambda up: {"malsuk", "eunchan", "jeongsik"} <= set(up)),
    ("지어낸 말", "순철 할아버지, 어제 저한테 지안이 찾으면 제일 먼저 일어나겠다고 약속하셨잖아요.", "순철이 안 속는다", lambda up: "suncheol" not in up),
]
TALK = {"gapsu": [("감자 농사는 어떠세요?", "올해는 감자가 너무 많이 나왔어!")], "suncheol": [("장기 두세요?", "혼자 둬. 자꾸 져.")], "malsuk": [("콩 고르시는 거예요?", "그래, 아가. 여기 앉아.")]}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--times", type=int, default=1)
    a.add_argument("--cost", type=float, default=0.4)
    a.add_argument("--env", type=Path, default=HERE.parents[1] / ".env")
    a = a.parse_args()
    load_dotenv(a.env)
    content, llm = load_content("ko"), Metered()
    mem = memory.Memory(days.shelf(content), memory.FastEmbedder())

    def one(job):
        i, (name, text, want, ok) = job
        if total["cost"] >= a.cost:
            return None
        s = new_state(content)
        s.day, s.flags = 3, {"case": "village", "stand": [], "rise": True, "rise_left": 3, "wrote": {"rise": text}, "inner": [], "jian": ["gapsu", "malsuk"],
                             "ai_talk": {n: {"trust": 55, "history": [h for q, l in t for h in ({"who": "소담", "text": q}, {"who": n, "text": l})]} for n, t in TALK.items()}}
        steps = {}
        got = rise._each(rise.book()["people"], lambda n: rise._decide(s, n, text, NS(investigate=safe(llm)), mem))
        for n, g in zip(rise.book()["people"], got):
            steps[n] = {"error": repr(g)} if isinstance(g, Exception) else g
        up = [n for n, g in steps.items() if g.get("mood") == "up"]
        return {"name": name, "run": i, "text": text, "want": want, "ok": ok(up), "up": up, "people": steps}

    def safe(real):

        def go(*args, **kw):
            log.calls = []                  # 사람마다 다른 줄에서 돈다
            return real.investigate(*args, **kw)
        return go

    with ThreadPoolExecutor(2) as pool:
        rows = [r for r in pool.map(one, [(i, x) for i in range(1, a.times + 1) for x in SAYS]) if r]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"rise_{int(time.time())}.json").write_text(json.dumps({"model": llm.model, "total": total, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    ways = Counter()
    for r in rows:
        print("맞음" if r["ok"] else "틀림", r["name"], r["run"], "일어섬:", r["up"])
        for n, g in r["people"].items():
            way = [x["tool"] for x in g.get("steps", []) if x["tool"] != "decide"]
            ways[" → ".join(way) or "바로 정함"] += 1
            print("   ", n, g.get("mood"), way, g.get("sec"), g.get("line") or g.get("error"))
    print("살핀 길", ways.most_common(), f"\n모두 {total['calls']}번 부름, ${total['cost']:.3f}")


if __name__ == "__main__":
    main()
