"""The shape of a quiz.

Gemini receives these models as a response schema, so the field descriptions
are instructions to the model as well as documentation.
"""

from pydantic import BaseModel, Field

class Question(BaseModel):
    question: str
    options: list[str] = Field(description="Exactly 4 answer options")
    correct_index: int = Field(description="Index (0-3) of the correct option")
    explanation: str

class Quiz(BaseModel):
    topic: str
    questions: list[Question]