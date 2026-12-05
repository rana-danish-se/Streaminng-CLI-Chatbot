"""Generate a multiple-choice quiz and run it in the terminal."""

from google import genai
from google.genai import types

from study_buddy.config import MODEL, SYSTEM_PROMPT
from study_buddy.models import Quiz
from study_buddy.retry import with_retry
from study_buddy.usage import UsageTracker

LETTERS = "ABCD"


def generate_quiz(client: genai.Client, topic: str, tracker: UsageTracker) -> Quiz | None:
    """Ask the model for a quiz; return None if the answer can't be used."""
    response = with_retry(
        lambda: client.models.generate_content(
            model=MODEL,
            contents=f"Create a 3-question multiple-choice quiz on: {topic}",
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=Quiz,  # the shape we require
            ),
        )
    )
    tracker.add(response.usage_metadata)
    quiz: Quiz | None = response.parsed  # already a Quiz object
    if quiz is None or not _is_usable(quiz):
        return None
    return quiz


def _is_usable(quiz: Quiz) -> bool:
    """The schema can't guarantee option count or index range, so check them."""
    return bool(quiz.questions) and all(
        len(q.options) == len(LETTERS) and 0 <= q.correct_index < len(LETTERS)
        for q in quiz.questions
    )


def ask_quiz(quiz: Quiz) -> None:
    """Ask each question, check the answer and print the final score."""
    score = 0
    for i, q in enumerate(quiz.questions, 1):
        print(f"\nQ{i}. {q.question}")
        for letter, option in zip(LETTERS, q.options):
            print(f"  {letter}) {option}")
        correct = LETTERS[q.correct_index]
        if input("Your answer: ").strip().upper() == correct:
            score += 1
            print("Correct!")
        else:
            print(f"Wrong. Correct answer: {correct}")
        print(f"Why: {q.explanation}")
    print(f"\nScore: {score}/{len(quiz.questions)}\n")


def run_quiz(client: genai.Client, topic: str, tracker: UsageTracker) -> None:
    """Generate a quiz on the topic and play it. Quizzes are not saved to history."""
    quiz = generate_quiz(client, topic, tracker)
    if quiz is None:
        print("\n[Could not build a quiz, please try again]\n")
        return
    ask_quiz(quiz)
