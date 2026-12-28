"""고정 콘텐츠(진실, 인물, 단서, 문서)를 읽는다. 사람이 쓰고 LLM은 바꾸지 않는다."""
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

CONTENT_DIR = Path(__file__).resolve().parent.parent / "content"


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

    def doc(self, doc_id: str) -> dict | None:
        return next((d for d in self.docs if d["id"] == doc_id), None)

    def lie(self, npc_id: str, lie_id: str) -> dict | None:
        return next((l for l in self.characters[npc_id]["lies"] if l["id"] == lie_id), None)

    def fact(self, npc_id: str, fact_id: str) -> dict | None:
        return next((f for f in self.characters[npc_id]["facts"] if f["id"] == fact_id), None)


def _read(name: str):
    return json.loads((CONTENT_DIR / name).read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_content() -> Content:
    return Content(
        characters=_read("characters.json"),
        clues=_read("clues.json"),
        objects=_read("objects.json"),
        docs=_read("docs.json"),
        scenes=_read("scenes.json"),
        glossary=_read("glossary.json"),
        extras=_read("extras.json"),
        places=_read("places.json"),
    )
