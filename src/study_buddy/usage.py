"""Token counting and cost estimate for the session."""

from google.genai import types

from study_buddy.config import PRICE_IN, PRICE_OUT


class UsageTracker:
    """Running token totals for one session. They reset when the app exits."""

    def __init__(self) -> None:
        self.input_tokens = 0
        self.output_tokens = 0

    def add(self, usage: types.GenerateContentResponseUsageMetadata | None) -> None:
        """Add one response's token counts. Missing counts are treated as zero."""
        if usage is None:
            return
        self.input_tokens += usage.prompt_token_count or 0
        # Thinking tokens are billed as output.
        self.output_tokens += (usage.candidates_token_count or 0) + (
            usage.thoughts_token_count or 0
        )

    def report(self) -> str:
        """Return the totals and estimated cost as one line."""
        cost = self.input_tokens * PRICE_IN + self.output_tokens * PRICE_OUT
        return f"Input: {self.input_tokens} | Output: {self.output_tokens} | Est. cost: ${cost:.5f}"
