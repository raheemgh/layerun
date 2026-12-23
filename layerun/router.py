"""Layer 1: decide which task an instruction asks for."""

import re

from .tasks import TASKS, Task


def route(instruction: str) -> Task:
    """Pick the task with the most keyword hits. Refuse rather than guess."""
    words = set(re.findall(r"[a-z]+", instruction.lower()))
    scores = {name: len(words & set(task.keywords)) for name, task in TASKS.items()}
    best = max(scores.values())
    winners = [name for name, score in scores.items() if score == best]
    if best == 0 or len(winners) > 1:
        raise LookupError(f"cannot route {instruction!r}; try one of: {', '.join(TASKS)}")
    return TASKS[winners[0]]
