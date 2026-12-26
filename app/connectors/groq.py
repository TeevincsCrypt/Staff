"""Groq chat completions, through a Custom API connector."""
import asyncio
import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from .. import config, log
from .base import Connector
from .gateway import ConnectorError

T = TypeVar("T", bound=BaseModel)


class Groq(Connector):
    async def check(self) -> str:
        models = (await self.request("GET", "/models", timeout=15)).json()["data"]
        available = {m["id"] for m in models}
        first = config.settings()["llm"]["strong"][0]
        return f"{first} is available" if first in available else f"{first} is missing; using a fallback model"

    async def _chat(self, model: str, messages: list[dict], max_tokens: int) -> str:
        body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0.4,
                "response_format": {"type": "json_object"}}
        if "gpt-oss" in model:
            body["reasoning_effort"] = "low"
        data = (await self.request("POST", "/chat/completions", json=body, timeout=90)).json()
        choice = data["choices"][0]
        if choice.get("finish_reason") == "length":
            raise ConnectorError("upstream", f"{model} ran out of room before finishing.")
        return choice["message"]["content"] or ""

    async def complete(self, system: str, user: str, shape: type[T], *, tier: str = "strong",
                       max_tokens: int = 2000) -> tuple[T, str]:
        """Return a validated object and the model that produced it.

        A rate-limited model is retried once if the wait is short, then the next one is used.
        """
        schema = json.dumps(shape.model_json_schema(), separators=(",", ":"))
        base = [{"role": "system", "content": f"{system}\n\nReply with one JSON object matching this schema:\n{schema}"},
                {"role": "user", "content": user}]
        options = config.settings()["llm"]
        last: Exception | None = None
        for model in options[tier]:
            messages, waited, repaired = list(base), False, False
            while True:
                try:
                    text = await self._chat(model, messages, max_tokens)
                    return shape.model_validate_json(extract_json(text)), model
                except ValidationError as exc:
                    last = ConnectorError("upstream", f"{model} returned an invalid answer.")
                    if repaired:
                        break
                    repaired = True
                    problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:5])
                    messages = [*base, {"role": "user", "content": f"Your last answer was invalid ({problems}). Answer again."}]
                except ConnectorError as exc:
                    if exc.kind in ("unavailable", "restricted"):
                        raise
                    last = exc
                    wait = exc.retry_after or 0
                    if exc.kind == "rate_limited" and not waited and 0 < wait <= options["max_wait_seconds"]:
                        waited = True
                        log.info("llm_rate_limited", model=model, wait=wait)
                        await asyncio.sleep(wait + 0.5)
                        continue
                    break
            log.info("llm_fallback", model=model, reason=str(last))
        raise last or ConnectorError("unavailable", "No language model is configured.")


def extract_json(text: str) -> str:
    # Models like typographic hyphens and narrow spaces that people never type and that break quote checks.
    text = re.sub("[\u2010\u2011\u2012]", "-", re.sub("[\u00a0\u2009\u202f]", " ", text))
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    start, end = text.find("{"), text.rfind("}")
    return text[start:end + 1] if start >= 0 else text
