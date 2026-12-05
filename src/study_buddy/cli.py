"""Command-line entry point: read input and route it to chat or quiz."""

from dotenv import load_dotenv
from google import genai
from google.genai import errors
from rich.console import Console
from rich.style import Style

from study_buddy.chat import send_message
from study_buddy.config import HISTORY_PATH, USER_STYLE
from study_buddy.quiz import run_quiz
from study_buddy.storage import load_history, save_history
from study_buddy.usage import UsageTracker

DEFAULT_QUIZ_TOPIC = "LLM fundamentals"


def read_input() -> str:
    """Prompt for a line, coloring both the prompt and what the user types."""
    console = Console()
    console.print("You: ", style=USER_STYLE, end="", highlight=False)
    # Rich can't style typed text, so leave the color switched on during input().
    start, reset = "", ""
    if console.is_terminal and not console.no_color and not console.legacy_windows:
        start, reset = Style.parse(USER_STYLE).render("\0").split("\0")
    print(start, end="", flush=True)
    try:
        return input()
    finally:
        print(reset, end="", flush=True)  # also on Ctrl+C, so the shell isn't tinted


def main() -> None:
    """Run the interactive loop until the user exits."""
    load_dotenv()  # reads the API key from .env
    client = genai.Client()
    # Stop on a damaged file: carrying on would overwrite it at the next save.
    try:
        history = load_history(HISTORY_PATH)
    except ValueError:
        print(f"Could not read {HISTORY_PATH.resolve()}. Fix, move or delete it.")
        return
    tracker = UsageTracker()

    try:
        while True:
            user_input = read_input().strip()
            if not user_input:
                continue
            if user_input in ("/exit", "/quit"):
                break
            if user_input == "/usage":
                print(tracker.report() + "\n")
                continue

            # "/quiz RAG" splits into the command "/quiz" and the topic "RAG".
            command, _, argument = user_input.partition(" ")
            try:
                if command == "/quiz":
                    run_quiz(client, argument.strip() or DEFAULT_QUIZ_TOPIC, tracker)
                else:
                    send_message(client, history, user_input, tracker)
                    save_history(HISTORY_PATH, history)
            except errors.APIError as e:  # report it and keep the session alive
                print(f"\n[Request failed: {e.code} {e.message}]\n")
    except (EOFError, KeyboardInterrupt):
        print()  # leave the shell prompt on its own line
