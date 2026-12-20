# Project Instructions — Football Turtle Soup AI

## 1. Project Overview

Football Turtle Soup AI is a local AI-powered system for generating, validating, and hosting interactive turtle soup puzzles.

The initial focus is football-themed puzzles, with the possibility of expanding to general turtle soup puzzles later.

The primary objective is **puzzle quality**, especially logical consistency, deductibility, and player engagement.

## 2. Development Philosophy

- Prefer correctness and clarity over implementation speed.
- Use structured data rather than relying entirely on free-form text.
- Separate deterministic validation from LLM-based evaluation.
- Keep modules independent and interfaces explicit.
- Avoid unnecessary abstractions and premature optimization.
- Do not introduce complex frameworks without approval.

## 3. Technology Stack

- Python 3.11
- Pydantic 2.x
- Ollama for local LLM inference
- SQLite for persistent storage
- FastAPI for backend APIs
- Streamlit for the initial user interface
- pytest for testing

## 4. Architecture

The planned modules are:

- `models`: data models and LLM interface.
- `generation`: concept, solution, puzzle, and hint generation.
- `validation`: structural, logical, and adversarial validation.
- `game`: question classification, hosting, and game state.
- `evaluation`: benchmarks and quality metrics.
- `database`: puzzle persistence and retrieval.

Follow the existing architecture. Do not reorganize modules without approval.

## 5. Coding Standards

- Use Python type annotations.
- Use Pydantic for structured data validation.
- Prefer explicit names and readable implementations.
- Write docstrings for public classes and functions.
- Avoid unnecessary dependencies.
- Keep functions focused on a single responsibility.
- Use clear error messages.
- Do not silently ignore invalid data.

## 6. Testing Requirements

- Every new data model must have corresponding pytest tests.
- Test valid and invalid inputs.
- Test JSON serialization and deserialization where applicable.
- Do not modify existing tests merely to make an implementation pass.
- Run the relevant test suite after every implementation task.

## 7. Git Workflow

Use meaningful commit messages:

- `feat`: new functionality
- `fix`: bug fixes
- `refactor`: code restructuring
- `test`: tests
- `docs`: documentation
- `chore`: project maintenance

Do not commit automatically unless explicitly requested.

## 8. Codex Working Rules

Before implementation:

1. Read this file.
2. Inspect the existing project structure.
3. Understand the requested task and its constraints.
4. Ask for clarification if essential requirements are ambiguous.

During implementation:

- Only modify files relevant to the assigned task.
- Do not introduce unrequested features.
- Do not modify project dependencies without justification.
- Do not overwrite existing user work.

After implementation:

1. Summarize modified files.
2. Explain important design decisions.
3. Report tests executed and their results.
4. Identify limitations and unresolved issues.

## 9. Current Development Stage

Phase 1 — Foundation and Puzzle Generation.

Current task: design and implement the core Pydantic Puzzle Schema.

Do not implement the LLM generation pipeline, game engine, or reinforcement learning components unless explicitly requested.

## 10. Milestone-Based Development

The project follows milestone-based development.

For each milestone:

1. Wait for an approved design specification.
2. Implement only the assigned scope.
3. Write and run relevant tests.
4. Do not start the next milestone automatically.
5. Report completion with:
   - Modified files
   - Design decisions
   - Tests and results
   - Known limitations
   - Suggested next steps

A milestone is not complete until it passes
design review, implementation review, and acceptance.

Do not merge into main without explicit approval.