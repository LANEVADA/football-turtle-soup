"""Pydantic models for the puzzle domain and structural consistency checks."""

from collections import deque
from enum import Enum
from typing import Annotated, Any, Mapping, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    field_validator,
    model_validator,
)


_NonBlankID = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
_NonBlankText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class _DomainModel(BaseModel):
    """Base model that rejects unknown fields instead of silently ignoring them."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    def model_copy(
        self, *, update: Mapping[str, Any] | None = None, deep: bool = False
    ) -> Self:
        """Copy the model, validating any requested field updates."""
        if update is None:
            return super().model_copy(deep=deep)

        updated_data = self.model_dump()
        updated_data.update(update)
        return type(self).model_validate(updated_data)


class Character(_DomainModel):
    """A person or other named character represented in a puzzle world."""

    id: _NonBlankID
    name: _NonBlankText
    description: str | None = None


class Event(_DomainModel):
    """An event in the hidden world, with participants referenced by character ID."""

    id: _NonBlankID
    description: _NonBlankText
    participant_ids: tuple[_NonBlankID, ...]

    @field_validator("participant_ids")
    @classmethod
    def participant_ids_must_be_unique(
        cls, participant_ids: tuple[_NonBlankID, ...]
    ) -> tuple[_NonBlankID, ...]:
        """Reject repeated participants instead of silently collapsing them."""
        _ensure_unique_references("Event participant", participant_ids)
        return participant_ids


class Proposition(_DomainModel):
    """A structured subject-predicate-object representation of a fact."""

    subject_id: _NonBlankID
    predicate: _NonBlankText
    object: str | bool | int | float | None


class Fact(_DomainModel):
    """A natural-language fact that may optionally include a structured proposition."""

    id: _NonBlankID
    statement: _NonBlankText
    proposition: Proposition | None = None
    related_event_ids: tuple[_NonBlankID, ...]

    @field_validator("related_event_ids")
    @classmethod
    def related_event_ids_must_be_unique(
        cls, related_event_ids: tuple[_NonBlankID, ...]
    ) -> tuple[_NonBlankID, ...]:
        """Reject repeated event references in a fact."""
        _ensure_unique_references("Fact related event", related_event_ids)
        return related_event_ids


class CausalRelation(_DomainModel):
    """A causal explanation from one or more cause events to an effect event."""

    id: _NonBlankID
    cause_event_ids: tuple[_NonBlankID, ...]
    effect_event_id: _NonBlankID
    explanation: _NonBlankText

    @field_validator("cause_event_ids")
    @classmethod
    def causes_must_be_nonempty_and_unique(
        cls, cause_event_ids: tuple[_NonBlankID, ...]
    ) -> tuple[_NonBlankID, ...]:
        """Require at least one distinct cause event."""
        if not cause_event_ids:
            raise ValueError("CausalRelation must have at least one cause event.")
        _ensure_unique_references("CausalRelation cause", cause_event_ids)
        return cause_event_ids


class TemporalRelation(_DomainModel):
    """A strict ordering relation from an earlier event to a later event."""

    earlier_event_id: _NonBlankID
    later_event_id: _NonBlankID


class World(_DomainModel):
    """The complete hidden world and its ID-linked entities and relations.

    Validation checks structural consistency only; it cannot establish that the
    natural-language story or any asserted causal explanation is semantically true.
    """

    characters: tuple[Character, ...]
    events: tuple[Event, ...]
    facts: tuple[Fact, ...]
    causal_relations: tuple[CausalRelation, ...]
    temporal_relations: tuple[TemporalRelation, ...]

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

    id: _NonBlankID
    title: _NonBlankText
    category: _NonBlankText
    topic: str | None = None
    tags: tuple[str, ...]
    difficulty: Difficulty
    surface: _NonBlankText
    solution: _NonBlankText
    world: World
    disclosed_fact_ids: tuple[_NonBlankID, ...]
    applied_constraints: tuple[str, ...]

    @field_validator("disclosed_fact_ids")
    @classmethod
    def disclosed_fact_ids_must_be_unique(
        cls, disclosed_fact_ids: tuple[_NonBlankID, ...]
    ) -> tuple[_NonBlankID, ...]:
        """Reject duplicate disclosures while preserving their supplied order."""
        _ensure_unique_references("Puzzle disclosed fact", disclosed_fact_ids)
        return disclosed_fact_ids

    @model_validator(mode="after")
    def validate_disclosed_facts(self) -> "Puzzle":
        """Ensure every explicitly disclosed fact belongs to the hidden world."""
        fact_ids = {fact.id for fact in self.world.facts}
        _ensure_references_exist(
            "Puzzle disclosed fact", self.disclosed_fact_ids, fact_ids
        )
        return self


def _ensure_unique_ids(entity_name: str, entity_ids: tuple[str, ...] | list[str]) -> None:
    """Raise a clear error if an entity collection contains a duplicate ID."""
    seen: set[str] = set()
    for entity_id in entity_ids:
        if entity_id in seen:
            raise ValueError(f"Duplicate {entity_name} id {entity_id!r}.")
        seen.add(entity_id)


def _ensure_unique_references(reference_name: str, referenced_ids: tuple[str, ...]) -> None:
    """Reject repeated IDs in a collection that represents distinct references."""
    seen: set[str] = set()
    for reference_id in referenced_ids:
        if reference_id in seen:
            raise ValueError(f"Duplicate {reference_name} reference {reference_id!r}.")
        seen.add(reference_id)


def _ensure_references_exist(
    reference_name: str, referenced_ids: tuple[str, ...] | list[str], valid_ids: set[str]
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