"""End-to-end tests of the CLI loop against a fake Gemini client (no network)."""

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from google.genai import errors

from study_buddy.cli import main
from study_buddy.models import Question, Quiz


def usage(prompt=10, candidates=5, thoughts=2):
    return SimpleNamespace(
        prompt_token_count=prompt,
        candidates_token_count=candidates,
        thoughts_token_count=thoughts,
    )


def api_error(code):
    return errors.APIError(code, {"error": {"message": "boom", "status": "X"}})


def quiz(correct_index=1):
    question = Question(
        question="Pick B",
        options=["a", "b", "c", "d"],
        correct_index=correct_index,
        explanation="because",
    )
    return Quiz(topic="t", questions=[question])


class FakeModels:
    def __init__(self, replies=(), quizzes=()):
        self.replies = list(replies)  # str, list of chunks or Exception, one per request
        self.quizzes = list(quizzes)  # Quiz, None or Exception
        self.chat_requests = []  # history as (role, text) at the time of each call
        self.quiz_prompts = []

    def generate_content_stream(self, *, model, contents, config):
        self.chat_requests.append([(c.role, c.parts[0].text) for c in contents])
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        chunks = reply if isinstance(reply, list) else [reply]
        return iter([SimpleNamespace(text=c, usage_metadata=usage()) for c in chunks])

    def generate_content(self, *, model, contents, config):
        self.quiz_prompts.append(contents)
        result = self.quizzes.pop(0)
        if isinstance(result, Exception):
            raise result
        return SimpleNamespace(parsed=result, usage_metadata=usage())


def run(lines, history_path=None, **fake):
    """Run main() with the given input lines; return (fake models, printed text).

    Each call gets its own empty history file unless history_path is given.
    """
    if history_path is None:
        with tempfile.TemporaryDirectory() as folder:
            return run(lines, Path(folder) / "history.json", **fake)
    models = FakeModels(**fake)
    out = io.StringIO()
    with (
        mock.patch("google.genai.Client", return_value=SimpleNamespace(models=models)),
        mock.patch("builtins.input", side_effect=lines),
        mock.patch("time.sleep"),
        mock.patch("study_buddy.cli.HISTORY_PATH", history_path),
        redirect_stdout(out),
    ):
        main()
    return models, out.getvalue()


class ChatTests(unittest.TestCase):
    def test_reply_is_kept_in_history(self):
        models, _ = run(["one", "two", "/exit"], replies=["first", "second"])
        self.assertEqual(
            models.chat_requests[1],
            [("user", "one"), ("model", "first"), ("user", "two")],
        )

    def test_markdown_is_rendered_even_when_split_across_chunks(self):
        models, out = run(
            ["hi", "again", "/exit"], replies=[["a **bo", "ld** word"], "ok"]
        )
        self.assertIn("a bold word", out)
        self.assertNotIn("**", out)
        # only the display changes: the model still gets the raw Markdown back
        self.assertEqual(models.chat_requests[1][1], ("model", "a **bold** word"))

    def test_label_and_reply_are_colored(self):
        # FORCE_COLOR makes Rich emit color codes even though output is captured
        with mock.patch.dict(os.environ, {"FORCE_COLOR": "1", "TERM": "xterm"}):
            os.environ.pop("NO_COLOR", None)
            _, out = run(["hi", "/exit"], replies=["plain words"])
        self.assertIn("[1;32mStudy Buddy:", out)  # bold green
        self.assertIn("[36mplain words", out)  # cyan

    def test_typed_input_is_colored_and_color_is_reset(self):
        seen = []  # what was on screen each time the program waited for typing
        lines = iter(["/exit"])

        def fake_input(prompt=""):
            seen.append(sys.stdout.getvalue() + prompt)
            return next(lines)

        with mock.patch.dict(os.environ, {"FORCE_COLOR": "1", "TERM": "xterm"}):
            os.environ.pop("NO_COLOR", None)
            # simulate a modern terminal: captured output looks like an old console
            with mock.patch("rich.console.detect_legacy_windows", return_value=False):
                _, out = run(fake_input)
        self.assertIn("You: ", seen[0])
        self.assertTrue(seen[0].endswith("\x1b[1;33m"), repr(seen[0]))  # bold yellow
        self.assertTrue(out.endswith("\x1b[0m"), repr(out))

    def test_no_color_codes_when_output_is_not_a_terminal(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("FORCE_COLOR", None)
            _, out = run(["/exit"])
        self.assertNotIn("\x1b", out)

    def test_usage_counts_chat_tokens(self):
        _, out = run(["hi", "/usage", "/exit"], replies=["yo"])
        self.assertIn("Input: 10 | Output: 7", out)

    def test_failed_request_is_dropped_from_history(self):
        models, out = run(["bad", "good", "/exit"], replies=[api_error(400), "ok"])
        self.assertIn("Request failed: 400", out)
        self.assertEqual(models.chat_requests[1], [("user", "good")])

    def test_empty_reply_is_dropped_from_history(self):
        models, _ = run(["one", "two", "/exit"], replies=["", "ok"])
        self.assertEqual(models.chat_requests[1], [("user", "two")])

    def test_retryable_error_is_retried(self):
        models, out = run(["hi", "/exit"], replies=[api_error(503), "ok"])
        self.assertEqual(len(models.chat_requests), 2)
        self.assertIn("503 error, retrying", out)

    def test_blank_line_is_not_sent(self):
        models, _ = run(["   ", "/exit"])
        self.assertEqual(models.chat_requests, [])

    def test_end_of_input_exits_cleanly(self):
        run([EOFError()])
        run([KeyboardInterrupt()])


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "history.json"

    def test_history_survives_a_restart(self):
        run(["one", "/exit"], self.path, replies=["first"])
        models, _ = run(["two", "/exit"], self.path, replies=["second"])
        self.assertEqual(
            models.chat_requests[0],
            [("user", "one"), ("model", "first"), ("user", "two")],
        )

    def test_turn_is_saved_even_if_the_program_then_crashes(self):
        with self.assertRaises(RuntimeError):
            run(["one", RuntimeError("crash")], self.path, replies=["first"])
        self.assertIn("first", self.path.read_text(encoding="utf-8"))

    def test_damaged_history_stops_the_program_and_is_left_alone(self):
        self.path.write_text("{broken", encoding="utf-8")
        models, out = run(["hi", "/exit"], self.path, replies=["yo"])
        self.assertIn("Could not read", out)
        self.assertEqual(models.chat_requests, [])
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{broken")


class QuizTests(unittest.TestCase):
    def test_quiz_command_is_not_also_sent_to_chat(self):
        models, out = run(["/quiz RAG", "B", "/exit"], quizzes=[quiz()])
        self.assertIn("Score: 1/1", out)
        self.assertEqual(models.chat_requests, [])
        self.assertIn("RAG", models.quiz_prompts[0])

    def test_default_topic(self):
        models, _ = run(["/quiz", "A", "/exit"], quizzes=[quiz()])
        self.assertIn("LLM fundamentals", models.quiz_prompts[0])

    def test_usage_counts_quiz_tokens(self):
        _, out = run(["/quiz", "B", "/usage", "/exit"], quizzes=[quiz()])
        self.assertIn("Input: 10 | Output: 7", out)

    def test_api_error_does_not_crash(self):
        _, out = run(["/quiz", "/exit"], quizzes=[api_error(400)])
        self.assertIn("Request failed: 400", out)

    def test_unusable_quiz_does_not_crash(self):
        _, out = run(["/quiz", "/quiz", "/exit"], quizzes=[None, quiz(correct_index=7)])
        self.assertEqual(out.count("Could not build a quiz"), 2)

    def test_word_starting_with_quiz_is_chat(self):
        models, _ = run(["/quizzes", "/exit"], replies=["ok"])
        self.assertEqual(models.quiz_prompts, [])


if __name__ == "__main__":
    unittest.main()
