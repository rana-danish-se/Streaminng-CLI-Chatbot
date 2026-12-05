"""Settings shared across the app."""

from pathlib import Path

# Where the conversation is saved, relative to the folder you run the app from.
HISTORY_PATH = Path("history.json")

# Gemini model used for both chat and quizzes.
MODEL = "gemini-3.5-flash"

# Terminal colors, as Rich style names
LABEL_STYLE = "bold green"
REPLY_STYLE = "cyan"
USER_STYLE = "bold yellow"

# Sets the tutor's behaviour; sent with every request.
SYSTEM_PROMPT = """You are Study Buddy, a tutor for students learning AI Engineering.
Explain clearly, use correct technical terms, and keep answers short unless asked for more."""

# Used only for the /usage estimate. Update these if you change MODEL.
PRICE_IN = 1.50 / 1_000_000  # USD per input token
PRICE_OUT = 9.00 / 1_000_000  # USD per output token (includes thinking)
