"""Gemini wrapper: fallback model and retry rules, with a fake Gemini client."""

from types import SimpleNamespace

import pytest
from google.genai import errors

from app.ai import llm
from app.ai.llm import ChatTurn, LLMError, stream_chat


def api_error(code: int) -> errors.APIError:
    return errors.APIError(code, {"error": {"code": code, "message": f"error {code}"}})


class FakeGemini:
    """Answers per (model, thinking off?) from a script; records every call."""

    def __init__(self, script):
        self.script = script
        self.calls = []
        self.models = SimpleNamespace(generate_content_stream=self.generate)

    def generate(self, model, contents, config):
        thinking_off = config.thinking_config is not None
        self.calls.append((model, thinking_off))
        result = self.script[(model, thinking_off)]
        if isinstance(result, Exception):
            raise result
        return iter([SimpleNamespace(text=result, usage_metadata=None)])


@pytest.fixture
def gemini(monkeypatch):
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "llm_provider", "gemini")
    monkeypatch.setattr(settings, "gemini_model", "main")
    monkeypatch.setattr(settings, "gemini_fallback_model", "lite")

    def install(script):
        fake = FakeGemini(script)
        monkeypatch.setattr(llm, "_gemini_client", lambda: fake)
        return fake

    return install


def answer(stream) -> str:
    return "".join(stream)


def test_main_model_answers(gemini):
    fake = gemini({("main", True): "Сайн уу"})
    stream = stream_chat("system", [ChatTurn("user", "hi")])
    assert answer(stream) == "Сайн уу"
    assert stream.model == "main"
    assert fake.calls == [("main", True)]


def test_busy_main_model_falls_back_to_lite(gemini):
    fake = gemini({("main", True): api_error(503), ("lite", True): "Lite хариулт"})
    stream = stream_chat("system", [ChatTurn("user", "hi")])
    assert answer(stream) == "Lite хариулт"
    assert stream.model == "lite"
    assert fake.calls == [("main", True), ("lite", True)]


def test_model_rejecting_thinking_off_is_retried_with_defaults(gemini):
    # Seen in testing: the -lite model answered 400 "invalid argument".
    fake = gemini(
        {
            ("main", True): api_error(429),
            ("lite", True): api_error(400),
            ("lite", False): "OK",
        }
    )
    assert answer(stream_chat("system", [ChatTurn("user", "hi")])) == "OK"
    assert fake.calls == [("main", True), ("lite", True), ("lite", False)]


def test_everything_busy_raises_llm_error(gemini):
    gemini({("main", True): api_error(503), ("lite", True): api_error(429)})
    with pytest.raises(LLMError, match="429"):
        answer(stream_chat("system", [ChatTurn("user", "hi")]))


def test_other_errors_are_not_retried(gemini):
    fake = gemini({("main", True): api_error(403)})
    with pytest.raises(LLMError, match="403"):
        answer(stream_chat("system", [ChatTurn("user", "hi")]))
    assert fake.calls == [("main", True)]
