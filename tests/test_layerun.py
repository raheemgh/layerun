import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from layerun.__main__ import main
from layerun.models import KEY_ENV, MODEL, FakeModel, ModelError, OpenRouterModel, pick_model
from layerun.pipeline import run
from layerun.router import route
from layerun.tasks import TASKS
from layerun.validate import validate


class Scripted:
    """A model that returns, or raises, the given replies in order."""

    name = "scripted"

    def __init__(self, *replies):
        self.replies = list(replies)

    def complete(self, task, text):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class RouterTests(unittest.TestCase):
    def test_routes_free_form_instructions(self):
        self.assertEqual(route("Summarize this").name, "summarize")
        self.assertEqual(route("what kind of message is this?").name, "classify")
        self.assertEqual(route("extract the order fields").name, "extract")

    def test_refuses_unknown_or_ambiguous(self):
        for instruction in ("translate this", "summarize and classify"):
            with self.subTest(instruction), self.assertRaises(LookupError):
                route(instruction)


class ValidateTests(unittest.TestCase):
    def test_accepts_fenced_json(self):
        reply = '```json\n{"label": "order"}\n```'
        self.assertEqual(validate(reply, TASKS["classify"]), {"label": "order"})

    def test_rejects_wrong_shapes(self):
        bad = [
            ("classify", '{"label": "spam"}'),
            ("classify", "Sure! It is a complaint."),
            ("summarize", '{"summary": ""}'),
            ("summarize", '["a list"]'),
            ("extract", '{"customer": null, "phone": null, "items": [{"name": "x", "qty": true}]}'),
        ]
        for name, reply in bad:
            with self.subTest(reply), self.assertRaises(ValueError):
                validate(reply, TASKS[name])

    def test_safe_defaults_have_the_right_shape(self):
        for task in TASKS.values():
            task.check(task.default("some text"))


class PipelineTests(unittest.TestCase):
    def test_retry_recovers(self):
        outcome = run(TASKS["classify"], "hi", Scripted("not json", '{"label": "question"}'))
        self.assertEqual((outcome.attempts, outcome.fallback), (2, False))
        self.assertEqual(outcome.result, {"label": "question"})

    def test_falls_back_after_two_failures(self):
        outcome = run(TASKS["classify"], "hi", Scripted(ModelError("timeout"), "not json"))
        self.assertTrue(outcome.fallback)
        self.assertEqual(outcome.result, {"label": "other"})
        self.assertEqual(len(outcome.errors), 2)


class ModelTests(unittest.TestCase):
    """The network is always mocked: these tests never call a real service."""

    def test_fake_model_is_the_default(self):
        with mock.patch.dict("os.environ", {KEY_ENV: ""}):
            self.assertIsInstance(pick_model(), FakeModel)

    def test_openrouter_request_and_reply(self):
        body = {"choices": [{"message": {"content": "hello"}}]}
        reply = io.BytesIO(json.dumps(body).encode())
        with mock.patch("urllib.request.urlopen", return_value=reply) as urlopen:
            content = OpenRouterModel("dummy").complete(TASKS["summarize"], "text")
        sent = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual((content, sent["model"]), ("hello", MODEL))

    def test_network_error_becomes_model_error(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError("down")):
            with self.assertRaises(ModelError):
                OpenRouterModel("dummy").complete(TASKS["summarize"], "text")


class CommandLineTests(unittest.TestCase):
    def call(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "runs.jsonl"
            with mock.patch.dict("os.environ", {KEY_ENV: ""}):
                with redirect_stdout(out), redirect_stderr(err):
                    code = main(list(args), log_path=log)
            logged = log.read_text() if log.exists() else ""
        return code, out.getvalue(), logged

    def test_end_to_end_and_log_holds_no_input(self):
        code, out, logged = self.call("extract", "This is Sara, 2 burgers, phone +971501234567")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["result"]["items"], [{"name": "burgers", "qty": 2}])
        self.assertEqual(json.loads(logged)["task"], "extract")
        for private in ("Sara", "971501234567", "burgers"):
            self.assertNotIn(private, logged)

    def test_unknown_instruction_exits_2(self):
        code, _, logged = self.call("translate", "bonjour")
        self.assertEqual((code, logged), (2, ""))


if __name__ == "__main__":
    unittest.main()
