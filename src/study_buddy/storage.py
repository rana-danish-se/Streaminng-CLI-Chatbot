"""Persist the chat history to a JSON file so it survives a restart."""

import json
import os
from pathlib import Path

from google.genai import types


def save_history(path: Path, history: list[types.Content]) -> None:
    """Serialize the history. The old file stays intact if saving is interrupted."""
    data = [c.model_dump(mode="json", exclude_none=True) for c in history]
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(temp, path)  # swaps the new file in as a single step


def load_history(path: Path) -> list[types.Content]:
    """Deserialize the history; empty if there is no file yet.

    Raises ValueError if the file can't be understood, so the caller never
    mistakes a damaged conversation for an empty one and overwrites it.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    data = json.loads(text)  # JSONDecodeError is a ValueError
    if not isinstance(data, list):
        raise ValueError("expected a list of messages")
    return [types.Content.model_validate(item) for item in data]  # so is ValidationError
