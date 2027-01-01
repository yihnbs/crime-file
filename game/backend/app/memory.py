"""VectorDB(ChromaDB): 인물별 기억 창고 + 사내 문서 창고.

기억 점수 = 0.6 × 관련성 + 0.2 × 감정 중요도 + 0.2 × (신념 일치도 × 신념 가중치)
신념 가중치가 큰 인물(예: 순자)은 자기가 믿는 쪽 기억이 먼저 떠오른다. (기획서 8장, 이 프로젝트의 설계)
"""
import hashlib
import math
import re
import uuid
from pathlib import Path

import chromadb

from .content import Content
from .lang import packed

MODEL_CACHE = Path(__file__).resolve().parents[1] / "data" / "model_cache"    # 기본 자리(임시 폴더)는 저절로 지워져서 매번 다시 받게 된다
MULTILINGUAL_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class FakeEmbedder:
    """테스트용: 글자 2-gram 해시. 같은 글자를 많이 공유할수록 가깝다."""

    dim = 256

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = [0.0] * self.dim
            s = t.replace(" ", "")
            for i in range(len(s) - 1):
                h = int(hashlib.md5(s[i:i + 2].encode()).hexdigest(), 16) % self.dim
                v[h] += 1.0
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / n for x in v])
        return out


class FastEmbedder:
    """fastembed 다국어 임베딩 (CPU, 처음 한 번 모델을 내려받는다)."""

    def __init__(self, model: str = MULTILINGUAL_MODEL, **options):
        from fastembed import TextEmbedding
        self.model = TextEmbedding(model_name=model, cache_dir=str(MODEL_CACHE), **options)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self.model.embed(texts)]


COMMON = frozenset("a an the and or but of in on at to for from by with as is are was were be been am i you he she it we they me my your his her its our their this that these those do did does have has had not no so if then there here what who when where how why just very about into out up down".split())


def _stem(word: str) -> str:
    """영어 낱말의 앞부분만. 'heaters' 와 'heating' 이 만나게 한다"""
    for end in ("ing", "ers", "ies", "ed", "er", "es", "s", "y"):
        if word.endswith(end) and len(word) - len(end) >= 3:
            return word[:-len(end)]
    return word


def grams(text: str, lang: str) -> set[str]:
    """글자 겹침을 재는 조각. 한글·일본어·중국어는 글자 두 개씩, 나머지는 낱말 (흔한 말은 뺀다)"""
    if not packed(lang):
        return {_stem(w) for w in re.findall(r"[^\W_]+", text.lower().replace("’", "'").replace("'s ", " ")) if w not in COMMON}
    words = [w for w in text.replace("\n", " ").split() if w]
    out = set()
    for w in words:
        out |= {w[i:i + 2] for i in range(len(w) - 1)} or {w}
    return out


def tag(lang: str) -> str:
    """언어마다 따로 두는 서랍의 꼬리표. 한국어는 예전 이름 그대로라 옛 저장도 그대로 열린다"""
    return "" if lang == "ko" else f"_{lang}"


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class Memory:
    guests: tuple = ()      # 이 사건의 인물 칸에는 없지만 서랍이 따로 있는 사람들: 마을 아홉 명 (app/village_minds.py)
    diary = None      # 놀면서 생긴 기억을 서버 밖에도 적어 두는 곳 (app/cloud.py). 서버가 여러 대이거나 자주 꺼질 때만 쓴다

    def __init__(self, content: Content, embedder, path: str | None = None, client=None):
        self.content = content
        self.embedder = embedder
        self.client = client or chromadb.PersistentClient(path=path) if path else chromadb.EphemeralClient()
        self._seed()

    def _col(self, name: str):
        return self.client.get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"},
                                                    embedding_function=None)

    @property
    def seed(self) -> str:
        """처음부터 있던 기억의 표시. 언어마다 따로다. 플레이하며 생긴 기억(판 번호)은 모든 언어가 같이 쓴다"""
        return "*" + tag(self.content.lang)

    def _seed_people(self) -> None:
        for nid, ch in self.content.characters.items():
            col = self._col(f"mem_{nid}")
            texts = [m["text"] for m in ch["memories"]]
            col.delete(where={"sid": self.seed})       # 처음 기억이 바뀌거나 줄어도 옛 기억이 남지 않게
            col.upsert(ids=[f"seed{tag(self.content.lang)}_{i}" for i in range(len(texts))], documents=texts,
                    embeddings=self.embedder.embed(texts),
                    metadatas=[{"importance": m["importance"], "belief_align": m["belief_align"], "sid": self.seed,
                                "gate": m.get("gate", "")}
                               for m in ch["memories"]])

    def _seed(self) -> None:
        self._seed_people()
        self.shelf = "docs" + tag(self.content.lang)
        if self.shelf in [c.name for c in self.client.list_collections()]:
            self.client.delete_collection(self.shelf)      # 문서 내용이 바뀌어도 늘 최신으로
        texts = [f'{d["title"]}\n{d["body"]}' for d in self.content.docs]
        self._col(self.shelf).add(ids=[d["id"] for d in self.content.docs], documents=texts,
                              embeddings=self.embedder.embed(texts),
                              metadatas=[{"type": d["type"]} for d in self.content.docs])

    def recall(self, npc_id: str, query: str, sid: str, belief_weight: float, k: int = 4,
               blocked: set[str] = frozenset(), swap: dict | None = None) -> list[dict]:
        """blocked: 아직 공개 기준이 안 된 사실 id. 그 사실에 묶인 기억은 떠올리지 않는다."""
        col = self._col(f"mem_{npc_id}")
        if self.diary:
            self._catch_up(col, npc_id, sid)
        res = col.query(query_embeddings=self.embedder.embed([query]), n_results=col.count(),      # 다 견준 뒤에 거른다. 몇 개만 가져오면 아직 못 떠올릴 기억이 자리를 차지해서 말해도 되는 기억이 밀려난다
                        where={"sid": {"$in": [self.seed, sid]}})
        scored = []
        for text, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
            rel = 1.0 - dist
            score = 0.6 * rel + 0.2 * meta["importance"] / 5 + 0.2 * meta["belief_align"] * belief_weight
            scored.append({"text": text, "score": round(score, 3), "gate": meta.get("gate", "")})
        scored = [m for m in scored if m["gate"] not in blocked]
        if swap:
            scored = [{**m, "text": swap.get(m["text"], m["text"])} for m in scored if swap.get(m["text"], "") is not None]
        scored.sort(key=lambda m: m["score"], reverse=True)
        return scored[:k]

    def remember(self, npc_id: str, sid: str, text: str, importance: int = 2) -> None:
        if self.diary:
            return self.diary.note(uuid.uuid4().hex, npc_id, sid, text, importance)
        self._col(f"mem_{npc_id}").add(ids=[uuid.uuid4().hex], documents=[text],
                                       embeddings=self.embedder.embed([text]),
                                       metadatas=[{"importance": importance, "belief_align": 0, "sid": sid}])

    def _catch_up(self, col, npc_id: str, sid: str) -> None:
        """다른 서버에서 생긴 기억까지, 이 서버에 아직 없는 것만 넣는다"""
        rows = {i: (text, importance) for i, text, importance in self.diary.notes(npc_id, sid)}
        there = set(col.get(ids=list(rows), include=[])["ids"]) if rows else set()
        new = [i for i in rows if i not in there]
        if new:
            col.upsert(ids=new, documents=[rows[i][0] for i in new], embeddings=self.embedder.embed([rows[i][0] for i in new]),
                       metadatas=[{"importance": rows[i][1], "belief_align": 0, "sid": sid} for i in new])

    def copy(self, old: str, new: str) -> None:
        """한 판에서 인물들이 새로 기억한 것을 다른 판으로 베낀다 (저장 칸)."""
        if self.diary:
            return self.diary.copy_notes(old, new)
        for nid in [*self.content.characters, *self.guests]:
            col = self._col(f"mem_{nid}")
            got = col.get(where={"sid": old}, include=["documents", "embeddings", "metadatas"])
            if got["ids"]:
                col.add(ids=[uuid.uuid4().hex for _ in got["ids"]], documents=got["documents"], embeddings=got["embeddings"],
                        metadatas=[{**m, "sid": new} for m in got["metadatas"]])

    def forget(self, sid: str) -> None:
        if self.diary:
            self.diary.drop_notes(sid)
        for nid in [*self.content.characters, *self.guests]:
            self._col(f"mem_{nid}").delete(where={"sid": sid})

    def search_docs(self, query: str, k: int = 6) -> list[dict]:
        """하이브리드 검색: 0.6 × 의미(벡터) 유사도 + 0.4 × 글자 겹침. 제목 겹침은 두 배로 친다."""
        col = self._col(self.shelf)
        res = col.query(query_embeddings=self.embedder.embed([query]), n_results=col.count())
        qgrams = grams(query, self.content.lang)
        hits = []
        for i, doc, dist in zip(res["ids"][0], res["documents"][0], res["distances"][0]):
            title, _, body = doc.partition("\n")
            lex = 0.0
            if qgrams:
                tg, bg = grams(title, self.content.lang), grams(body, self.content.lang)
                lex = min(1.0, sum(2 if g in tg else 1 if g in bg else 0 for g in qgrams) / len(qgrams))
            hits.append({"id": i, "score": round(0.6 * (1.0 - dist) + 0.4 * lex, 3)})
        hits.sort(key=lambda h: h["score"], reverse=True)
        return hits[:k]

    def near(self, query: str, rows: list, text, k: int) -> list:
        """rows 가운데 뜻이 query 에 가까운 순으로 k 개. text(row) 는 견줄 글"""
        if not rows:
            return []
        q, *vecs = self.embedder.embed([query] + [text(r) for r in rows])
        return [r for _, r in sorted(zip((-cosine(q, v) for v in vecs), rows), key=lambda p: p[0])[:k]]

    def classify(self, text: str, options: list[tuple[str, str]], threshold: float = 0.3) -> str | None:
        """직접 친 말이 어느 주제에 가까운지 (임베딩 유사도). options: [(id, 견줄 글)]. 글을 여러 개 견주려면 같은 id 를 여러 번 넣는다."""
        if not options:
            return None
        vecs = self.embedder.embed([text] + [o[1] for o in options])
        sims = [cosine(vecs[0], v) for v in vecs[1:]]
        best = max(range(len(sims)), key=lambda i: sims[i])
        return options[best][0] if sims[best] >= threshold else None
