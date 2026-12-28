"""게임 속 노트북 검색: 사내 문서와 지금까지 들은 증언을 VectorDB로 의미 검색한다."""
from .content import Content
from .memory import Memory, _bigrams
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


class Said:
    """들은 증언 찾기. 친 말과 뜻이 가까운 증언만 보여 준다. 서로 어긋난다는 귀띔은 하지 않는다: 견주는 건 플레이어 몫이다.

    증언은 판(state)에 적혀 있으므로 벡터DB에는 찾을 때 새것만 넣는다. 그래서 저장 칸을 불러와도 따로 옮길 것이 없다.
    """
    TOP = 3
    NEAR = 0.28            # 이보다 멀면 상관없는 말이다. '날씨' · '강아지' 는 0.16 아래, 맞는 말은 0.3 위로 나온다 (potion 모델로 잰 값)

    def __init__(self, content: Content, memory: Memory, embedder):
        self.people = content.characters | content.extras
        self.client, self.embedder = memory.client, embedder
        if "said" in [c.name for c in self.client.list_collections()]:
            self.client.delete_collection("said")          # 임베딩 모델이 바뀌어도 늘 맞게

    def find(self, state: GameState, query: str) -> list[dict]:
        if not state.testimonies:
            return []
        col = self.client.get_or_create_collection("said", metadata={"hnsw:space": "cosine"}, embedding_function=None)
        rows = {f"{state.sid}:{t.npc}:{t.id}": t for t in state.testimonies}
        there = set(col.get(ids=list(rows), include=[])["ids"])
        new = {k: self._line(t) for k, t in rows.items() if k not in there}
        if new:
            col.add(ids=list(new), documents=list(new.values()), embeddings=self.embedder.embed(list(new.values())),
                    metadatas=[{"sid": state.sid}] * len(new))
        res = col.query(query_embeddings=self.embedder.embed([query]), n_results=len(rows), where={"sid": state.sid})
        want, hits = _bigrams(query), []
        for i, line, dist in zip(res["ids"][0], res["documents"][0], res["distances"][0]):
            if i in rows:
                same = len(want & _bigrams(line)) / max(1, len(want))
                hits.append((1.0 - dist + 0.3 * same, i))
        return [{"id": rows[i].id, "npc": rows[i].npc, "name": self.people[rows[i].npc]["name"], "text": rows[i].text}
                for score, i in sorted(hits, reverse=True)[:self.TOP] if score >= self.NEAR]

    def _line(self, t) -> str:
        return f"{self.people[t.npc]['name']}: {t.text}"         # 이름으로도 찾게. 직업까지 넣으면 '퇴근'에 '야간 미화원'이 딸려 온다
