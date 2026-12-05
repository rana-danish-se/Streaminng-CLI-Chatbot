"""Saving and loading the chat history, using real files in a temp folder."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from google.genai import types

from study_buddy.storage import load_history, save_history


def message(role, text, **part):
    return types.Content(role=role, parts=[types.Part(text=text, **part)])


class StorageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "history.json"

    def test_saved_history_loads_back_equal(self):
        history = [message("user", "what is RAG? ✓"), message("model", "retrieval")]
        save_history(self.path, history)
        self.assertEqual(load_history(self.path), history)

    def test_binary_fields_survive(self):
        history = [message("model", "x", thought_signature=b"\xff\xfe\x00sig")]
        save_history(self.path, history)
        self.assertEqual(load_history(self.path), history)

    def test_missing_file_is_an_empty_history(self):
        self.assertEqual(load_history(self.path), [])

    def test_unreadable_content_is_rejected(self):
        for bad in ("", '[{"role": "us', "5", '{"role": "user"}', '[{"nope": 1}]'):
            with self.subTest(bad=bad):
                self.path.write_text(bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_history(self.path)

    def test_interrupted_save_keeps_the_old_file(self):
        old = [message("user", "keep me")]
        save_history(self.path, old)
        with mock.patch("os.replace", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                save_history(self.path, [message("user", "new")])
        self.assertEqual(load_history(self.path), old)


if __name__ == "__main__":
    unittest.main()
