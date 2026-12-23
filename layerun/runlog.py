"""Layer 5: one JSON line per run. The input and the result are never written."""

import json
import time
from pathlib import Path

from .pipeline import Outcome


def append(path: Path, outcome: Outcome, input_chars: int, ms: int) -> None:
    entry = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "task": outcome.task,
        "source": outcome.source,
        "attempts": outcome.attempts,
        "errors": outcome.errors,
        "input_chars": input_chars,
        "ms": ms,
    }
    with path.open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")
