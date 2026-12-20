# Football Turtle Soup AI

A local AI-powered system for creating, validating, and hosting interactive
turtle soup puzzles, initially focused on football.

## Goals

- Prioritize logical consistency, deductibility, and player engagement.
- Keep structured domain data separate from natural-language puzzle text.
- Separate deterministic structural validation from future LLM evaluation.

## Technology

- Python 3.11
- Pydantic 2.x
- Ollama for planned local inference
- SQLite, FastAPI, and Streamlit for planned persistence and interfaces
- pytest

## M1 Domain Models

Core domain models are in `football_turtle_soup.domain`. They represent
characters, events, propositions, facts, causal and temporal relations, worlds,
difficulty, and puzzles. The schema checks field types, entity ID uniqueness,
references, non-self relations, and acyclicity of temporal and causal graphs.
Validated models are immutable, and their collection fields are tuples in Python.
Construction accepts JSON-style arrays, which remain arrays during JSON
serialization; changing a puzzle requires constructing and validating a new model.

These checks establish structural validity only. They do not prove that a
story's events, causal explanations, or solution are factually or logically
correct. Temporal ordering alone is never treated as proof of causation.

Run the M1 tests with `pytest` from the repository root.

## Development Scope

The current milestone is domain modeling. LLM inference, puzzle generation,
game hosting, persistence, and preference or reinforcement learning are future
work and are not implemented here.