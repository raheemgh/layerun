"""The three commands: what each asks for, accepts, and returns when all else fails."""

import re
from dataclasses import dataclass
from typing import Callable

LABELS = ("order", "complaint", "question", "other")


@dataclass(frozen=True)
class Task:
    name: str
    keywords: tuple[str, ...]          # used by the router
    instruction: str                   # system prompt for a real model
    check: Callable[[dict], None]      # raises ValueError on a wrong shape
    fake: Callable[[str], dict]        # offline stand-in for a model
    default: Callable[[str], dict]     # safe answer when the model keeps failing


def require_keys(data: dict, keys: set[str]) -> None:
    if set(data) != keys:
        raise ValueError(f"expected exactly the keys {sorted(keys)}")


# Summarize -------------------------------------------------------------------

def check_summary(data: dict) -> None:
    require_keys(data, {"summary"})
    summary = data["summary"]
    if not isinstance(summary, str) or not 0 < len(summary.strip()) <= 500:
        raise ValueError("summary must be a string of 1-500 characters")


def fake_summary(text: str) -> dict:
    first_sentence = re.split(r"(?<=[.!?])\s+", text.strip())[0]
    return {"summary": first_sentence[:200]}


def default_summary(text: str) -> dict:
    return {"summary": text.strip()[:200]}


# Classify --------------------------------------------------------------------

def check_label(data: dict) -> None:
    require_keys(data, {"label"})
    if data["label"] not in LABELS:
        raise ValueError(f"label must be one of {LABELS}")


FAKE_RULES = {  # checked in this order; the first match wins
    "complaint": r"\b(late|cold|wrong|missing|refund|broken)\b",
    "question": r"\?|\b(how|what|when|where|do you)\b",
    "order": r"\b(order|i want|i'd like|can i get|send me)\b",
}


def fake_label(text: str) -> dict:
    for label, pattern in FAKE_RULES.items():
        if re.search(pattern, text.lower()):
            return {"label": label}
    return {"label": "other"}


def default_label(text: str) -> dict:
    return {"label": "other"}


# Extract ---------------------------------------------------------------------

def check_order(data: dict) -> None:
    require_keys(data, {"customer", "phone", "items"})
    for key in ("customer", "phone"):
        if data[key] is not None and not isinstance(data[key], str):
            raise ValueError(f"{key} must be a string or null")
    if not isinstance(data["items"], list):
        raise ValueError("items must be a list")
    for item in data["items"]:
        ok = (
            isinstance(item, dict)
            and set(item) == {"name", "qty"}
            and isinstance(item["name"], str)
            and type(item["qty"]) is int  # isinstance() would also accept True
            and item["qty"] > 0
        )
        if not ok:
            raise ValueError("each item needs a string name and a positive integer qty")


def fake_order(text: str) -> dict:
    phone = re.search(r"\+?\d[\d -]{7,}\d", text)
    name = re.search(r"\b(?:[Mm]y name is|[Tt]his is|I am|I'm) ([A-Z][a-z]+)", text)
    rest = text.replace(phone.group(), " ") if phone else text
    pairs = re.findall(r"\b([1-9]\d?) ([A-Za-z]+)", rest)
    return {
        "customer": name.group(1) if name else None,
        "phone": phone.group() if phone else None,
        "items": [{"name": word, "qty": int(qty)} for qty, word in pairs],
    }


def default_order(text: str) -> dict:
    return {"customer": None, "phone": None, "items": []}


TASKS = {
    task.name: task
    for task in (
        Task(
            name="summarize",
            keywords=("summarize", "summarise", "summary", "shorten"),
            instruction=(
                "Summarize the user's text in at most two sentences. "
                'Reply with JSON only: {"summary": "..."}'
            ),
            check=check_summary,
            fake=fake_summary,
            default=default_summary,
        ),
        Task(
            name="classify",
            keywords=("classify", "categorize", "category", "label", "type", "kind"),
            instruction=(
                'Classify the customer message. Reply with JSON only: {"label": "..."} '
                f"where the label is one of: {', '.join(LABELS)}."
            ),
            check=check_label,
            fake=fake_label,
            default=default_label,
        ),
        Task(
            name="extract",
            keywords=("extract", "fields", "details", "json"),
            instruction=(
                "Extract the order from the message. Reply with JSON only: "
                '{"customer": string or null, "phone": string or null, '
                '"items": [{"name": string, "qty": integer}]}. '
                "Use null or [] for anything missing. Never invent a value."
            ),
            check=check_order,
            fake=fake_order,
            default=default_order,
        ),
    )
}
