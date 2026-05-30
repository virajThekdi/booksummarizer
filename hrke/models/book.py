from pydantic import BaseModel, Field
from typing import Optional


class WriterIntent(BaseModel):
    thesis: str = Field(description="Core thesis or main argument of the book")
    target_audience: str = Field(description="Intended readership")
    pedagogical_style: str = Field(description="How the writer teaches (e.g. example-driven, theoretical, step-by-step)")
    key_arguments: list[str] = Field(description="Main arguments or pillars of the book")
    tone: str = Field(description="Formal, conversational, academic, etc.")
    structure_rationale: Optional[str] = Field(default=None, description="Why the book is organized this way")


class BookChapter(BaseModel):
    title: str
    content: str = Field(description="Full markdown content of the chapter")
    order: int
    node_ids_used: list[str] = Field(default_factory=list, description="Knowledge tree nodes referenced")


class Book(BaseModel):
    title: str
    writer_intent: WriterIntent
    chapters: list[BookChapter] = Field(default_factory=list)
    full_markdown: str = ""
