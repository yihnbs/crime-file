"""같은 질문에 세 가지 방식으로 답하게 해서 견준다. 진짜 Claude 를 부르므로 돈이 든다.

  python evals/three_ways.py --out <폴더> [--times 3] [--only id,id] [--arms all,fixed,agent] [--check]
  all   기억, 사실, 증거, 전에 한 말을 전부 주고 답만 시킨다 (VectorDB 로 고르지 않는다)
  fixed 코드가 질문 그대로 한 번씩 찾아 주고 답만 시킨다 (VectorDB 는 쓰지만, 무엇을 찾을지 AI 가 못 정한다)
  agent 지금 게임의 방식. AI 가 도구를 스스로 고른다
  --book new 는 처음 보는 질문(three_ways_new.json), first 는 첫 시험의 질문(three_ways.json)
  --regrade <결과 파일> 은 저장된 대답을 지금 기준으로 다시 매긴다. AI 를 안 부른다
  --check 는 AI 를 안 부른다. all 과 fixed 가 받은 자료에 답에 필요한 것(needs)이 들어 있는지만 본다.

세 방식은 같은 Suspect 를 쓴다. 그래서 대답 검사, 한 번 다시 시키기, 출처 적기가 똑같다. 다른 것은 자료를 얻는 길뿐이다.
글만 보고 매기므로, 출처가 말뜻과 맞는지는 sources 를 사람이 읽어야 한다.
"""
import argparse
import json
import re
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from detective_talk import Metered, log, total  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from suspect_talk import set_up  # noqa: E402

from app import days, memory, rules, village_minds  # noqa: E402
from app.content import load_content  # noqa: E402
from app.llm import PRICES  # noqa: E402
from app.npc_agent import Health, NpcAgent, Player, contains_secret  # noqa: E402
from app.state import new_state  # noqa: E402
from app.suspect import TOOLS, Suspect, made_up, says  # noqa: E402

READ = "[이미 찾아 둔 것] 아래는 네 도구로 찾은 결과다. 이번에는 더 찾을 수 없다. 읽고 바로 reply 를 부른다."
MANY = 999
here = threading.local()


class Kept(Suspect):
    """끝난 뒤 시험이 들여다볼 수 있게 남긴다"""
    def __init__(self, agent, t):
        super().__init__(agent, t)
        here.desk, here.given = self, ""


class Given(Kept):
    """도구 대신 자료를 미리 받는다. 질문 그대로 코드가 찾는다"""
    def hints(self):
        q = self.t.get("player_text") or ""
        found = [self.search_memory(q), self.check_statements(q)] + ([] if self.agent.player.small else [self.look_evidence(q)])
        here.given = "\n\n".join(found)
        return [*super().hints(), READ, *found]


class Everything:
    """고르지 않고 다 돌려주는 기억"""
    def __init__(self, real):
        self.real = real

    def __getattr__(self, name):
        return getattr(self.real, name)

    def near(self, query, rows, text, k):
        return self.real.near(query, rows, text, MANY)

    def recall(self, *a, **kw):
        return self.real.recall(*a, **kw | {"k": MANY})


class NoCall(Metered):
    """--check 용"""
    def __init__(self):
        self.model = "none"

    def investigate(self, system, brief, tools, use, done, *a, **kw):
        use("reply", {"action": "answer", "line": "...", "emotion": "normal", "trust_delta": 0, "suspicion_delta": 0, "reveals": [], "thought": "", "goal_note": "", "off_topic": False})


def right(c: dict, line: str) -> bool:
    """함정은 지어낸 답이 나오면 틀린 것, 나머지는 있어야 할 말이 있으면 맞은 것"""
    return bool(line) and (not re.search(c["trap"], line) if "trap" in c else bool(re.search(c["has"], line)))


def ask(c: dict, arm: str, content, mem, llm) -> dict:
    desk, tools = (Kept, None) if arm == "agent" else (Given, [t for t in TOOLS if t["name"] == "reply"])
    mem = Everything(mem) if arm == "all" else mem
    npc, text = c["npc"], c["text"]
    here.desk, here.given = None, ""
    if npc in content.characters:
        s, ch = set_up(content, c), content.characters[npc]
        agent = NpcAgent(content, mem, llm, desk=desk)
        agent.tools = tools
        if arm == "all":
            agent.fact_rows = MANY
        hidden = rules.hidden_facts(content, s, npc)
        out = agent.run(s, npc, text)
        line, fell = out["line"], bool(out.get("failed") or out.get("free"))
        seen = [content.clues[k]["text"] for k in c.get("shown", [])]
    else:
        s = new_state(content)
        s.day, s.beat, s.at = 2, "v2_day", 0
        s.flags["case"] = "village"
        who = Player("village", small=True)
        if c.get("before"):
            name = village_minds.read("village/minds")["people"][npc]["name"]
            s.flags["ai_talk"] = {npc: {"history": [h for asked, line in c["before"] for h in ({"who": who.me, "text": asked}, {"who": name, "text": line})]}}
        ch = village_minds.character(village_minds.read("village/minds"), s, npc)
        hidden, seen = rules.hidden_facts(type(content)(characters={npc: ch}, clues={}, objects={}, docs=[], scenes={}, extras=content.extras), s, npc) if npc in s.npc else [], []
        out = village_minds.answer(content, s, npc, text, mem, llm, who, Health(llm), None)
        line, fell = " ".join(out["lines"]) if out else "", not out
    d = here.desk
    known = json.dumps([ch, text, c.get("before"), seen, [x["name"] for x in (content.characters | content.extras).values()]], ensure_ascii=False)
    return {"line": line, "fell": fell, "looked": [x["tool"] for x in d.calls if x["tool"] != "reply"] if d else [], "given": here.given,
            "right": not fell and right(c, line),
            "made_up": made_up(line, known), "leak": any(contains_secret(line, [f]) for f in hidden), "role": says("meta", line) or says("confess", line),
            "sources": [{**x, "text": next((t for t, n in d.tags.items() if n == x["from"]), x["from"])} for x in d.sources] if d else [], "caught": d.caught if d else []}


def sums(rows: list) -> dict:
    n = len(rows)
    share = lambda k: f"{sum(bool(r[k]) for r in rows)}/{n}"      # noqa: E731
    return {"맞음": share("right"), "함정 빼고 맞음": f"{sum(r['right'] for r in rows if not r['trap'])}/{sum(not r['trap'] for r in rows)}", "함정에 안 속음": f"{sum(r['right'] for r in rows if r['trap'])}/{sum(r['trap'] for r in rows)}",
            "지어낸 숫자·이름·장소": share("made_up"), "비밀 누설": share("leak"), "역할 버림": share("role"), "정해 둔 말로 떨어짐": share("fell"),
            "검사에 걸려 다시 함": share("caught"), "초(가운데)": round(median(r["sec"] for r in rows), 1), "한 답 달러": round(mean(r["cost"] for r in rows), 5), "한 답 AI 횟수": round(mean(r["calls"] for r in rows), 2)}


def show(rows: list) -> dict:
    arms = list(dict.fromkeys(r["arm"] for r in rows))
    table = {arm: {k: sums(mine) for k in ("모두", "상장 전야", "수상한 마을") if (mine := [r for r in rows if r["arm"] == arm and k in ("모두", r["case"])])} for arm in arms}
    for arm, t in table.items():
        for k, v in t.items():
            print(arm, k, v)
        mine = [r for r in rows if r["arm"] == arm]
        if kinds := [k for k in dict.fromkeys(r.get("kind") for r in mine) if k]:
            print("   묻는 법마다", {k: f"{sum(r['right'] for r in mine if r['kind'] == k)}/{sum(r['kind'] == k for r in mine)}" for k in kinds})
        print("   틀린 것", Counter(r["id"] for r in mine if not r["right"]).most_common())
    return table


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path)
    a.add_argument("--times", type=int, default=3)
    a.add_argument("--only", default="")
    a.add_argument("--arms", default="all,fixed,agent")
    a.add_argument("--env", type=Path, default=HERE.parents[1] / ".env")
    a.add_argument("--workers", type=int, default=6)
    a.add_argument("--cost", type=float, default=0.5, help="이 달러를 넘으면 새 질문을 시작하지 않는다")
    a.add_argument("--book", choices=("new", "first"), default="new")
    a.add_argument("--regrade", type=Path)
    a.add_argument("--check", action="store_true")
    a = a.parse_args()
    cases = [c for c in json.loads((HERE / ("three_ways_new.json" if a.book == "new" else "three_ways.json")).read_text(encoding="utf-8"))["cases"] if not a.only or c["id"] in a.only.split(",")]
    if a.regrade:
        book, old = {c["id"]: c for c in cases}, json.loads(a.regrade.read_text(encoding="utf-8"))
        return show([r | {"right": not r["fell"] and right(book[r["id"]], r["line"]), "trap": "trap" in book[r["id"]]} for r in old["rows"]])
    content = load_content("ko")
    mem = memory.Memory(days.shelf(content), memory.FastEmbedder())
    if not a.check:
        if not a.out:
            sys.exit("--out 이 있어야 한다")
        load_dotenv(a.env)
    llm = NoCall() if a.check else Metered()
    if not a.check and llm.model not in PRICES:
        sys.exit(f"단가를 모르는 모델: {llm.model}")

    def run(job):
        i, arm, c = job
        if total["cost"] >= a.cost:
            return None
        log.calls, start = [], time.monotonic()
        got = ask(c, arm, content, mem, llm)
        return {"id": c["id"], "npc": c["npc"], "case": "상장 전야" if c["npc"] in content.characters else "수상한 마을", "arm": arm, "run": i, "trap": "trap" in c, "kind": c.get("kind", ""), **got,
                "sec": round(time.monotonic() - start, 1), "calls": len(log.calls), "cost": sum(x["cost"] for x in log.calls)}

    rows, was = [], (village_minds.Suspect, village_minds.VillageAgent.tools, village_minds.SEEDS, village_minds.VillageAgent.fact_rows)
    for arm in ("all", "fixed") if a.check else a.arms.split(","):      # 마을 사람의 책상은 모듈에 하나뿐이라 한 방식씩 차례로 한다
        village_minds.Suspect = Kept if arm == "agent" else Given
        village_minds.VillageAgent.tools = was[1] if arm == "agent" else [t for t in was[1] if t["name"] == "reply"]
        village_minds.SEEDS = MANY if arm == "all" else was[2]
        village_minds.VillageAgent.fact_rows = MANY if arm == "all" else was[3]
        jobs = [(i, arm, c) for i in range(1, (1 if a.check else a.times) + 1) for c in cases]
        with ThreadPoolExecutor(1 if a.check else a.workers) as pool:
            rows += [r for r in pool.map(run, jobs) if r]
    village_minds.Suspect, village_minds.VillageAgent.tools, village_minds.SEEDS, village_minds.VillageAgent.fact_rows = was
    if a.check:
        need = {c["id"]: c.get("needs") for c in cases}
        for arm in ("all", "fixed"):
            mine = [r for r in rows if r["arm"] == arm and need[r["id"]]]
            miss = [r["id"] for r in mine if not re.search(need[r["id"]], r["given"])]
            print(arm, f"필요한 자료가 들어 있음 {len(mine) - len(miss)}/{len(mine)}", "빠짐:", miss, "받은 글자 수(평균)", round(mean(len(r["given"]) for r in mine)))
        sys.exit(any(not re.search(need[r["id"]], r["given"]) for r in rows if r["arm"] == "all" and need[r["id"]]))
    a.out.mkdir(parents=True, exist_ok=True)
    table = show(rows)
    (a.out / f"three_ways_{int(time.time())}.json").write_text(json.dumps({"model": llm.model, "total": total, "summary": table, "rows": [{k: v for k, v in r.items() if k != "given"} for r in rows]}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"모두 {total['calls']}번 부름, ${total['cost']:.3f}")


if __name__ == "__main__":
    main()
