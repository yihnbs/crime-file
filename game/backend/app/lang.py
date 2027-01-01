"""언어. 화면에 나가는 글은 모두 content/lang/<언어>/ 에 있고, 여기서 골라 준다.

- 사건의 사실(누가 범인인지, 무엇이 무엇을 깨는지, 숫자)은 content/*.json 한 군데에만 있다. 글이 들어갈 자리는 "@" 이고
  그 자리의 주소("sua.facts.sua_night.text")가 언어 파일의 키다. 그래서 어느 언어로 해도 같은 사건이다.
- 찾는 순서: 고른 언어 → 영어 → 한국어(원본). 폴더를 더하면 언어가 하나 는다.
- 요청마다 X-Lang 머리글로 언어가 온다. 없으면 한국어다.
"""
import json
import re
import threading
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path

CONTENT_DIR = Path(__file__).resolve().parent.parent / "content"
DIR = CONTENT_DIR / "lang"
BASE, SPARE = "ko", "en"                                  # 원본 / 번역이 빠졌을 때 대신 쓰는 말
LANGS = [BASE] + sorted(p.name for p in DIR.iterdir() if p.is_dir() and p.name != BASE)
PACKED = {"ko", "ja", "zh-CN", "zh-TW"}                   # 띄어쓰기로 낱말이 갈리지 않는 글. 글자 두 개씩 견준다
WHOLE = {"cues", "keywords", "motifs"}                    # 언어마다 개수가 다를 수 있는 목록. 통째로 한 값이다
HAN = re.compile(r"[぀-ヿ㐀-鿿]")      # 한국어나 영어 대사에 섞여 나온 한자와 일본 글자
CJK = re.compile(r"[぀-ヿ㐀-鿿가-힣]")

now: ContextVar[str] = ContextVar("lang", default=BASE)


def packed(lang: str | None = None) -> bool:
    return (lang or now.get()) in PACKED


@contextmanager
def using(lang: str):
    was = now.set(lang)
    try:
        yield
    finally:
        now.reset(was)


@lru_cache(maxsize=None)
def table(lang: str, name: str) -> dict:
    f = DIR / lang / f"{name}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def read(name: str):
    return json.loads((CONTENT_DIR / f"{name}.json").read_text(encoding="utf-8"))


def look(name: str, key: str, lang: str):
    for l in (lang, SPARE, BASE):
        if key in table(l, name):
            return table(l, name)[key]
    raise KeyError(f"{name}: {key}")


def tr(key: str, lang: str | None = None, **kw):
    """서버가 만드는 글 (server.json). 줄 목록은 이어 붙인다"""
    text = look("server", key, lang or now.get())
    if key.endswith(".list"):
        return text
    text = "\n".join(text) if isinstance(text, list) else text
    return text.format(**kw) if kw else text


def every(key: str) -> set[str]:
    """한 글의 모든 언어판. 저장된 판에는 다른 언어로 적힌 것이 섞여 있을 수 있다"""
    return {tr(key, l) for l in LANGS}


def fill(name: str, lang: str = BASE):
    """content/<name>.json 의 "@" 자리에 그 언어의 글을 채운다."""
    def put(o, path, key=None):
        if o == "@":
            if key == "keywords":           # 비밀을 가리키는 말은 모든 언어의 것을 다 본다. 영어로 하다가 한국어로 새어도 걸린다
                return list(dict.fromkeys(w for l in (lang, *LANGS) for w in table(l, name).get(path, [])))
            return look(name, path or "terms", lang)
        if isinstance(o, str) and path in table(lang, name):   # 글을 바로 적어 둔 자리(days.json)는 번역이 있으면 번역으로
            return table(lang, name)[path]
        if isinstance(o, dict):
            return {k: put(v, f"{path}.{k}" if path else k, k) for k, v in o.items()}
        if isinstance(o, list):
            ids = [v["id"] for v in o if isinstance(v, dict) and "id" in v]
            named = ids and len(set(ids)) == len(o)
            return [put(v, ".".join(filter(None, (path, v["id"] if named else str(i))))) for i, v in enumerate(o)]
        return o
    return put(read(name), "")


@lru_cache(maxsize=1)
def _known() -> dict:
    """써 둔 글 → 그 글의 주소. 어느 언어로 적힌 것이든 찾는다"""
    out = {}
    for l in LANGS:
        for f in sorted((DIR / l).rglob("*.json")):
            name = str(f.relative_to(DIR / l).with_suffix(""))
            for k, v in table(l, name).items():
                if isinstance(v, str):
                    out.setdefault(v, (name, k))
    return out


def again(text: str) -> str:
    """판에 적혀 있는 증언을 지금 언어로. 써 둔 글이 아니면 (옛 저장에만 있는 말) 그대로 둔다"""
    if text in _known():
        name, key = _known()[text]
        if text not in (look(name, key, now.get()),):
            return look(name, key, now.get())
    return text


class PerLang:
    """언어마다 하나씩 두는 것 (인물, 기억 DB, 에이전트). 처음 쓰일 때 만들고, 부르면 지금 언어의 것이 대답한다."""

    def __init__(self, make):
        self._make, self._made, self._lock = make, {}, threading.RLock()

    def _get(self):
        lang = now.get()
        if lang not in self._made:
            with self._lock:
                if lang not in self._made:
                    self._made[lang] = self._make(lang)
        return self._made[lang]

    def __getattr__(self, name):
        return getattr(self._get(), name)


class LangHeader:
    """요청의 X-Lang 을 읽는다. 아직 없는 언어면 영어로 답한다."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        want = next((v.decode("latin-1") for k, v in scope["headers"] if k == b"x-lang"), BASE)
        with using(want if want in LANGS else SPARE):
            await self.app(scope, receive, send)
