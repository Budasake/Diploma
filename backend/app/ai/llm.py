"""
The LLM — step 5 of the answer router, used only when no cheaper step could answer.

The rest of the app only calls `stream_chat()`, so the provider can be switched
in `.env` (LLM_PROVIDER) without touching the router. Gemini is implemented now;
others (Ollama for a local model, Claude) can be added as another branch.

Gemini settings:
- "thinking" is turned off (thinking_budget=0): measured on gemini-3.5-flash, it
  made answers ~3x slower and used the output budget on hidden reasoning.
- If the main model is busy (HTTP 503/429) before it has written anything, the
  fallback model is tried once.
"""

from collections.abc import Iterator
from dataclasses import dataclass

from app.core.config import get_settings


class LLMError(Exception):
    """The LLM could not answer (busy, quota used up, network, not configured)."""


@dataclass
class ChatTurn:
    role: str  # "user" or "assistant"
    text: str


@dataclass
class LLMStream:
    """Iterate to get pieces of the answer; afterwards `model` and token counts are set."""

    pieces: Iterator[str]
    model: str = ""
    prompt_tokens: int | None = None
    output_tokens: int | None = None

    def __iter__(self) -> Iterator[str]:
        yield from self.pieces


def stream_chat(system: str, turns: list[ChatTurn]) -> LLMStream:
    provider = get_settings().llm_provider
    if provider == "gemini":
        return _gemini_stream(system, turns)
    raise LLMError(f"LLM provider '{provider}' is not implemented")


@dataclass
class LLMResult:
    text: str
    model: str
    prompt_tokens: int | None
    output_tokens: int | None


def generate_json(
    system: str, prompt: str, schema: dict | None = None, max_output_tokens: int = 8192
) -> LLMResult:
    """One long answer as JSON (M4 drafts). Not shown live, so it is simply collected.

    Uses the same model plan (fallback, retry) as the chat, with JSON output mode
    and a longer time limit: drafts are much longer than a chat answer. `schema`
    (JSON Schema) makes the model return exactly that shape — without it, Gemini
    once wrapped the object in a list."""
    provider = get_settings().llm_provider
    if provider != "gemini":
        raise LLMError(f"LLM provider '{provider}' is not implemented")
    stream = _gemini_stream(
        system,
        [ChatTurn("user", prompt)],
        json_mode=True,
        json_schema=schema,
        max_output_tokens=max_output_tokens,
        timeout_seconds=get_settings().draft_timeout_seconds,
    )
    text = "".join(stream)
    return LLMResult(text, stream.model, stream.prompt_tokens, stream.output_tokens)


# ---------- Gemini ----------

_client = None


def _gemini_client():
    global _client
    if _client is None:
        from google import genai
        from google.genai import types

        settings = get_settings()
        if settings.gemini_api_key is None:
            raise LLMError("GEMINI_API_KEY is not set")
        _client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(
                timeout=settings.llm_timeout_seconds * 1000,
                retry_options=types.HttpRetryOptions(attempts=1),  # we retry ourselves
            ),
        )
    return _client


def _gemini_stream(
    system: str,
    turns: list[ChatTurn],
    *,
    json_mode: bool = False,
    json_schema: dict | None = None,
    max_output_tokens: int = 2000,  # room for a list, a small table or diagram
    timeout_seconds: int | None = None,
) -> LLMStream:
    from google.genai import errors, types

    settings = get_settings()
    client = _gemini_client()
    contents = [
        types.Content(
            role="model" if t.role == "assistant" else "user",
            parts=[types.Part(text=t.text)],
        )
        for t in turns
    ]

    def config(thinking_off: bool):
        return types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.2,  # low = sticks to the sources, less "creative"
            max_output_tokens=max_output_tokens,
            thinking_config=types.ThinkingConfig(thinking_budget=0) if thinking_off else None,
            response_mime_type="application/json" if json_mode else None,
            response_json_schema=json_schema,
            http_options=(
                types.HttpOptions(timeout=timeout_seconds * 1000) if timeout_seconds else None
            ),
        )

    stream = LLMStream(pieces=iter(()))

    def pieces() -> Iterator[str]:
        # Plan: main model, then the fallback. A model that rejects "thinking off"
        # with 400 (seen with the -lite model) is retried once with default settings.
        plan = [(m, True) for m in (settings.gemini_model, settings.gemini_fallback_model) if m]
        last_error = "no Gemini model configured"
        while plan:
            model, thinking_off = plan.pop(0)
            wrote_anything = False
            try:
                stream.model = model
                for chunk in client.models.generate_content_stream(
                    model=model, contents=contents, config=config(thinking_off)
                ):
                    if chunk.usage_metadata:
                        stream.prompt_tokens = chunk.usage_metadata.prompt_token_count
                        stream.output_tokens = chunk.usage_metadata.candidates_token_count
                    if chunk.text:
                        wrote_anything = True
                        yield chunk.text
                return
            except errors.APIError as exc:
                last_error = f"gemini {exc.code} ({model}): {exc.message}"
                if wrote_anything:
                    raise LLMError(last_error) from exc
                if exc.code == 400 and thinking_off:
                    plan.insert(0, (model, False))  # same model, without "thinking off"
                elif exc.code not in (429, 503):
                    raise LLMError(last_error) from exc
                # busy / quota: go on to the next model in the plan
            except Exception as exc:  # network errors, timeouts
                last_error = f"gemini ({model}): {type(exc).__name__}: {exc}"
                if wrote_anything:
                    raise LLMError(last_error) from exc
        raise LLMError(last_error)

    stream.pieces = pieces()
    return stream
