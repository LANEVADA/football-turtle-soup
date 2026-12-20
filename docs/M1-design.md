# M1 Design Specification — Puzzle Domain Modeling

## 1. Objective

Implement a structured, serializable domain model for football-themed turtle soup puzzles using Pydantic 2.x.

The design must balance natural-language flexibility and machine-verifiable structure.

## 2. Domain Models

### Character
- id: str
- name: str
- description: str | None

### Event
- id: str
- description: str
- participant_ids: list[str]

### Proposition
- subject_id: str
- predicate: str
- object: str | bool | int | float | None

### Fact
- id: str
- statement: str
- proposition: Proposition | None
- related_event_ids: list[str]

### CausalRelation
- id: str
- cause_event_ids: list[str]
- effect_event_id: str
- explanation: str

A causal relation supports multiple causes. It must not be inferred merely from temporal ordering.

### TemporalRelation
- earlier_event_id: str
- later_event_id: str

Temporal relations represent strict ordering and must form a directed acyclic graph.

### World
- characters: list[Character]
- events: list[Event]
- facts: list[Fact]
- causal_relations: list[CausalRelation]
- temporal_relations: list[TemporalRelation]

### Difficulty
Use four levels:
- Easy
- Medium
- Hard
- Expert

### Puzzle
- id: str
- title: str
- category: str
- topic: str | None
- tags: list[str]
- difficulty: Difficulty
- surface: str
- solution: str
- world: World
- disclosed_fact_ids: list[str]
- applied_constraints: list[str]

`category` must remain extensible rather than being restricted to a fixed enumeration.

`applied_constraints` records the constraints used during generation. It does not itself prove that those constraints have been satisfied.

## 3. Custom Generation Constraints

The future generation interface must support user-defined constraints.

Distinguish:

- Hard constraints: mandatory requirements.
- Soft constraints: preferences that should be satisfied when possible.

A future GenerationRequest model should include:
- category
- topic
- difficulty
- hard_constraints
- soft_constraints

Example: a puzzle restricted to FC Barcelona first-team players and events from 2010–2020.

GenerationRequest is a future generation-layer model, not part of the current M1 implementation scope.

## 4. Domain Validation

Implement deterministic validation for:

1. Unique IDs within each entity collection.
2. Valid character references in Event.
3. Valid event references in Fact.
4. Valid event references in CausalRelation.
5. Valid event references in TemporalRelation.
6. Valid fact references in Puzzle.disclosed_fact_ids.
7. No self-referential temporal or causal relations.
8. Temporal graph must be acyclic.
9. Causal graph must be acyclic.
10. Every cause_event_ids collection must be non-empty.

Do not claim that graph acyclicity proves semantic correctness.

## 5. Design Principles

- Natural-language statements are mandatory for Fact.
- Structured Proposition is optional.
- Events and facts are independent domain entities.
- Relations use IDs rather than nested object duplication.
- World represents the complete hidden world.
- Puzzle represents the player's partial observation.
- Explicitly disclosed facts are not equivalent to all facts inferable by the player.
- Solution is the natural-language explanation of the hidden truth.

## 6. Testing Requirements

Write pytest tests covering:
- Valid model construction.
- Invalid field types.
- Missing required fields.
- JSON serialization and deserialization.
- Duplicate IDs.
- Invalid references.
- Temporal cycles.
- Causal cycles.
- Multiple causes.
- Optional propositions.
- Custom topic and constraint metadata.

Include at least one realistic football-themed puzzle fixture.

## 7. Scope Restrictions

Implement only M1 domain models and their tests.

Do not implement:
- LLM inference.
- Puzzle generation.
- Game Master.
- LLM-based logical evaluation.
- Reinforcement learning.
- Database persistence.

Do not introduce additional dependencies without approval.

Do not commit or merge automatically.

## 8. Deliverables

- Pydantic domain models.
- pytest test suite.
- Realistic football puzzle fixture.
- Updated project documentation.
- Implementation report with modified files, design decisions, test results, and limitations.

## 9. Final M1 Model Invariants

- All finalized domain models are frozen Pydantic models. Every collection is stored as a tuple, including collections nested in `World` and other entities, so validation cannot be invalidated through ordinary in-place mutation.
- Model construction accepts list/JSON-array inputs. JSON serialization emits arrays; Python model attributes expose tuples. Any copy with updates must be revalidated.
- All entity IDs and ID references are non-blank; surrounding whitespace is stripped.
- Required human-readable fields are non-empty after surrounding whitespace is stripped: `Character.name`, `Event.description`, `Proposition.predicate`, `Fact.statement`, `CausalRelation.explanation`, `Puzzle.title`, `Puzzle.category`, `Puzzle.surface`, and `Puzzle.solution`. Optional descriptions and topic remain optional.
- Duplicate IDs are rejected in ID-bearing entity collections. Duplicate references are also rejected in `Event.participant_ids`, `Fact.related_event_ids`, `CausalRelation.cause_event_ids`, and `Puzzle.disclosed_fact_ids`.
- `Proposition.subject_id` is a non-blank opaque entity reference in M1. Cross-reference validation is deferred until a general entity registry is designed; no separate `Entity` model is introduced in this milestone.