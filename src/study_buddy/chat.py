"""One chat turn: stream the reply and keep the history consistent."""

from google import genai
from google.genai import types
from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown

from study_buddy.config import LABEL_STYLE, MODEL, REPLY_STYLE, SYSTEM_PROMPT
from study_buddy.retry import with_retry
from study_buddy.usage import UsageTracker


def stream_reply(
    client: genai.Client, history: list[types.Content]
) -> tuple[str, types.GenerateContentResponseUsageMetadata | None]:
    """Render the reply as it arrives; return the raw text and token usage."""
    console = Console()
    console.print("\nStudy Buddy:", style=LABEL_STYLE, highlight=False)
    full_reply, last_usage = "", None
    # Live redraws the whole reply, because Markdown can be split across chunks.
    with Live(console=console) as live:
        for chunk in client.models.generate_content_stream(
            model=MODEL,
            contents=history,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
        ):
            if chunk.text:
                full_reply += chunk.text
                live.update(Markdown(full_reply, style=REPLY_STYLE))
            # Keep the latest usage figures seen in the stream.
            if chunk.usage_metadata:
                last_usage = chunk.usage_metadata
    print()
    return full_reply, last_usage


def send_message(
    client: genai.Client,
    history: list[types.Content],
    text: str,
    tracker: UsageTracker,
) -> None:
    """Send a user message and record both sides of the turn.

    The history only grows if the model actually answers, so a failed or empty
    reply never leaves an unanswered message behind.
    """
    # The request needs the new message in the history, so add it first and
    # remove it again below if no answer arrives.
    history.append(types.Content(role="user", parts=[types.Part(text=text)]))
    answered = False
    try:
        reply, usage = with_retry(lambda: stream_reply(client, history))
        tracker.add(usage)
        if reply:
            history.append(types.Content(role="model", parts=[types.Part(text=reply)]))
            answered = True
    finally:  # runs on errors and Ctrl+C too
        if not answered:
            history.pop()
