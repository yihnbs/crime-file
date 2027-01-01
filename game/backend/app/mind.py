"""시연용 「AI 생각 과정」. 턴 기록 파일(suspect_turns.jsonl)을 읽어 화면(frontend/mind.html)이 그릴 수 있게 푼다.

답이 어떻게 나왔는지가 다 보이므로 정답도 보인다. 발표하는 컴퓨터에서만 켠다 (create_app 의 show_mind). 공개 게임에는 이 길이 없다.
가까운 정도(score)는 기억을 찾을 때와 같은 임베딩으로, 찾는 말과 나온 글을 다시 견준 코사인 값이다.
"""
import json
import re
from pathlib import Path

from fastapi import APIRouter

from .memory import cosine

LAST = 40


def _groups(text: str) -> list[dict]:
    """도구가 돌려준 글을 [제목] 마다 묶는다. 줄은 (번호) 글"""
    out = [{"title": "", "rows": []}]
    for l in text.splitlines():
        if m := re.match(r"\s*\[(.+?)\]\s*$", l):
            out.append({"title": m[1], "rows": []})
        elif m := re.match(r"\s*(?:-\s*)?\(([\w]+)\)\s*(.+)", l):
            out[-1]["rows"].append({"id": m[1], "text": m[2]})
    return [g for g in out if g["rows"]]


def turn(row: dict, n: int, embed, names: dict) -> dict:
    steps, caught = [], list(row.get("caught", []))
    last = next((c for c in reversed(row["steps"]) if c["tool"] == "reply"), None)
    used = {re.split(r"[^\w]", str(x.get("from", "")).strip("([ "))[0] for x in (last or {}).get("input", {}).get("sources", []) if isinstance(x, dict)}
    for c in row["steps"]:
        i = c["input"]
        if c["tool"] == "reply":
            bad = caught.pop(0)["why"] if c["wrong"] and caught else []
            steps.append({"tool": "reply", "at": c["at"], "line": i.get("line", ""), "thought": i.get("thought", ""), "wrong": c["wrong"], "why": bad})
            continue
        groups = _groups(c["result"])
        rows = [r for g in groups for r in g["rows"]]
        if rows and i.get("query"):
            q, *vecs = embed([i["query"]] + [r["text"] for r in rows])
            for r, v in zip(rows, vecs):
                r["score"] = round(max(0.0, cosine(q, v)), 2)
        for r in rows:
            r["used"] = r["id"] in used
        for g in groups:
            g["rows"].sort(key=lambda r: -r.get("score", 0))
        steps.append({"tool": c["tool"], "at": c["at"], "query": i.get("query", ""), "why": i.get("why", ""), "groups": groups})
    return {"n": n, "at": row["at"][11:], "sid": row["sid"], "npc": row["npc"], "name": row.get("name") or names.get(row["npc"], row["npc"]), "asked": row.get("asked") or "", "line": row["line"], "steps": steps,
            "lie": bool(row["truth"]["lie"]) or row.get("action") == "lie", "own": bool(row.get("action")), "model": row.get("model"), "sec": row["sec"], "tokens": sum(row.get("tokens", {}).values()), "cost": row.get("cost")}


def mind_routes(path: Path, embedder, names) -> APIRouter:
    api, done = APIRouter(), {}

    @api.get("/api/mind")
    def mind(after: int = 0):
        """after 번째 뒤의 턴들. 처음 열면 마지막 것 몇 개만"""
        rows = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        out = []
        for n in range(max(after, len(rows) - LAST), len(rows)):
            if n not in done:
                try:
                    done[n] = turn(json.loads(rows[n]), n + 1, embedder.embed, names())
                except (ValueError, KeyError, TypeError):      # 쓰다 만 줄. 다음에 다시 읽는다
                    break
            out.append(done[n])
        return {"turns": out, "next": out[-1]["n"] if out else max(after, 0)}
    return api
