"""공개 게임에서 진짜 AI 를 켤 때의 하루 제한 (server.py). 링크를 아는 아무나 들어와 주인의 키로 돈을 쓰기 때문이다.

AI 를 부를 때마다 먼저 센다. 한 사람이 하루 AI_DAY_ONE 번, 모두 합쳐 AI_DAY_ALL 번을 넘으면 그날은 정해진 대사로 답한다. 한국 시각 밤 12시에 다시 찬다.
쿠키를 지우면 한 사람 몫은 다시 차므로, 돈을 막는 것은 모두 합친 수와 Claude Console 의 월 한도다.
"""
import os
from collections import defaultdict

from .llm import ClaudeLLM, Health, LLMError

ONE, ALL = int(os.getenv("AI_DAY_ONE") or 300), int(os.getenv("AI_DAY_ALL") or 2000)


class EachHealth(Health):
    """사람마다 따로 적는 Health. 한 사람이 제 몫을 다 썼다고 남의 화면까지 끊긴 것으로 나오지 않게"""

    def __init__(self, llm):
        self.llm, self.seen = llm, defaultdict(lambda: ("ready", None))
        super().__init__(llm)

    def _put(self, k: int, v) -> None:
        at = list(self.seen[self.llm.who()])
        at[k] = v
        self.seen[self.llm.who()] = tuple(at)

    state = property(lambda self: self.seen[self.llm.who()][0], lambda self, v: self._put(0, v))
    why = property(lambda self: self.seen[self.llm.who()][1], lambda self, v: self._put(1, v))


class LimitedLLM(ClaudeLLM):
    """spend(누구) → 한 번 더 적고 오늘 몇 번째인지. "*" 는 모두 합친 수다. 못 세면 부르지 않는다"""
    health = EachHealth

    def __init__(self, spend, who, model: str | None = None):
        super().__init__(model)
        self.spend, self.who = spend, who

    def _call(self, send, model: str | None = None, **kw):
        try:
            over = self.spend(self.who() or "?") > ONE or self.spend("*") > ALL      # 제 몫을 넘긴 부름은 모두의 몫에서 빼지 않는다
        except Exception as e:
            raise LLMError(f"limit: {e!r}") from e
        if over:
            raise LLMError("limit")
        return super()._call(send, model, **kw)
