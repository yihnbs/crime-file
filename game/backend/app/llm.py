"""NPC 대사 생성기. 키가 있으면 Claude, 없으면 대본(mock)."""
import os
import time
from dataclasses import dataclass, field
from typing import Literal

import anthropic
from pydantic import BaseModel

from .lang import tr

DEFAULT_MODEL = "claude-haiku-5-5"
KINDS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")      # 입력 · 출력 · 캐시 쓰기(5분) · 캐시 읽기
PRICES = {"claude-opus-5-5": (4, 20, 5, 0.2), "claude-sonnet-5-6": (2, 10, 2.5, 0.1), "claude-haiku-5-5": (0.1, 0.5, 0.125, 0.01)}               # Anthropic 공개 단가, $/100만 토큰. Haiku 는 프롬프트 10만 토큰 이하


class NpcReply(BaseModel):
    action: Literal["answer", "deflect", "lie", "admit", "silent"]
    line: str
    emotion: str
    trust_delta: int
    suspicion_delta: int
    reveals: list[str]
    thought: str


class LLMError(Exception):
    pass


class Slow(LLMError):
    """기다리기로 한 시간 안에 답이 안 왔다. 짧게만 기다리는 글(하루 끝의 한마디 등)에서는 AI 가 끊긴 것이 아니다"""


WHY = ("network", "rate", "limit", "api 401", "api 403", "api 400", "api 5")          # 까닭. 글은 server.json 의 ai.* 에 있다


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

    def _call(self, send, model: str | None = None, **kw):
        """부르고, 오류는 LLMError 하나로 바꾼다"""
        model, shape = model or self.model, kw.pop("shape", {})
        # 서버 쪽 거절 대체(fallbacks)는 Opus/Sonnet/Fable만 된다. Haiku는 빼고 보낸다.
        if not model.startswith("claude-haiku"):
            kw |= {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        try:
            for _ in range(2):
                resp = send(model=model, output_config={"effort": "low"} | shape, **kw)
                if resp.stop_reason != "schema_enforcement_failed":      # 답의 틀이 어긋났다. 한 번만 다시 부른다
                    break
        except anthropic.APITimeoutError as e:
            raise Slow(f"network: {e}") from e
        except anthropic.APIConnectionError as e:
            raise LLMError(f"network: {e}") from e
        except anthropic.RateLimitError as e:
            raise LLMError("rate limited") from e
        except anthropic.APIStatusError as e:
            raise LLMError(f"api {e.status_code}: {e.message}") from e
        if resp.stop_reason == "refusal":
            raise LLMError("refusal")
        return resp

    def reply(self, spec: TurnSpec) -> NpcReply:
        resp = self._call(self.client.beta.messages.parse, max_tokens=4000, output_format=NpcReply,
                          system=[{"type": "text", "text": spec.system, "cache_control": {"type": "ephemeral"}}],
                          messages=[{"role": "user", "content": spec.prompt}])
        if resp.parsed_output is None:
            raise LLMError(f"no parsed output (stop_reason={resp.stop_reason})")
        return resp.parsed_output

    def judge(self, system: str, prompt: str, shape: dict, wait: float) -> str:
        """정해진 모양(JSON)으로만 답하게 한다. wait 초까지만 기다린다"""
        resp = self._call(self.client.beta.messages.create, shape={"format": {"type": "json_schema", "schema": shape}}, max_tokens=3000, system=system, messages=[{"role": "user", "content": prompt}], timeout=wait / 2)
        return next(b.text for b in resp.content if b.type == "text")

    def say(self, system: str, prompt: str, wait: float) -> str:
        """짧은 글 하나. 늘 Haiku 가 쓴다. wait 초까지만 기다린다 (SDK 가 한 번 더 해 보므로 반씩)"""
        resp = self._call(self.client.beta.messages.create, model=DEFAULT_MODEL, max_tokens=1000, system=system, messages=[{"role": "user", "content": prompt}], timeout=wait / 2)
        return "".join(b.text for b in resp.content if b.type == "text").strip()

    def investigate(self, system: str | list, brief: str, tools: list[dict], use, done, turns: int, last: str, nudge: str | None = None,
                    until: float | None = None, watch=None) -> None:
        """도구를 스스로 골라 쓰며 여러 번 생각한다 (app/detective.py). use(이름, 인자) → (결과, 잘못 불렀나). done() 이 참이면 끝.
        turns 번 안에 못 끝내면 오류다. 마지막 차례 앞에서는 last 로 이제 정하라고 알린다.
        nudge 가 있으면, 도구 없이 글로만 답했을 때 그 말로 한 번 더 시킨다.
        until 은 이 시각(time.monotonic)까지만 기다린다는 뜻이고, watch(대답, 걸린 초) 는 대답이 올 때마다 부른다"""
        messages = [{"role": "user", "content": brief}]
        for i in range(turns):
            start = time.monotonic()
            if until and until - start < 1:
                raise LLMError("slow")
            limit = {"timeout": (until - start) / 2} if until else {}      # SDK 가 한 번 더 해 보므로 반씩
            resp = self._call(self.client.beta.messages.create, max_tokens=8000, cache_control={"type": "ephemeral"}, system=system, tools=tools, messages=messages, **limit)
            if watch:
                watch(resp, time.monotonic() - start)
            if nudge and resp.stop_reason == "end_turn" and i < turns - 1:
                messages += [*([{"role": "assistant", "content": resp.content}] if resp.content else []), {"role": "user", "content": nudge}]
                continue
            if resp.stop_reason != "tool_use":
                raise LLMError(f"no decision (stop_reason={resp.stop_reason})")
            results = []
            for b in resp.content:
                if b.type == "tool_use":
                    text, wrong = use(b.name, b.input)
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": text, "is_error": wrong})
            if done():
                return
            if i == turns - 2:
                results.append({"type": "text", "text": last})
            messages += [{"role": "assistant", "content": resp.content}, {"role": "user", "content": results}]
        raise LLMError("no decision")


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
