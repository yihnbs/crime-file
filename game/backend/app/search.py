"""게임 속 노트북 검색: 사내 문서와 지금까지 들은 증언을 VectorDB로 의미 검색한다."""
import re
from difflib import SequenceMatcher

from .content import Content
from .days import people
from .lang import again, packed, tr
from .memory import Memory, cosine, grams, tag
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
            "locked": not opened, "unlock": None if opened else d["unlock"], "kept": bool(opened and d.get("clue") in state.clues),
            "snippet": d["body"].split("\n")[0][:60 if packed() else 110] if opened else tr("search.locked")}


def related(content: Content, state: GameState, doc: dict) -> list[dict]:
    """문서 아래 '관련 문서'. 깊은 문서(deep)는 검색에는 안 뜨고 여기서만 이어진다."""
    return [brief(content.doc(i), state) for i in doc.get("links", [])]


def is_free(content: Content, state: GameState, query: str) -> bool:
    """문서 속 링크 낱말을 따라갔거나 오늘 이미 찾아본 말이면 횟수를 쓰지 않는다."""
    return query in state.flags.get("searched", []) or any(g["q"] == query for g in content.glossary)


def search(content: Content, memory: Memory, state: GameState, query: str, near: "Near | None" = None) -> list[dict]:
    """가까운 순서는 하이브리드 점수로, 상관이 있는지는 near 로 가린다. 상관없는 문서를 억지로 채워 넣지 않는다."""
    fit = near.docs(query) if near else None
    out = []
    for hit in memory.search_docs(query, k=len(content.docs)):
        d = content.doc(hit["id"])
        if not d or d.get("deep") or (fit is not None and d["id"] not in fit):
            continue
        out.append(brief(d, state) | {"score": hit["score"]})
    return out[:TOP_K]


def _jamo(text: str) -> str:
    """한글을 자모로 푼다. '츨입' 과 '출입' 은 한 획 차이다"""
    out = []
    for c in text:
        n = ord(c) - 0xAC00
        out += [f"a{n // 588}", f"b{n % 588 // 28}", *([f"c{n % 28}"] if n % 28 else [])] if 0 <= n < 11172 else [c]
    return out


class Near:
    """친 말과 정말 상관있는 문서. 말이 그대로 들어 있거나, 어느 한 줄과 뜻이 가까우면 상관있다.

    문서 검색의 모델은 'ㅋㅋㅋ' 도 메일과 0.46 이라고 해서, 짧은 낱말에 강한 모델로 줄마다 따로 잰다.
    """
    LINE = 0.42          # '차 번호' 0.48 · '야근' 0.49 는 맞고 '강아지' 0.29 · '피자' 0.22 는 아니다 (잰 값)
    TYPO = 0.8

    def __init__(self, content: Content, embedder):
        self.embedder = embedder
        self.tight = packed(content.lang)
        self.text = {d["id"]: self._flat(f'{d["title"]}\n{d["body"]}') for d in content.docs if not d.get("deep")}
        rows = [(d["id"], line) for d in content.docs if not d.get("deep") for line in (d["title"], *d["body"].split("\n")) if line.strip()]
        self.rows = list(zip([i for i, _ in rows], embedder.embed([line for _, line in rows])))
        self.words = sorted({g["q"] for g in content.glossary} | set(tr("search.words.list", content.lang)))

    def _flat(self, text: str) -> str:
        return text.replace(" ", "") if self.tight else text.lower()

    def docs(self, query: str) -> set[str]:
        if self.tight:
            words = [w for w in query.split() if len(w) > 1] or [query.replace(" ", "")]
            same = {i for i, t in self.text.items() if any(w in t for w in words)}
        else:                                      # 영어는 낱말이 시작하는 자리에서만. 'car' 가 'card' 는 몰라도 'scar' 에 걸리면 안 된다
            stems = grams(query, "en")
            same = {i for i, t in self.text.items() if any(re.search(rf"\b{re.escape(w)}", t) for w in stems)}
        v = self.embedder.embed([query])[0]
        return same | {i for i, line in self.rows if cosine(v, line) >= self.LINE}

    def meant(self, query: str) -> str | None:
        """잘못 친 말이면 그 말. 문서 속 밑줄 낱말 가운데 자모가 거의 같은 것"""
        q = _jamo(query.replace(" ", "").lower())
        score, word = max((SequenceMatcher(None, q, _jamo(w.replace(" ", "").lower()), autojunk=False).ratio(), w) for w in self.words)
        return word if score >= self.TYPO and word.lower() != query.lower() else None


class Said:
    """들은 증언 찾기. 친 말과 뜻이 가까운 증언만 보여 준다. 서로 어긋난다는 귀띔은 하지 않는다: 견주는 건 플레이어 몫이다.

    증언은 판(state)에 적혀 있으므로 벡터DB에는 찾을 때 새것만 넣는다. 그래서 저장 칸을 불러와도 따로 옮길 것이 없다.
    """
    TOP = 3
    NEAR = 0.28            # 이보다 멀면 상관없는 말이다. '날씨' · '강아지' 는 0.16 아래, 맞는 말은 0.3 위로 나온다 (potion 모델로 잰 값)

    def __init__(self, content: Content, memory: Memory, embedder):
        self.people = people(content)
        self.client, self.embedder = memory.client, embedder
        self.lang, self.shelf = content.lang, "said" + tag(content.lang)
        if self.shelf in [c.name for c in self.client.list_collections()]:
            self.client.delete_collection(self.shelf)         # 임베딩 모델이 바뀌어도 늘 맞게

    def find(self, state: GameState, query: str) -> list[dict]:
        if not state.testimonies or not re.search(r"[^\W_ㄱ-ㅎㅏ-ㅣ]", query):          # 'ㅁㄴㅇㄹ' 은 말이 아니다
            return []
        col = self.client.get_or_create_collection(self.shelf, metadata={"hnsw:space": "cosine"}, embedding_function=None)
        rows = {f"{state.sid}:{t.npc}:{t.id}": t for t in state.testimonies}
        there = set(col.get(ids=list(rows), include=[])["ids"])
        new = {k: self._line(t) for k, t in rows.items() if k not in there}
        if new:
            col.add(ids=list(new), documents=list(new.values()), embeddings=self.embedder.embed(list(new.values())),
                    metadatas=[{"sid": state.sid}] * len(new))
        res = col.query(query_embeddings=self.embedder.embed([query]), n_results=len(rows), where={"sid": state.sid})
        want, hits = grams(query, self.lang), []
        for i, line, dist in zip(res["ids"][0], res["documents"][0], res["distances"][0]):
            if i in rows:
                same = len(want & grams(line, self.lang)) / max(1, len(want))
                hits.append((1.0 - dist + 0.3 * same, i))
        return [{"id": rows[i].id, "npc": rows[i].npc, "name": self.people[rows[i].npc]["name"], "text": again(rows[i].text)}
                for score, i in sorted(hits, reverse=True)[:self.TOP] if score >= self.NEAR]

    def _line(self, t) -> str:
        return f"{self.people[t.npc]['name']}: {again(t.text)}"         # 이름으로도 찾게. 직업까지 넣으면 '퇴근'에 '야간 미화원'이 딸려 온다
