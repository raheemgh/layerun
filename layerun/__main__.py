"""Command line: python -m layerun <instruction> <text>"""

import argparse
import json
import sys
import time
from pathlib import Path

from . import runlog
from .models import pick_model
from .pipeline import run
from .router import route


def main(argv: list[str] | None = None, log_path: Path = Path("runs.jsonl")) -> int:
    parser = argparse.ArgumentParser(prog="layerun", description="Run a text command.")
    parser.add_argument("instruction", help='for example "summarize", "classify" or "extract"')
    parser.add_argument("text", help="the text to work on")
    args = parser.parse_args(argv)
    if not args.text.strip():
        parser.error("text is empty")
    try:
        task = route(args.instruction)
    except LookupError as err:
        print(err, file=sys.stderr)
        return 2

    started = time.monotonic()
    outcome = run(task, args.text, pick_model())
    elapsed_ms = round((time.monotonic() - started) * 1000)
    runlog.append(log_path, outcome, len(args.text), elapsed_ms)

    report = {
        "task": outcome.task,
        "source": outcome.source,
        "attempts": outcome.attempts,
        "fallback": outcome.fallback,
        "result": outcome.result,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
