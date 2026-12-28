"""게임 속 노트북 검색: 사내 문서를 VectorDB로 의미 검색한다."""
from .content import Content
from .memory import Memory
from .state import GameState

TOP_K = 6


def is_open(doc: dict, state: GameState) -> bool:
    if not doc["locked"]:
        return True
    if doc["unlock"] == "warrant":
        return doc["id"] in state.warrants
    if doc["unlock"] == "server":
        return bool(state.flags.get("server_open"))
    return False


def brief(d: dict, state: GameState) -> dict:
    opened = is_open(d, state)
    return {"id": d["id"], "title": d["title"], "type": d["type"], "date": d.get("date"),
            "locked": not opened, "unlock": None if opened else d["unlock"],
            "snippet": d["body"].split("\n")[0][:60] if opened else "🔒 열람 권한이 필요합니다"}


def related(content: Content, state: GameState, doc: dict) -> list[dict]:
    """문서 아래 '관련 문서'. 깊은 문서(deep)는 검색에는 안 뜨고 여기서만 이어진다."""
    return [brief(content.doc(i), state) for i in doc.get("links", [])]


def is_free(content: Content, query: str) -> bool:
    """문서 속 링크 낱말을 따라간 검색이면 횟수를 쓰지 않는다."""
    return any(g["q"] == query for g in content.glossary)


def search(content: Content, memory: Memory, state: GameState, query: str) -> list[dict]:
    out = []
    for hit in memory.search_docs(query, k=TOP_K + 2):
        d = content.doc(hit["id"])
        if d.get("deep"):
            continue
        opened = is_open(d, state)
        out.append(brief(d, state) | {"score": hit["score"]})
    return out[:TOP_K]
