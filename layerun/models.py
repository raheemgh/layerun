"""Layer 2: execute. Both models offer the same method: complete(task, text) -> str."""

import http.client
import json
import os
import urllib.request

from .tasks import Task

URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "openrouter/free"  # routes to free models only, so a run costs nothing
KEY_ENV = "LAYERUN_OPENROUTER_KEY"  # project-specific name: opting in is explicit


class ModelError(Exception):
    """No usable reply: network, HTTP or response-format failure."""


class FakeModel:
    """Offline stand-in built from hand-written rules. It is not AI."""

    name = "fake"

    def complete(self, task: Task, text: str) -> str:
        return json.dumps(task.fake(text))


class OpenRouterModel:
    name = "openrouter"

    def __init__(self, key: str) -> None:
        self.key = key

    def complete(self, task: Task, text: str) -> str:
        body = {
            "model": MODEL,
            "max_tokens": 2000,
            "messages": [
                {"role": "system", "content": task.instruction},
                {"role": "user", "content": text},
            ],
        }
        request = urllib.request.Request(
            URL,
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                content = json.load(response)["choices"][0]["message"]["content"]
        except (OSError, http.client.HTTPException, ValueError, LookupError, TypeError) as err:
            # Type and HTTP status only: an error message could echo the key.
            raise ModelError(f"{type(err).__name__} {getattr(err, 'code', '')}".strip()) from err
        if not isinstance(content, str):
            raise ModelError("the reply has no text")
        return content


def pick_model() -> FakeModel | OpenRouterModel:
    key = os.environ.get(KEY_ENV, "").strip()
    return OpenRouterModel(key) if key else FakeModel()
