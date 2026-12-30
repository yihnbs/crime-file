"""이어지는 대화. 고른 화제 하나를 한 줄이 아니라 주고받는 말로 한다. 쓰는 법: 대본/이어지는_대화_쓰는법.md

글은 content/talks.json (상장 전야), content/witness/talks.json (목격자) 에 두 언어를 나란히 적는다. content/village/talks.json (수상한 마을) 은 아직 한국어만 있다.
여기서는 새 증언을 만들지 않는다. {"fact": id} {"lie": id} {"told": true} 자리에서 원래 규칙대로 말하게 하고(do), 그 말을 끼워 넣는다.
다음에 고를 데까지 한 토막씩만 내보낸다. 뒤에 무슨 말이 오는지 미리 나가지 않는다.
적어 두지 않은 화제는 전처럼 나온다. 다 들은 화제를 또 물으면 again, 없으면 전처럼 짧은 대답이다.
"""
from __future__ import annotations

import json
from functools import lru_cache
from typing import TYPE_CHECKING

from .lang import BASE, CONTENT_DIR, SPARE, now

if TYPE_CHECKING:                          # content.py 가 여기를 부르므로 돌고 돌지 않게
    from .state import GameState


@lru_cache(maxsize=None)
def book(name: str) -> dict:
    """{사람: {화제: [대화, ...]}}. 한 화제에 때가 다른 대화를 여럿 둘 수 있다"""
    f = CONTENT_DIR / f"{name}.json"
    raw = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return {n: {t: v if isinstance(v, list) else [v] for t, v in ts.items()} for n, ts in raw.items()}


def shelf(s: GameState) -> str:
    """이 판의 대화 파일"""
    return "village/talks" if s.flags.get("case") == "village" else "talks"


def words(o: dict, lang: str | None = None) -> str:
    return next((o[l] for l in (lang or now.get(), SPARE, BASE) if l in o), "")


def graft(cast: dict, name: str, lang: str) -> dict:
    """대화 파일에만 있는 화제(label 이 있는 것)를 그 사람의 화제에 더한다. unlock 의 깃발은 대화 속의 flag 가 켠다"""
    for npc, ts in book(name).items():
        for tid, (t, *_) in ts.items():
            if "label" in t and npc in cast:
                label, flag = words(t["label"], lang), t["unlock"]["flag"]
                cast[npc]["topics"].append({"id": tid, "label": label, "prompt": label, "unlock": t["unlock"], "when": [f"flag:{flag}"], "lines": []})
    return cast


class Talk:
    """한 사람의 한 화제. holds 는 조건을 보는 함수 (사건마다 다르다)"""

    def __init__(self, name: str, s: GameState, npc: str, topic: str | None, holds):
        self.s, self.holds, self.key, self.data = s, holds, None, None
        for i, t in enumerate(book(name).get(npc, {}).get(topic, [])):
            if holds(t.get("when")):
                self.key, self.data = f"{npc}.{topic}.{i}", t
                break
        self.over = self.key in s.flags.get("woven", [])

    def __bool__(self) -> bool:
        """지금 이 화제를 고르면 여기 적힌 말이 나오나"""
        return bool(self.data) and (not self.over or "again" in self.data)

    @property
    def fresh(self) -> bool:
        return bool(self.data) and not self.over

    def waits(self, reply: int) -> bool:
        """지금 이 대답을 기다리고 있나"""
        at = self.s.flags.get("weave", {})
        return self.fresh and at.get("key") == self.key and 0 <= reply < len(self.data["lines"][at["at"]]["ask"])

    def step(self, reply: int | None, do) -> tuple[list[dict], list[str] | None]:
        """다음에 고를 데까지. do(줄) 은 fact · lie · told 를 원래 규칙으로 말하게 하고 화면에 보낼 줄들을 준다.
        돌려주는 것: 줄들과, 고를 말들 (대화가 끝났으면 None)"""
        s, rows = self.s, []

        def play(lines):
            for l in lines:
                if not self.holds(l.get("when")):
                    continue
                if "flag" in l:
                    s.flags[l["flag"]] = True
                if {"fact", "lie", "told"} & set(l):
                    rows.extend(do(l))
                elif text := words(l):
                    rows.append({"who": l.get("who", ""), "text": text, **({"face": l["face"]} if "face" in l else {})})
        if self.over:
            play(self.data["again"])
            return rows, None
        lines, at = self.data["lines"], 0
        if reply is not None:
            at = s.flags["weave"]["at"]
            opt = lines[at]["ask"][reply]
            rows.append({"who": "me", "text": words(opt), **({"face": opt["face"]} if "face" in opt else {})})
            play(opt.get("then", []))
            at += 1
        for i in range(at, len(lines)):
            if "ask" in lines[i] and self.holds(lines[i].get("when")):
                s.flags["weave"] = {"key": self.key, "at": i}
                return rows, [words(o) for o in lines[i]["ask"]]
            if "ask" not in lines[i]:
                play([lines[i]])
        s.flags.pop("weave", None)
        s.flags.setdefault("woven", []).append(self.key)
        return rows, None


def mark(rows: list[dict], name: str, s: GameState, npc: str, holds) -> list[dict]:
    """화제 목록에 talk 을 붙인다: 고르면 내가 먼저 말을 꺼내는 대화가 시작된다"""
    return [r | {"talk": True} if Talk(name, s, npc, r["id"], holds).fresh else r for r in rows]
