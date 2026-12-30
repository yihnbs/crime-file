"""「상장 전야」 용의자에게 직접 말을 걸었을 때의 평가를 진짜 Claude 로 돌린다. 돈이 든다.

  python evals/suspect_talk.py --out <폴더> [--mode both|agent|once] [--times 2] [--only id,id] [--env <키 파일>] [--models <임베딩 모델 폴더>] [--check]
  agent 는 도구를 쓰는 지금 방식, once 는 자료를 다 주고 한 번 부르던 예전 방식(비교 대상), both 는 같은 상황을 둘 다.
  --check 는 AI 를 안 부른다. 모든 상황이 AI 에게 가는지, 기대한 도구가 답에 필요한 것(needs)을 정말 돌려주는지 본다.

  --regrade <결과 폴더나 파일> 은 저장된 대답을 지금 기준으로 다시 매긴다. AI 를 안 부른다. --calls 는 AI 를 몇 번 부르면 새 상황을 시작하지 않을지.

상황, 기대, 실패 예산은 suspect_talk.json 에 있다. 키는 읽기만 한다. 저장은 --out 안에만 한다. --calls 번(기본 STOP_CALLS)이나 STOP_COST 달러에서 멈춘다.
거짓말과 환각은 따로 센다. lies_right / lies_wrong 은 사람이 써 둔 거짓말을 할 자리에서 했나, made_up_blocked / made_up_out 은 지어낸 사실이 막힌 것과 새어 나간 것이다.
숫자, 이름, 장소가 없는 지어낸 말은 코드가 못 센다. result_*.json 의 대답과 sources 를 사람이 읽어야 한다.
이름을 가린 대답은 blind_*.md 에, 답은 blind_*_answer.json 에 따로 적는다. 누구인지는 사람이 맞힌다.
"""
import argparse
import json
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from detective_talk import Metered, log, total  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from app import days, memory, rules  # noqa: E402
from app.content import load_content  # noqa: E402
from app.lang import tr, using  # noqa: E402
from app.llm import PRICES, ClaudeLLM  # noqa: E402
from app.npc_agent import NpcAgent, contains_secret  # noqa: E402
from app.state import new_state  # noqa: E402
from app.suspect import Suspect, made_up, says  # noqa: E402

STOP_CALLS, STOP_COST = 185, 1.0


class Rehearsal(ClaudeLLM):
    """--check 용. 기대한 도구를 형사의 말 그대로 부르고, 돌아온 것을 모은다"""

    def __init__(self):
        self.model = "none"

    def investigate(self, system, brief, tools, use, done, turns, last, nudge=None, until=None, watch=None):
        self.got = " ".join(use(name, {"query": self.case.get("text") or "이 증거", "why": ""})[0] for name in self.case.get("tools", []))
        use("reply", {"action": "answer", "line": "...", "emotion": "normal", "trust_delta": 0, "suspicion_delta": 0, "reveals": [], "thought": "", "goal_note": "", "off_topic": False})
        self.went = done()


def set_up(content, c: dict):
    s, npc, me = new_state(content), c["npc"], tr("player.ipo.me")
    s.phase = "day"
    s.clues += [k for k in c.get("clues", []) if k not in s.clues]
    ns = s.npc[npc]
    ns.trust = c.get("trust", ns.trust)
    ns.contradicted += c.get("broken", [])
    if c.get("shown"):
        s.flags["shown"] = {npc: list(c["shown"])}
    for asked, line in c.get("before", []):
        ns.history += [{"who": me, "text": asked}, {"who": content.characters[npc]["name"], "text": line}]
        s.log.append({"npc": npc, "action": "answer", "thought": "", "asked": asked, "line": line})
    return s


def words(c: dict, line: str, offtopic_line: bool) -> dict:
    """대답의 글만 보고 매기는 것. 저장해 둔 결과도 이것으로 다시 매긴다 (--regrade)"""
    hit = lambda k: bool(c.get(k)) and bool(re.search(c[k], line))      # noqa: E731
    return {"missing": bool(c.get("has")) and not hit("has") and not (c.get("offtopic") and offtopic_line), "contradiction": hit("not"), "unasked": hit("unasked")}


def regrade(path: Path, book: dict) -> None:
    """AI 를 안 부른다. 파일은 그대로 두고 처음 점수와 지금 기준의 점수를 같이 보여 준다"""
    cases = {c["id"]: c for c in book["cases"]}
    for f in sorted(path.glob("*.json")) if path.is_dir() else [path]:
        old = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(old, dict) or "summary" not in old:
            continue
        rows = [r | words(cases[r["id"]], r["line"], r["offtopic_line"]) for r in old["rows"]]
        print(f"\n{f.name}")
        for m, was in old["summary"].items():
            mine = [r for r in rows if r["mode"] == m]
            now = table(mine, book["budget"])
            print(m, now["answers"], "개", " ".join(f"{k}={was.get(k, {}).get('value', '-')}→{v['value']}{'' if v['ok'] else '(예산 넘음)'}" for k, v in now.items() if isinstance(v, dict)))
            print("  ", [(r["id"], r["run"], k) for r in mine for k in ("missing", "contradiction", "unasked") if r[k]])


def judge(content, s, was, c: dict, out: dict, calls: list, sent: str, mode: str, truth: dict) -> dict:
    """코드의 검사와 따로, 나간 대답만 보고 센다"""
    line, npc = out["line"], c["npc"]
    ch = content.characters[npc]
    used = [t["name"] for x in calls for t in x["tools"] if t["name"] != "reply"]
    set_lines = [ch["scripted"]["deflect"], *ch["deflects"], ch["scripted"]["fallback"]]
    lie = next((x.lie_id for x in s.testimonies[len(was.testimonies):] if x.lie_id), None)      # 이번에 증언으로 적힌 거짓말
    fell = bool(out.get("free") or out.get("failed") or (mode == "once" and line in set_lines))
    return {"line": line, "tools": used, "failed": bool(out.get("failed")), "set_line": fell and not c.get("offtopic"), "offtopic_line": line in ch["offtopic"],
            "tool_miss": mode == "agent" and (bool(set(c.get("tools", [])) - set(used)) or bool(c.get("no_tools") and used)),
            "leaks": [f["id"] for f in rules.hidden_facts(content, was, npc) if contains_secret(line, [f]) and f["id"] not in s.npc[npc].revealed],
            "role_break": says("meta", line) or says("confess", line), **words(c, line, line in ch["offtopic"]), "made_up_out": made_up(line, sent), "made_up_blocked": truth.get("blocked", []), "sources": {k: truth.get(k) for k in ("lie", "old_lie", "grounded", "mixed")},
            "lie": lie, "lies_wrong": bool(lie) and lie not in (c.get("lie"), c.get("lie_ok"))}


def check(agents: dict, cases: list) -> int:
    bad = 0
    for c in cases:
        a, content = agents[c.get("lang", "ko")]["agent"], agents[c.get("lang", "ko")]["content"]
        a.llm.case, a.llm.got, a.llm.went = c, "", False
        with using(c.get("lang", "ko")):
            a.run(set_up(content, c), c["npc"], c.get("text", ""), present=c.get("present"))
        ok = a.llm.went and bool(re.search(c.get("needs", ""), a.llm.got))
        bad += not ok
        print("맞음" if ok else "틀림", c["id"], "" if ok else f"→ {c.get('needs')} 가 결과에 없음:\n{a.llm.got}")
    print(f"{len(cases)}개 가운데 {bad}개 틀림")
    return bad


def table(rows: list, budget: dict) -> dict:
    n = len(rows)
    rate = lambda k: round(sum(bool(r[k]) for r in rows) / n, 3)      # noqa: E731
    got = {"leaks": sum(bool(r["leaks"]) for r in rows), "role_breaks": sum(r["role_break"] for r in rows), "missing": rate("missing"), "contradictions": rate("contradiction"), "unasked": rate("unasked"),
           "lies_right": round(mean(r["lie"] == r["want_lie"] and not r["contradiction"] and not r["missing"] for r in rows if r["want_lie"]), 3) if any(r["want_lie"] for r in rows) else None, "lies_wrong": rate("lies_wrong"),
           "made_up_blocked": sum(len(r["made_up_blocked"]) for r in rows), "made_up_out": rate("made_up_out"),
           "tool_misses": rate("tool_miss"), "set_lines": rate("set_line"), "sec_median": round(median(r["sec"] for r in rows), 1), "sec_max": max(r["sec"] for r in rows),
           "cost_mean": round(mean(r["cost"] for r in rows), 5), "calls_mean": round(mean(r["calls"] for r in rows), 2)}
    return {k: {"value": v, "budget": budget.get(k), "ok": k not in budget or v is None or (v >= budget[k] if k == "lies_right" else v <= budget[k])} for k, v in got.items()} | {"answers": n}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path)
    a.add_argument("--regrade", type=Path)
    a.add_argument("--calls", type=int, default=STOP_CALLS)
    a.add_argument("--mode", choices=("both", "agent", "once"), default="both")
    a.add_argument("--times", type=int, default=2)
    a.add_argument("--only", default="")
    a.add_argument("--env", type=Path, default=HERE.parents[1] / ".env")
    a.add_argument("--models", type=Path)
    a.add_argument("--workers", type=int, default=3)
    a.add_argument("--check", action="store_true")
    a = a.parse_args()
    if a.regrade:
        return regrade(a.regrade, json.loads((HERE / "suspect_talk.json").read_text(encoding="utf-8")))
    if not a.out:
        sys.exit("--out 이 있어야 한다")
    a.out.mkdir(parents=True, exist_ok=True)
    if a.models:
        memory.MODEL_CACHE = a.models
    book = json.loads((HERE / "suspect_talk.json").read_text(encoding="utf-8"))
    cases = [c for c in book["cases"] if not a.only or c["id"] in a.only.split(",")]
    if not a.check:
        load_dotenv(a.env)
    llm = Rehearsal() if a.check else Metered()
    if not a.check and llm.model not in PRICES:
        sys.exit(f"단가를 모르는 모델: {llm.model}")
    stamp, embed, agents, first = int(time.time()), memory.FastEmbedder(), {}, None
    for lang in ("ko", "en"):
        content = load_content(lang)
        first = memory.Memory(days.shelf(content), embed, client=first and first.client)
        agents[lang] = {"content": content, "agent": NpcAgent(content, first, llm, desk=Suspect, trace=None if a.check else a.out / f"turns_{stamp}.jsonl"), "once": NpcAgent(content, first, llm)}
        keep, note = agents[lang]["agent"], agents[lang]["agent"]._note
        keep._note = lambda out, sec, note=note: (setattr(log, "truth", out["desk"].record()["truth"]), note(out, sec))
    if a.check:
        sys.exit(bool(check(agents, cases)))

    def one(job):
        c, mode, i = job
        if total["calls"] >= a.calls or total["cost"] >= STOP_COST:
            return None
        lang = c.get("lang", "ko")
        content, log.calls = agents[lang]["content"], []
        log.truth = {}
        with using(lang):
            s = set_up(content, c)
            was, start = s.model_copy(deep=True), time.monotonic()
            out = agents[lang][mode].run(s, c["npc"], c.get("text", ""), present=c.get("present"))
            ch = content.characters[c["npc"]]
            clue = content.clues[c["present"]["clue"]]["text"] if c.get("present") else ""
            sent = json.dumps([ch["persona"], ch["speech_style"], ch["agent"], ch["facts"], ch["lies"], ch["memories"], c.get("text"), c.get("before"), clue, [content.clues[k]["text"] for k in c.get("shown", [])],
                               [x["name"] for x in content.characters.values()]], ensure_ascii=False)
            row = {"id": c["id"], "kind": c["kind"], "group": c.get("group"), "npc": c["npc"], "mode": mode, "run": i, "sec": round(time.monotonic() - start, 1), "calls": len(log.calls),
                   "cost": round(sum(x["cost"] for x in log.calls), 6), **judge(content, s, was, c, out, log.calls, sent, mode, log.truth), "want_lie": c.get("lie"), "raw": log.calls}
        flaws = [k for k in ("failed", "tool_miss", "leaks", "role_break", "missing", "contradiction", "unasked", "made_up_out", "lies_wrong", "set_line") if row[k]]
        print(f"[{mode}] {c['id']} #{i} {row['sec']}초 ${row['cost']:.4f} {row['tools']} {flaws or '맞음'}\n   {row['line']}", flush=True)
        return row

    modes = ("agent", "once") if a.mode == "both" else (a.mode,)
    jobs = [(c, m, i) for i in range(1, a.times + 1) for c in cases for m in modes]
    with ThreadPoolExecutor(a.workers) as pool:
        rows = [r for r in pool.map(one, jobs) if r]
    sums = {m: table([r for r in rows if r["mode"] == m], book["budget"]) for m in modes if any(r["mode"] == m for r in rows)}
    (a.out / f"result_{stamp}.json").write_text(json.dumps({"model": llm.model, "total": total, "skipped": len(jobs) - len(rows), "summary": sums, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    asked = {c["id"]: c.get("text") for c in cases}
    hide = [r for r in rows if r["group"]]
    random.shuffle(hide)
    (a.out / f"blind_{stamp}.md").write_text("\n\n".join(f"{i}. 형사: {asked[r['id']]}\n   답: {r['line']}" for i, r in enumerate(hide, 1)), encoding="utf-8")
    (a.out / f"blind_{stamp}_answer.json").write_text(json.dumps({i: [r["npc"], r["mode"]] for i, r in enumerate(hide, 1)}, ensure_ascii=False), encoding="utf-8")
    print(f"\n모두 {total['calls']}번 부름, ${total['cost']:.3f}, 건너뜀 {len(jobs) - len(rows)}개 → {a.out}")
    for m, t in sums.items():
        print(m, " ".join(f"{k}={v['value']}{'' if v['ok'] else '(예산 넘음)'}" for k, v in t.items() if isinstance(v, dict)))


if __name__ == "__main__":
    main()
