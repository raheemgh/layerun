"""Layer 3: turn a reply into data of the expected shape, or reject it."""

import json

from .tasks import Task


def validate(reply: str, task: Task) -> dict:
    text = reply.strip()
    if text.startswith("```"):  # models often wrap JSON in a code fence
        text = text.strip("`").removeprefix("json")
    data = json.loads(text)  # JSONDecodeError is a ValueError
    if not isinstance(data, dict):
        raise ValueError("the reply must be a JSON object")
    task.check(data)
    return data
