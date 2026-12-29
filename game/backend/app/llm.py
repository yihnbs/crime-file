"""NPC 대사 생성기. 키가 있으면 Claude, 없으면 대본(mock)."""
import os
from dataclasses import dataclass, field
from typing import Literal

import anthropic
from pydantic import BaseModel

from .lang import tr

DEFAULT_MODEL = "claude-opus-5-5"


class NpcReply(BaseModel):
    action: Literal["answer", "deflect", "lie", "admit", "silent"]
    line: str
    emotion: str
    trust_delta: int
    suspicion_delta: int
    reveals: list[str]
    thought: str


class Verdict(BaseModel):
    """직접 쓴 까닭이 정해 둔 정답과 뜻이 같은가 (app/duel.py)"""
    verdict: Literal["right", "near", "wrong"]


class Pick(BaseModel):
    """여러 갈래 가운데 하나의 id"""
    pick: str


class LLMError(Exception):
    pass


WHY = ("network", "rate", "api 401", "api 403", "api 400", "api 5")          # 까닭. 글은 server.json 의 ai.* 에 있다


class Health:
    """AI 가 지금 대답하고 있나. 화면에 보여 줄 것만 담는다 (키나 오류 원문은 내보내지 않는다).

    off 꺼짐(대본만) · ready 켜져 있고 아직 안 불러 봄 · on 마지막 부름이 됐음 · lost 마지막 부름이 안 됐음
    """

    def __init__(self, llm):
        self.on = getattr(llm, "name", "") != "mock"
        self.model = getattr(llm, "model", None)
        self.state, self.why = ("ready" if self.on else "off"), None

    def ok(self) -> None:
        if self.on:
            self.state, self.why = "on", None

    def lost(self, e: Exception) -> None:
        self.state, self.why = "lost", next((k for k in WHY if str(e).startswith(k)), "none")

    def public(self) -> dict:
        return {"state": self.state, "model": self.model, "why": self.why and tr(f"ai.{self.why}")}


@dataclass
class TurnSpec:
    """LLM에 넘기는 한 턴. Claude는 system/prompt를, mock은 구조화된 필드를 쓴다."""
    system: str
    prompt: str
    scripted: dict
    must_claim: str | None = None
    must_admit: dict | None = None      # {"id", "text"}
    topic_facts: list[dict] = field(default_factory=list)
    is_greeting: bool = False


class ClaudeLLM:
    name = "claude"

    def __init__(self, model: str | None = None):
        self.model = model or os.getenv("WHITEOUT_MODEL") or DEFAULT_MODEL
        self.client = anthropic.Anthropic(timeout=30.0, max_retries=1)     # 기본값은 10분이라 끊기면 게임이 멈춘 것처럼 보인다

    def _ask(self, system: str, prompt: str, shape: type[BaseModel], max_tokens: int):
        # 서버 쪽 거절 대체(fallbacks)는 Opus/Sonnet/Fable만 된다. Haiku는 빼고 보낸다.
        extra = {}
        if not self.model.startswith("claude-haiku"):
            extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        try:
            resp = self.client.beta.messages.parse(
                model=self.model,
                max_tokens=max_tokens,
                **extra,
                output_config={"effort": "low"},
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": prompt}],
                output_format=shape,
            )
        except anthropic.APIConnectionError as e:
            raise LLMError(f"network: {e}") from e
        except anthropic.RateLimitError as e:
            raise LLMError("rate limited") from e
        except anthropic.APIStatusError as e:
            raise LLMError(f"api {e.status_code}: {e.message}") from e
        if resp.stop_reason == "refusal":
            raise LLMError("refusal")
        if resp.parsed_output is None:
            raise LLMError(f"no parsed output (stop_reason={resp.stop_reason})")
        return resp.parsed_output

    def reply(self, spec: TurnSpec) -> NpcReply:
        return self._ask(spec.system, spec.prompt, NpcReply, 4000)

    def choose(self, system: str, prompt: str, shape: type[BaseModel]):
        """글을 짓지 않고 정해 둔 것 가운데 하나를 고르게 한다 (Verdict, Pick)"""
        return self._ask(system, prompt, shape, 2000)


class MockLLM:
    """API 없이 돌아가는 결정적 응답. 화면 개발과 테스트용."""
    name = "mock"

    def reply(self, spec: TurnSpec) -> NpcReply:
        s = spec.scripted
        if spec.must_admit:
            return NpcReply(action="admit", line=spec.must_admit["text"], emotion="sweat", trust_delta=-2,
                            suspicion_delta=8, reveals=[spec.must_admit["id"]], thought="(mock) 인정")
        if spec.must_claim:
            return NpcReply(action="lie", line=spec.must_claim, emotion="normal", trust_delta=0,
                            suspicion_delta=0, reveals=[], thought="(mock) 준비한 주장")
        if spec.is_greeting:
            return NpcReply(action="answer", line=s["greeting"], emotion="normal", trust_delta=0,
                            suspicion_delta=0, reveals=[], thought="(mock) 인사")
        if spec.topic_facts:
            f = spec.topic_facts[0]
            return NpcReply(action="answer", line=f["text"], emotion="normal", trust_delta=2,
                            suspicion_delta=0, reveals=[f["id"]], thought="(mock) 사실 전달")
        return NpcReply(action="deflect", line=s["deflect"], emotion="normal", trust_delta=0,
                        suspicion_delta=1, reveals=[], thought="(mock) 회피")


def get_llm():
    mode = (os.getenv("LLM_MODE") or "auto").lower()
    if mode == "mock":
        return MockLLM()
    if mode == "claude" or os.getenv("ANTHROPIC_API_KEY"):
        return ClaudeLLM()
    return MockLLM()
