"""꺼낼 얘기. 물음을 짧은 낱말로 보여 주고, 방금 들은 대답에서 걸리는 낱말을 하나둘 더 붙인다. 글은 content/dig.json.

낱말은 그 사람이 정말 한 말에서만 나온다. 거짓말인지, 중요한지는 안 알려 준다. 누르면 내가 직접 친 말과 똑같이 묻는다.
스스로 답하는 AI 가 있을 때만 붙는다. 정해진 대사에는 이어 물을 답이 없다. 한국어만.
"""
import re

from .lang import BASE, now, read

MOST = 2


def word(label: str) -> dict:
    """물음 단추에 보일 짧은 낱말. 이미 짧으면 그대로 둔다"""
    short = read("dig")["words"].get(label) if now.get() == BASE else None
    return {"word": short} if short else {}


def found(case: str, npc: str, said: str) -> list[dict]:
    """방금 한 말에 나온 낱말. [{word: 그 사람이 한 그대로, say: 누르면 내가 하는 말, show: 단추에 적을 글}]"""
    if now.get() != BASE:
        return []
    d, got = read("dig")[case], []
    for find, say, *show in [*d["own"].get(npc, []), *d["all"], *(p for n, p in d["people"].items() if n != npc)]:
        if (m := re.search(find, said)) and not any(m[0] in g["word"] or g["word"] in m[0] for g in got):
            kind, _, close = say.partition("|")      # 존댓말|반말. 말을 놓는 사이(close)에는 반말로 묻는다
            got.append({"word": m[0], "say": close if close and npc in d.get("close", []) else kind, "show": show[0] if show else m[0]})
    return got[:MOST]
