# layerun

A small command runner that puts a language model behind plain, testable layers.

```text
instruction + text
  -> route      which task is this? (refuses if unsure)
  -> execute    fake model (default) or a free OpenRouter model
  -> validate   is the reply JSON of the expected shape?
  -> retry      one more try, then a safe default
  -> log        one JSON line per run, without the input or the result
```

## Quick start

No dependencies and no API key. Tested with Python 3.12.

```bash
python3 -m layerun summarize "The meeting moved to Monday. Please bring the budget."
python3 -m layerun classify "My pizza arrived cold and late"
python3 -m layerun extract "This is Sara. I want 2 burgers and 1 cola. Phone +971501234567"
python3 -m unittest
```

Output of the second command:

```json
{
  "task": "classify",
  "source": "fake",
  "attempts": 1,
  "fallback": false,
  "result": {
    "label": "complaint"
  }
}
```

## Using a real free model (optional)

```bash
export LAYERUN_OPENROUTER_KEY="your key"   # never commit it
python3 -m layerun classify "My pizza arrived cold and late"
```

Requests go to `openrouter/free`, which picks one of OpenRouter's free models.
Free models may log prompts, so do not send real customer data.

## Layout

| Layer | File |
|---|---|
| Route | `layerun/router.py` |
| Execute | `layerun/models.py` |
| Validate | `layerun/validate.py`, checks in `layerun/tasks.py` |
| Retry and fallback | `layerun/pipeline.py` |
| Log | `layerun/runlog.py` |

## Design choices

- The router is keyword based: no model call, same answer every time.
- The fake model is a handful of rules, not AI. It lets the whole pipeline run offline.
- The fallback does not guess (`other`, empty fields) and is marked `"fallback": true`.
  For summaries it returns the start of the original text.
- The log keeps metadata only.

## Limitations

- A shape check does not check truth: a well-formed answer can still be wrong.
- The router understands a few English words only.
- There is no back-off between retries.
- The tests mock the network; they do not exercise the live OpenRouter service.

## How this was built

I set the goal, scope and constraints. The code, tests and this README were written
by an AI assistant (Claude).
