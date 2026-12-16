"""LLMProvider interface with LiteLLM and mock implementations; every call is budget-checked and logged."""
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from dotenv import load_dotenv

from .config import ROOT, model_settings
from .usage import check_budget, log_call

load_dotenv(ROOT / ".env")


@dataclass
class LLMResponse:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    tool_calls: list = field(default_factory=list)
    latency_ms: int = 0


class LLMProvider(ABC):
    def __init__(self, model: str, temperature: float | None = 0, role: str = "agent"):
        self.model, self.temperature, self.role = model, temperature, role

    def complete(self, messages, tools=None, *, role, stage, case_id=None) -> LLMResponse:
        check_budget()
        start = time.perf_counter()
        resp = self._call(messages, tools)
        resp.latency_ms = int((time.perf_counter() - start) * 1000)
        log_call({
            "model": resp.model, "role": role, "stage": stage, "case_id": case_id,
            "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
            "latency_ms": resp.latency_ms,
        })
        return resp

    @abstractmethod
    def _call(self, messages, tools) -> LLMResponse: ...


class MockProvider(LLMProvider):
    def _call(self, messages, tools):
        prompt_words = sum(len(str(m["content"]).split()) for m in messages)
        if self.role == "grader":
            text = '{"reason": "[mock] grader always fails", "score": 0, "pass": false}'
        else:
            text = "[mock] Sorry to hear about your order. Please contact the seller."
        return LLMResponse(text, "mock", prompt_words, len(text.split()))


class LiteLLMProvider(LLMProvider):
    def _call(self, messages, tools):
        import litellm

        kwargs = {"tools": tools} if tools else {}
        if self.temperature is not None:
            kwargs["temperature"] = self.temperature
        r = litellm.completion(model=self.model, messages=messages, **kwargs)
        msg = r.choices[0].message
        return LLMResponse(
            text=msg.content or "",
            model=self.model,
            input_tokens=r.usage.prompt_tokens,
            output_tokens=r.usage.completion_tokens,
            tool_calls=list(msg.tool_calls or []),
        )


def get_provider(role: str) -> LLMProvider:
    s = model_settings(role)
    cls = MockProvider if s["model"] == "mock" else LiteLLMProvider
    return cls(s["model"], s.get("temperature", 0), role)
