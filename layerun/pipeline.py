"""Layer 4: retry a failed attempt, then fall back to a safe default."""

from dataclasses import dataclass, field

from .models import ModelError
from .tasks import Task
from .validate import validate

FALLBACK = "safe-default"


@dataclass
class Outcome:
    task: str
    source: str  # the model that answered, or FALLBACK
    attempts: int
    result: dict
    errors: list[str] = field(default_factory=list)

    @property
    def fallback(self) -> bool:
        return self.source == FALLBACK


def run(task: Task, text: str, model, attempts: int = 2) -> Outcome:
    errors = []
    for attempt in range(1, attempts + 1):
        try:
            result = validate(model.complete(task, text), task)
            return Outcome(task.name, model.name, attempt, result, errors)
        except (ModelError, ValueError) as err:
            errors.append(str(err))
    return Outcome(task.name, FALLBACK, attempts, task.default(text), errors)
