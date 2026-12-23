"""LLMProvider interface with LiteLLM and mock implementations; real calls are cached, budget-checked and logged."""
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field

from dotenv import load_dotenv

from . import cache
from .config import ROOT, model_settings
from .usage import check_budget, log_call

load_dotenv(ROOT / ".env")

EXTRA_PARAMS = ("reasoning_effort", "timeout")


@dataclass
class LLMResponse:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    tool_calls: list = field(default_factory=list)
    latency_ms: int = 0
    cached: bool = False


class LLMProvider(ABC):
    def __init__(self, model: str, temperature: float | None = 0, role: str = "agent", **params):
        self.model, self.temperature, self.role = model, temperature, role
        self.params = {k: v for k, v in params.items() if k in EXTRA_PARAMS and v is not None}

    def complete(self, messages, tools=None, *, role, stage, case_id=None, tool_choice=None) -> LLMResponse:
        use_cache = cache.enabled() and self.model != "mock"
        extra = {"tool_choice": tool_choice} if tool_choice else {}
        key = cache.make_key(self.model, {"temperature": self.temperature, **self.params, **extra}, messages, tools)
        hit = cache.get(key) if use_cache else None
        if hit:
            resp = LLMResponse(**{**hit, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0, "cached": True})
        else:
            check_budget(role)
            start = time.perf_counter()
            try:
                resp = self._call(messages, tools, **extra)
            except Exception as e:  # log failures too: the provider may still count them against its quota
                log_call({"model": self.model, "role": role, "stage": stage, "case_id": case_id,
                          "input_tokens": 0, "output_tokens": 0, "cached": False,
                          "latency_ms": int((time.perf_counter() - start) * 1000), "error": type(e).__name__})
                raise
            resp.latency_ms = int((time.perf_counter() - start) * 1000)
            if use_cache and (resp.text or resp.tool_calls):
                cache.put(key, asdict(resp))
        log_call({
            "model": resp.model, "role": role, "stage": stage, "case_id": case_id,
            "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
            "latency_ms": resp.latency_ms, "cached": resp.cached,
        })
        return resp

    @abstractmethod
    def _call(self, messages, tools, tool_choice=None) -> LLMResponse: ...


class MockProvider(LLMProvider):
    def _call(self, messages, tools, tool_choice=None):
        prompt_words = sum(len(str(m["content"]).split()) for m in messages)
        if self.role == "grader":
            text = '{"reason": "[mock] grader always fails", "score": 0, "pass": false}'
        elif tools:  # scripted v1 loop: classify, then lookup, then answer
            done = sum(1 for m in messages if m["role"] == "tool")
            script = [("classify_complaint", '{"category": "late_or_no_delivery"}'),
                      ("lookup_consumer_rights", '{"category": "late_or_no_delivery"}')]
            if done < len(script):
                name, args = script[done]
                call = {"id": f"mock-{done}", "type": "function", "function": {"name": name, "arguments": args}}
                return LLMResponse("", "mock", prompt_words, 5, tool_calls=[call])
            text = "[mock] Anything else I can help with?"
        elif "JSON object" in str(messages[0]["content"]):  # v1 friendly parts
            text = '{"opening": "[mock] Sorry to hear about your order.", "entries": [], "tips": ["Keep your order receipt."], "not_covered": [], "remedy": "unstated"}'
        else:
            text = "[mock] Sorry to hear about your order. Please contact the seller."
        return LLMResponse(text, "mock", prompt_words, len(text.split()))


class LiteLLMProvider(LLMProvider):
    def _call(self, messages, tools, tool_choice=None):
        import litellm

        litellm.suppress_debug_info = True  # no "Give Feedback" lines in the chat

        kwargs = dict(self.params)
        if tools:
            kwargs["tools"] = tools
        if tool_choice:
            kwargs["tool_choice"] = tool_choice
        if self.temperature is not None:
            kwargs["temperature"] = self.temperature
        r = litellm.completion(model=self.model, messages=messages, **kwargs)
        msg = r.choices[0].message
        return LLMResponse(
            text=msg.content or "",
            model=self.model,
            input_tokens=r.usage.prompt_tokens,
            output_tokens=r.usage.completion_tokens,
            tool_calls=[tc.model_dump() for tc in (msg.tool_calls or [])],
        )


def get_provider(role: str) -> LLMProvider:
    s = model_settings(role)
    cls = MockProvider if s["model"] == "mock" else LiteLLMProvider
    extra = {k: s.get(k) for k in EXTRA_PARAMS}
    return cls(s["model"], s.get("temperature", 0), role, **extra)
