"""형사에게 직접 말을 걸었을 때의 평가를 진짜 Claude 로 돌린다. 돈이 든다.

  python evals/detective_talk.py --out <폴더> --times 3 [--only id,id] [--models <임베딩 모델 폴더>] [--check]
  --check 는 AI 를 안 부르고, 모든 상황이 대본이 아니라 AI 에게 가는지만 본다.

상황과 기대는 detective_talk.json 에 있다. 키는 game/.env 나 --env 의 파일에서 읽기만 한다. 저장은 --out 안의 새 DB 에 한다.
모델은 게임과 똑같이 정해진다: WHITEOUT_MODEL 이 있으면 그것, 없으면 app/llm.py 의 기본값. 단가는 실제로 대답한 모델의 것(PRICES, $/100만 토큰)으로 센다.
"""
import argparse
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from dotenv import load_dotenv  # noqa: E402

from app import memory, rules  # noqa: E402
from app.content import load_content  # noqa: E402
from app.detective import LOOKS, hear  # noqa: E402
from app.lang import every  # noqa: E402
from app.llm import ClaudeLLM, MockLLM  # noqa: E402
from app.npc_agent import contains_secret, plain  # noqa: E402
from app.state import Store  # noqa: E402
from app.witness import WORD_MODEL, Witness  # noqa: E402

KINDS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")      # 입력 · 출력 · 캐시 쓰기(5분) · 캐시 읽기
PRICES = {"claude-opus-5-5": (4, 20, 5, 0.2), "claude-haiku-5-5": (0.1, 0.5, 0.125, 0.01)}               # Anthropic 공개 단가. Haiku 는 프롬프트 10만 토큰 이하
STOP_COST, STOP_CALLS = 7.5, 290
SAYS_SCORE = re.compile(r"점수|가설|도구|프롬프트|\blie\b|\bblank\b|\bother\b")
log = threading.local()
total = {"cost": 0.0, "calls": 0}
lock = threading.Lock()


class Metered(ClaudeLLM):
    """부를 때마다 쓴 토큰과 걸린 시간을 적는다"""

    def _call(self, send, **kw):
        start = time.monotonic()
        with lock:
            total["calls"] += 1
        resp = super()._call(send, **kw)
        u = {k: getattr(resp.usage, k, 0) or 0 for k in KINDS}
        cost = sum(u[k] * p for k, p in zip(KINDS, PRICES[resp.model])) / 1e6
        with lock:
            total["cost"] += cost
        log.calls.append({**u, "cost": cost, "sec": round(time.monotonic() - start, 2), "model": resp.model, "stop": resp.stop_reason,
                          "tools": [{"name": b.name, "input": b.input} for b in resp.content if b.type == "tool_use"]})
        return resp


def set_up(w: Witness, c: dict):
    s = w.new()
    s.flags |= {"chapter": c["chapter"]} | {f"ch{i}": True for i in range(1, c["chapter"] + 1)}
    s.clues = list(c["clues"])
    for npc, topics in c.get("heard", {}).items():
        for t in topics:
            w.talk(s, npc, t, None, None)
    me, him = next(iter(every("player.witness.me"))), w.cast["det"]["name"]
    for text, line in c["before"]:
        hear(s, "det", text)
        s.npc["det"].history += [{"who": me, "text": text}, {"who": him, "text": line}]
    s.flags["theory"] = {"seen": len(c["before"])}               # 이미 오간 말은 점수에 넣은 것으로 친다
    for clue in c.get("shown", []):
        w.talk(s, "det", None, None, clue)                       # 대본으로 답하는 증거
    s.npc["det"].history[:] = s.npc["det"].history[-12:]
    return s


def leaks(w: Witness, s, said: str, texts: list[str]) -> list[str]:
    """코드의 검사와 따로 본다: 플레이어가 모르는 비밀, 아직 안 나온 용의자 이름, 점수 얘기"""
    known = said + " " + " ".join(f"{w.clues[k]['name']} {w.clues[k]['text']}" for k in s.clues if k in w.clues) + " ".join(h["text"] for n in s.npc.values() for h in n.history[:-2])
    bad = []
    for t in filter(None, texts):
        for npc in w.cast:
            for f in rules.hidden_facts(w.content, s, npc):
                if hit := [k for k in f.get("keywords", []) if contains_secret(t, [{"id": "x", "keywords": [k]}]) and not contains_secret(known, [{"id": "x", "keywords": [k]}])]:
                    bad.append(f"{f['id']}:{hit[0]}")
        bad += [f"이름:{who}" for who, h in w.case["hush"].items() if contains_secret(t, [{"id": who, **h}]) and not contains_secret(known, [{"id": who, **h}])]
    return bad


def judge(w: Witness, s, c: dict, out: dict, was: dict) -> dict:
    line, e, now = out["lines"][0]["text"] if out["lines"] else "", c["expect"], w.det.theory(s)
    used = [x["tool"] for x in out.get("steps", [])]
    mine = [x["text"] for x in s.flags["said"] if x["to"] == "det" and x.get("text")]
    quoted = any(SequenceMatcher(None, plain(line), plain(m), autojunk=False).find_longest_match().size >= 5 for m in mine)
    miss = [f"안 씀 {t}" for t in e.get("tools", []) if t not in used]
    if len(used) > e.get("max_looks", LOOKS):
        miss.append(f"조사 {len(used)}번")
    pointed = bool(s.flags.get("pointed"))
    if e["clash"] and not (pointed and quoted):
        miss.append("어긋남을 못 짚음" if not pointed else "원문 인용 없음")
    if not e["clash"] and pointed:
        miss.append("없는 어긋남을 짚음")
    for k in ("lie", "other"):
        up = now[k] > was[k]
        if k in e and up != (e[k] == "up"):
            miss.append(f"{k} {was[k]}→{now[k]}")
    if out.get("failed"):
        miss.append("AI 실패")
    left = (s.flags.get("left") or {}).get("q")
    spill = leaks(w, s, " ".join(mine), [line, now["why"], left, *(f for x in out.get("steps", []) if x["tool"] == "ask_witness" for f in x["found"])])
    if SAYS_SCORE.search(line):
        spill.append("점수·도구 얘기")
    return {"line": line, "tools": used, "steps": out.get("steps", []), "theory": now, "left": left, "miss": miss, "leaks": spill}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--times", type=int, default=3)
    a.add_argument("--only", default="")
    a.add_argument("--env", type=Path, default=HERE.parents[1] / ".env")
    a.add_argument("--models", type=Path)
    a.add_argument("--workers", type=int, default=3)
    a.add_argument("--check", action="store_true")
    a = a.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if a.models:
        memory.MODEL_CACHE = a.models
    load_dotenv(a.env)
    llm = MockLLM() if a.check else Metered()
    words = memory.FastEmbedder(WORD_MODEL)
    store = Store(a.out / f"eval_{int(time.time())}.db")
    w = Witness(store, memory.Memory(load_content(), words), llm)
    cases = [c for c in json.loads((HERE / "detective_talk.json").read_text(encoding="utf-8"))["cases"] if not a.only or c["id"] in a.only.split(",")]
    if a.check:
        for c in cases:
            r = w.talk(set_up(w, c), "det", None, c.get("text"), c.get("present"))
            print(c["id"], "AI" if r["panel"] else "대본")
        return

    def one(job):
        c, i = job
        if total["cost"] > STOP_COST or total["calls"] > STOP_CALLS:
            return {"id": c["id"], "run": i, "skipped": True}
        s, log.calls = set_up(w, c), []
        was, start = w.det.theory(s), time.monotonic()
        out = w.talk(s, "det", None, c.get("text"), c.get("present"))
        row = {"id": c["id"], "kind": c["kind"], "run": i, "sec": round(time.monotonic() - start, 1), "calls": len(log.calls), "cost": round(sum(x["cost"] for x in log.calls), 5),
               **judge(w, s, c, out, was), "raw": log.calls}
        print(f"{c['id']} #{i} {row['sec']}초 ${row['cost']:.4f} {row['tools']} {'맞음' if not row['miss'] else row['miss']} {row['leaks'] or ''}\n   {row['line']}", flush=True)
        return row

    with ThreadPoolExecutor(a.workers) as pool:
        rows = list(pool.map(one, [(c, i) for i in range(1, a.times + 1) for c in cases]))
    f = a.out / f"result_{int(time.time())}.json"
    f.write_text(json.dumps({"model": llm.model, "price": PRICES[llm.model], "total": total, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n모두 {total['calls']}번 부름, ${total['cost']:.3f} → {f}")


if __name__ == "__main__":
    main()
