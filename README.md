# Study Buddy

A terminal tutor for students learning AI Engineering, built on Google's Gemini API.

Ask questions, take short multiple-choice quizzes and keep an eye on what your tokens cost.

## Features

- **Streaming chat** with replies rendered from Markdown, in color
- **Memory across restarts:** the conversation is saved to a JSON file
- **Quizzes** on any topic, using structured output
- **Token usage and estimated cost** for the current session
- **Automatic retries** when the API is rate limited or temporarily unavailable

## Requirements

- Python 3.14 or newer
- [uv](https://docs.astral.sh/uv/)
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

## Setup

1. Install the dependencies from the project folder:

   ```bash
   uv sync
   ```

2. Create a file named `.env` in the project folder:

   ```
   GEMINI_API_KEY=your-key-here
   ```

   `.env` is listed in `.gitignore`. Never commit your API key.

3. Start the app:

   ```bash
   uv run study-buddy
   ```

## Usage

Type a question and press Enter.

| Command | What it does |
|---|---|
| `/quiz [topic]` | 3-question multiple-choice quiz. The default topic is "LLM fundamentals" |
| `/usage` | Input tokens, output tokens and estimated cost for this session |
| `/exit` or `/quit` | Leave the app (Ctrl+C also works) |

Examples:

```
You: What is the difference between a token and a word?
You: /quiz embeddings
You: /usage
```

## Conversation history

The chat is saved to `history.json` after each answered message and loaded at the next start.

- The file is created in the folder you run the app from, so another folder means a separate conversation.
- To start over, delete the file.
- If the file is damaged, the app stops and leaves it untouched, so you can fix, move or delete it.
- The whole history is sent with every message. A long conversation uses more input tokens and costs more.
- It holds your conversation as plain text. It is listed in `.gitignore`.

Quizzes are not saved to the history, and `/usage` totals reset when you exit.

## Configuration

Settings live in [`src/study_buddy/config.py`](src/study_buddy/config.py).

| Setting | Purpose |
|---|---|
| `MODEL` | Gemini model used for chat and quizzes |
| `SYSTEM_PROMPT` | How the tutor behaves |
| `HISTORY_PATH` | Where the conversation is saved |
| `LABEL_STYLE`, `REPLY_STYLE`, `USER_STYLE` | Colors, as [Rich styles](https://rich.readthedocs.io/en/stable/style.html) |
| `PRICE_IN`, `PRICE_OUT` | USD per token, used for the cost estimate |

The cost shown is an estimate from these two prices. Check them against [Google's current pricing](https://ai.google.dev/gemini-api/docs/pricing), especially if you change the model.

## Project layout

```
src/study_buddy/
  cli.py       entry point and command loop
  chat.py      one streamed chat turn
  quiz.py      quiz generation and play
  models.py    Pydantic models for a quiz
  storage.py   save and load the history
  retry.py     exponential backoff
  usage.py     token counting and cost
  config.py    settings
tests/
  test_cli.py      end-to-end tests with a fake Gemini client
  test_storage.py  history files
```

## Tests

```bash
uv run python -m unittest discover -s tests
```

The tests use a fake Gemini client, so they make no API calls.

Some color tests expect the default styles. If you change `LABEL_STYLE`, `REPLY_STYLE` or `USER_STYLE`, update them too.

## Troubleshooting

| Problem | What to do |
|---|---|
| Error about a missing API key at startup | Check that `.env` is in the project folder and sets `GEMINI_API_KEY` |
| `Could not read ...history.json` | Fix, move or delete that file |
| `uv` cannot remove `study-buddy.exe` (Windows) | Close any running Study Buddy and try again |
| A long reply shows `...` while streaming | The full text appears when the reply finishes |
| Typed text is not colored | Older Windows consoles are not supported for this. Use Windows Terminal or the VS Code terminal |
