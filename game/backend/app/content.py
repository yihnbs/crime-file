"""고정 콘텐츠(진실, 인물, 단서, 문서)를 읽는다. 사람이 쓰고 LLM은 바꾸지 않는다."""
from dataclasses import dataclass, field
from functools import lru_cache

from . import weave
from .lang import BASE, CONTENT_DIR, fill  # noqa: F401  (CONTENT_DIR 은 다른 곳에서 여기서 가져다 쓴다)


@dataclass(frozen=True)
class Content:
    characters: dict
    clues: dict
    objects: dict
    docs: list
    scenes: dict
    glossary: list = ()   # 문서 속 링크가 되는 낱말 [{term, q}] — 누르면 무료 검색
    extras: dict = None   # 대본으로 말하는 조연 (경비원, 국밥집 사장 ...)
    places: dict = None   # 장소 {id: {name}}
    lang: str = BASE      # 어느 언어로 채운 것인가. 사실은 모든 언어가 같다
    days: dict = None     # 2일차부터 결말까지 (app/days.py). 비어 있으면 1일차에서 끝난다
    stage: dict = None    # 아래 셋은 days.py 가 그 순간의 내용을 만들 때만 채운다: 바뀐 자리 · 바뀐 물건 · 바꾸기 전의 내용
    marks: dict = field(default_factory=dict)
    raw: "Content | None" = None

    def doc(self, doc_id: str) -> dict | None:
        return next((d for d in self.docs if d["id"] == doc_id), None)

    def lie(self, npc_id: str, lie_id: str) -> dict | None:
        return next((l for l in self.characters[npc_id]["lies"] if l["id"] == lie_id), None)

    def fact(self, npc_id: str, fact_id: str) -> dict | None:
        return next((f for f in self.characters[npc_id]["facts"] if f["id"] == fact_id), None)


@lru_cache(maxsize=None)
def load_village(lang: str = BASE) -> Content:
    """「수상한 마을」. 처음부터 끝까지 정해진 대사라 AI 로 말하는 인물도, 찾아볼 문서도 없다"""
    put = {n: fill(f"village/{n}", lang) for n in ("clues", "objects", "extras", "places", "days")}
    from .jian import patch                 # jian.py 가 npc_agent 를 거쳐 여기를 부르므로 돌고 돌지 않게
    put["days"] = {**put["days"], "patches": [*put["days"]["patches"], patch()]}
    return Content(lang=lang, characters={}, docs=[], scenes={}, **put)


@lru_cache(maxsize=None)
def load_content(lang: str = BASE) -> Content:
    return Content(
        lang=lang,
        characters=weave.graft(fill("characters", lang), "talks", lang),
        clues=fill("clues", lang),
        objects=fill("objects", lang),
        docs=fill("docs", lang),
        scenes=fill("scenes", lang),
        glossary=fill("glossary", lang),
        extras=weave.graft(fill("extras", lang), "talks", lang),
        places=fill("places", lang),
        days=fill("days", lang),
    )
