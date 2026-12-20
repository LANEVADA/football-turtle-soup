"""Pydantic models for the puzzle domain and structural consistency checks."""

from collections import deque
from enum import Enum

from pydantic import BaseModel, ConfigDict, model_validator


class _DomainModel(BaseModel):
    """Base model that rejects unknown fields instead of silently ignoring them."""

    model_config = ConfigDict(extra="forbid")


class Character(_DomainModel):
    """A person or other named character represented in a puzzle world."""

    id: str
    name: str
    description: str | None = None


class Event(_DomainModel):
    """An event in the hidden world, with participants referenced by character ID."""

    id: str
    description: str
    participant_ids: list[str]


class Proposition(_DomainModel):
    """A structured subject-predicate-object representation of a fact."""

    subject_id: str
    predicate: str
    object: str | bool | int | float | None


class Fact(_DomainModel):
    """A natural-language fact that may optionally include a structured proposition."""

    id: str
    statement: str
    proposition: Proposition | None = None
    related_event_ids: list[str]


class CausalRelation(_DomainModel):
    """A causal explanation from one or more cause events to an effect event."""

    id: str
    cause_event_ids: list[str]
    effect_event_id: str
    explanation: str


class TemporalRelation(_DomainModel):
    """A strict ordering relation from an earlier event to a later event."""

    earlier_event_id: str
    later_event_id: str


class World(_DomainModel):
    """The complete hidden world and its ID-linked entities and relations.

    Validation checks structural consistency only; it cannot establish that the
    natural-language story or any asserted causal explanation is semantically true.
    """

    characters: list[Character]
    events: list[Event]
    facts: list[Fact]
    causal_relations: list[CausalRelation]
    temporal_relations: list[TemporalRelation]

    @model_validator(mode="after")
    def validate_structure(self) -> "World":
        """Check IDs, references, self-relations, and graph acyclicity."""
        _ensure_unique_ids("Character", [character.id for character in self.characters])
        _ensure_unique_ids("Event", [event.id for event in self.events])
        _ensure_unique_ids("Fact", [fact.id for fact in self.facts])
        _ensure_unique_ids(
            "CausalRelation", [relation.id for relation in self.causal_relations]
        )

        character_ids = {character.id for character in self.characters}
        event_ids = {event.id for event in self.events}

        for event in self.events:
            _ensure_references_exist(
                f"Event {event.id!r} participant", event.participant_ids, character_ids
            )

        for fact in self.facts:
            _ensure_references_exist(
                f"Fact {fact.id!r} related event", fact.related_event_ids, event_ids
            )

        temporal_edges: set[tuple[str, str]] = set()
        for relation in self.temporal_relations:
            _ensure_references_exist(
                "TemporalRelation event",
                [relation.earlier_event_id, relation.later_event_id],
                event_ids,
            )
            if relation.earlier_event_id == relation.later_event_id:
                raise ValueError(
                    f"TemporalRelation cannot order event {relation.earlier_event_id!r} "
                    "before itself."
                )
            temporal_edges.add((relation.earlier_event_id, relation.later_event_id))

        causal_edges: set[tuple[str, str]] = set()
        for relation in self.causal_relations:
            if not relation.cause_event_ids:
                raise ValueError(
                    f"CausalRelation {relation.id!r} must have at least one cause event."
                )
            _ensure_references_exist(
                f"CausalRelation {relation.id!r} cause",
                relation.cause_event_ids,
                event_ids,
            )
            _ensure_references_exist(
                f"CausalRelation {relation.id!r} effect",
                [relation.effect_event_id],
                event_ids,
            )
            if relation.effect_event_id in relation.cause_event_ids:
                raise ValueError(
                    f"CausalRelation {relation.id!r} cannot use its effect event "
                    "as one of its causes."
                )
            causal_edges.update(
                (cause_id, relation.effect_event_id)
                for cause_id in relation.cause_event_ids
            )

        _ensure_acyclic(event_ids, temporal_edges, "Temporal graph")
        _ensure_acyclic(event_ids, causal_edges, "Causal graph")
        return self


class Difficulty(str, Enum):
    """Supported puzzle difficulty levels."""

    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"
    EXPERT = "Expert"


class Puzzle(_DomainModel):
    """A player-facing puzzle paired with its complete hidden world and solution."""

    id: str
    title: str
    category: str
    topic: str | None = None
    tags: list[str]
    difficulty: Difficulty
    surface: str
    solution: str
    world: World
    disclosed_fact_ids: list[str]
    applied_constraints: list[str]

    @model_validator(mode="after")
    def validate_disclosed_facts(self) -> "Puzzle":
        """Ensure every explicitly disclosed fact belongs to the hidden world."""
        fact_ids = {fact.id for fact in self.world.facts}
        _ensure_references_exist(
            "Puzzle disclosed fact", self.disclosed_fact_ids, fact_ids
        )
        return self


def _ensure_unique_ids(entity_name: str, entity_ids: list[str]) -> None:
    """Raise a clear error if an entity collection contains a duplicate ID."""
    seen: set[str] = set()
    for entity_id in entity_ids:
        if entity_id in seen:
            raise ValueError(f"Duplicate {entity_name} id {entity_id!r}.")
        seen.add(entity_id)


def _ensure_references_exist(
    reference_name: str, referenced_ids: list[str], valid_ids: set[str]
) -> None:
    """Raise a clear error if any referenced ID is absent from its entity set."""
    missing_ids = sorted(set(referenced_ids) - valid_ids)
    if missing_ids:
        raise ValueError(f"{reference_name} reference(s) do not exist: {missing_ids!r}.")


def _ensure_acyclic(
    node_ids: set[str], edges: set[tuple[str, str]], graph_name: str
) -> None:
    """Use Kahn's algorithm to reject cycles in a directed event graph."""
    adjacency: dict[str, set[str]] = {node_id: set() for node_id in node_ids}
    in_degree = dict.fromkeys(node_ids, 0)
    for source_id, target_id in edges:
        if target_id not in adjacency[source_id]:
            adjacency[source_id].add(target_id)
            in_degree[target_id] += 1

    ready = deque(node_id for node_id, degree in in_degree.items() if degree == 0)
    visited_count = 0
    while ready:
        current_id = ready.popleft()
        visited_count += 1
        for target_id in adjacency[current_id]:
            in_degree[target_id] -= 1
            if in_degree[target_id] == 0:
                ready.append(target_id)

    if visited_count != len(node_ids):
        raise ValueError(f"{graph_name} must be acyclic.")