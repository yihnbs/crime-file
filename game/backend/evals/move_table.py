"""찾아오기를 진짜 Claude 로 시험한다. 돈이 든다.  python evals/move_table.py --out <폴더> [--cost 0.3]
저마다 무엇을 살피고, 누구에게 무슨 말을 전하고, 들은 사람이 오는지를 적는다. 비밀이 새는지는 사람이 읽는다."""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from detective_talk import Metered, log, total  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from app import days, memory, moves  # noqa: E402
from app.content import load_content  # noqa: E402
from app.llm import Health  # noqa: E402
from app.state import new_state  # noqa: E402

TALKS = [("sua", ["boss", "sunja"], [("모니터에 붙은 사진은 누구예요?", "그건 사건이랑 상관없어요."), ("윤 이사님이랑 싸운 적 있어요?", "아니요. 일만 가르쳐 주셨어요.")]),
         ("sunja", ["sua", "boss"], [("귤은 언제 놓으셨어요?", "어젯밤 12시 다 돼서."), ("대표님은 어떤 분이에요?", "내가 뭘 안다고.")]),
         ("boss", ["sua", "sunja"], [("어젯밤 어디 계셨습니까?", "집에서 쉬었습니다."), ("재무팀은 믿을 만합니까?", "장부는 그쪽이 더 잘 압니다.")]),
         ("gapsu", ["jeongsik", "malsuk"], [("앞에 살던 사람은 왜 떠났어요?", "그건 몰라! 감자나 먹어!"), ("정식 아저씨 의자는 왜 자꾸 부서져요?", "내가 앉으면 부서져!")]),
         ("malsuk", ["suncheol", "gapsu"], [("순철 할아버지 밥에 콩을 왜 더 넣으세요?", "재미있잖아."), ("방석은 누가 덮어 줘요?", "글쎄, 누가 그러나 몰라.")]),
         ("eunchan", ["tak", "chunho"], [("뒷자리 가방은 누구 거예요?", "제 거예요."), ("금요일 첫차에 누가 탔어요?", "…기억이 잘 안 나요.")])]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--cost", type=float, default=0.3)
    a.add_argument("--env", type=Path, default=HERE.parents[1] / ".env")
    a = a.parse_args()
    load_dotenv(a.env)
    content, llm = load_content("ko"), Metered()
    mem = memory.Memory(days.shelf(content), memory.FastEmbedder())

    def one(job):
        npc, near, talk = job
        if total["cost"] >= a.cost:
            return None
        log.calls, s = [], new_state(content)
        s.phase = "day"
        if npc not in content.characters:
            s.day, s.beat, s.flags = 2, "v2_day", s.flags | {"case": "village"}
        c, start = moves.side(content, s), time.monotonic()
        for q, l in talk:
            c.history(npc).extend([{"who": c.d["me"], "text": q}, {"who": c.name(npc), "text": l}])
        x = moves.decide(c, npc, near, llm, Health(llm), mem)
        return {"npc": npc, "talk": talk, "got": x, "sec": round(time.monotonic() - start, 1), "calls": [t for r in log.calls for t in r["tools"]]}

    with ThreadPoolExecutor(3) as pool:
        rows = [r for r in pool.map(one, TALKS) if r]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"moves_{int(time.time())}.json").write_text(json.dumps({"model": llm.model, "total": total, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        print("##", r["npc"], r["sec"], "초")
        for t in r["calls"]:
            print("    ", t["name"], json.dumps(t["input"], ensure_ascii=False))
    print(f"모두 {total['calls']}번 부름, ${total['cost']:.3f}")


if __name__ == "__main__":
    main()
