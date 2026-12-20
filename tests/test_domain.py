"""Tests for the M1 puzzle domain models and deterministic structural checks."""

from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from football_turtle_soup import (
    CausalRelation,
    Character,
    Difficulty,
    Event,
    Fact,
    Proposition,
    Puzzle,
    TemporalRelation,
    World,
)

_REQUIRED_TEXT_CASES = [
    (Character, {"id": "player", "name": "Player"}, "name"),
    (
        Event,
        {"id": "event", "description": "A goal", "participant_ids": []},
        "description",
    ),
    (
        Proposition,
        {"subject_id": "player", "predicate": "scored", "object": True},
        "predicate",
    ),
    (
        Fact,
        {"id": "fact", "statement": "A goal was scored", "related_event_ids": []},
        "statement",
    ),
    (
        CausalRelation,
        {
            "id": "relation",
            "cause_event_ids": ["cause"],
            "effect_event_id": "effect",
            "explanation": "The cause produced the effect.",
        },
        "explanation",
    ),
    (Puzzle, None, "title"),
    (Puzzle, None, "category"),
    (Puzzle, None, "surface"),
    (Puzzle, None, "solution"),
]


def _world_data(puzzle: Puzzle) -> dict[str, Any]:
    """Return mutable JSON-compatible world data derived from the football fixture."""
    return deepcopy(puzzle.world.model_dump(mode="json"))


def _valid_world_data() -> dict[str, Any]:
    """Return a minimal acyclic world for focused validation cases."""
    return {
        "characters": [{"id": "player", "name": "Player"}],
        "events": [
            {"id": "a", "description": "First event", "participant_ids": ["player"]},
            {"id": "b", "description": "Second event", "participant_ids": []},
            {"id": "c", "description": "Third event", "participant_ids": []},
        ],
        "facts": [
            {
                "id": "fact-a",
                "statement": "A fact",
                "related_event_ids": ["a"],
            }
        ],
        "causal_relations": [],
        "temporal_relations": [],
    }


def test_football_fixture_constructs_all_domain_models(football_puzzle: Puzzle) -> None:
    """The realistic fixture exercises all domain model types."""
    assert football_puzzle.category == "Champions League Final"
    assert any(
        character.name == "Lionel Messi"
        for character in football_puzzle.world.characters
    )
    assert isinstance(football_puzzle.world, World)
    assert isinstance(football_puzzle.world.events[0], Event)
    assert isinstance(football_puzzle.world.facts[0].proposition, Proposition)
    assert football_puzzle.world.facts[1].proposition is None
    assert isinstance(football_puzzle.world.causal_relations[0], CausalRelation)
    assert isinstance(football_puzzle.world.temporal_relations[0], TemporalRelation)
    assert isinstance(football_puzzle.difficulty, Difficulty)
    assert football_puzzle.topic == "2011 FC Barcelona vs Manchester United"
    assert football_puzzle.applied_constraints


def test_json_round_trip_preserves_puzzle(football_puzzle: Puzzle) -> None:
    """A complete puzzle can be serialized and validated back from JSON."""
    restored = Puzzle.model_validate_json(football_puzzle.model_dump_json())

    assert restored == football_puzzle


@pytest.mark.parametrize(
    ("constructor", "data"),
    [
        (Character, {"id": 12, "name": "Player"}),
        (Event, {"id": "event", "description": "Goal", "participant_ids": "player"}),
        (
            Proposition,
            {"subject_id": "player", "predicate": "scored", "object": [1]},
        ),
    ],
)
def test_invalid_field_types_are_rejected(
    constructor: type[Any], data: dict[str, Any]
) -> None:
    """Fields do not silently accept values of incompatible types."""
    with pytest.raises(ValidationError):
        constructor.model_validate(data)


def test_missing_required_fields_are_rejected() -> None:
    """Required scalar and collection fields must be supplied."""
    with pytest.raises(ValidationError):
        Event.model_validate({"id": "event", "description": "A goal"})

    with pytest.raises(ValidationError):
        Puzzle.model_validate({"id": "puzzle", "title": "Incomplete"})


@pytest.mark.parametrize(
    ("constructor", "data"),
    [
        (Character, {"id": "", "name": "Player"}),
        (Event, {"id": " ", "description": "Goal", "participant_ids": []}),
        (Proposition, {"subject_id": "\t", "predicate": "scored", "object": True}),
        (Fact, {"id": "fact", "statement": "A fact", "related_event_ids": [""]}),
        (
            CausalRelation,
            {
                "id": "cause",
                "cause_event_ids": ["event"],
                "effect_event_id": " ",
                "explanation": "A cause",
            },
        ),
        (TemporalRelation, {"earlier_event_id": "event", "later_event_id": " "}),
    ],
)
def test_empty_or_whitespace_ids_are_rejected(
    constructor: type[Any], data: dict[str, Any]
) -> None:
    """Entity IDs and references must contain a non-whitespace character."""
    with pytest.raises(ValidationError):
        constructor.model_validate(data)


def test_empty_puzzle_id_is_rejected(football_puzzle: Puzzle) -> None:
    """Puzzle IDs use the same non-blank rule as world entity IDs."""
    data = deepcopy(football_puzzle.model_dump(mode="json"))
    data["id"] = "\n  "

    with pytest.raises(ValidationError):
        Puzzle.model_validate(data)


@pytest.mark.parametrize(
    ("constructor", "payload", "field"), _REQUIRED_TEXT_CASES
)
@pytest.mark.parametrize("invalid_text", ["", " \t\n"])
def test_required_text_fields_reject_empty_or_whitespace(
    constructor: type[Any],
    payload: dict[str, Any] | None,
    field: str,
    invalid_text: str,
    football_puzzle: Puzzle,
) -> None:
    """Required human-readable fields reject empty and whitespace-only values."""
    data = (
        deepcopy(payload)
        if payload is not None
        else deepcopy(football_puzzle.model_dump(mode="json"))
    )
    data[field] = invalid_text

    with pytest.raises(ValidationError):
        constructor.model_validate(data)


@pytest.mark.parametrize(
    ("constructor", "payload", "field"), _REQUIRED_TEXT_CASES
)
def test_required_text_fields_strip_surrounding_whitespace(
    constructor: type[Any],
    payload: dict[str, Any] | None,
    field: str,
    football_puzzle: Puzzle,
) -> None:
    """Required text values are normalized before they enter the domain model."""
    data = (
        deepcopy(payload)
        if payload is not None
        else deepcopy(football_puzzle.model_dump(mode="json"))
    )
    data[field] = "  Normalized text  "

    model = constructor.model_validate(data)

    assert getattr(model, field) == "Normalized text"


def test_optional_description_and_topic_remain_optional(
    football_puzzle: Puzzle,
) -> None:
    """Optional descriptive fields may still be omitted or explicitly null."""
    character = Character.model_validate({"id": "player", "name": "Player"})
    assert character.description is None

    character_with_null_description = Character.model_validate(
        {"id": "player", "name": "Player", "description": None}
    )
    assert character_with_null_description.description is None

    puzzle_data = deepcopy(football_puzzle.model_dump(mode="json"))
    puzzle_data.pop("topic")
    assert Puzzle.model_validate(puzzle_data).topic is None


def test_unsupported_difficulty_is_rejected(football_puzzle: Puzzle) -> None:
    """Difficulty accepts only the four levels defined by the design."""
    data = deepcopy(football_puzzle.model_dump(mode="json"))
    data["difficulty"] = "Legendary"

    with pytest.raises(ValidationError):
        Puzzle.model_validate(data)


@pytest.mark.parametrize(
    "collection",
    [
        "characters",
        "events",
        "facts",
        "causal_relations",
    ],
)
def test_duplicate_ids_are_rejected(
    collection: str, football_puzzle: Puzzle
) -> None:
    """Each ID-bearing world entity collection enforces its own uniqueness."""
    data = _world_data(football_puzzle)
    data[collection].append(deepcopy(data[collection][0]))

    with pytest.raises(ValidationError, match="Duplicate"):
        World.model_validate(data)


@pytest.mark.parametrize(
    ("collection", "field", "invalid_value"),
    [
        ("events", "participant_ids", ["missing-character"]),
        ("facts", "related_event_ids", ["missing-event"]),
        ("causal_relations", "cause_event_ids", ["missing-event"]),
        ("causal_relations", "effect_event_id", "missing-event"),
        ("temporal_relations", "earlier_event_id", "missing-event"),
        ("temporal_relations", "later_event_id", "missing-event"),
    ],
)
def test_invalid_world_references_are_rejected(
    collection: str, field: str, invalid_value: Any
) -> None:
    """Event, fact, causal, and temporal references must resolve."""
    data = _valid_world_data()
    if collection == "events":
        data[collection][0][field] = invalid_value
    elif collection == "facts":
        data[collection][0][field] = invalid_value
    elif collection == "causal_relations":
        data[collection].append(
            {
                "id": "cause",
                "cause_event_ids": ["a"],
                "effect_event_id": "b",
                "explanation": "A cause",
            }
        )
        data[collection][0][field] = invalid_value
    else:
        data[collection].append(
            {"earlier_event_id": "a", "later_event_id": "b"}
        )
        data[collection][0][field] = invalid_value

    with pytest.raises(ValidationError, match=r"reference\(s\) do not exist"):
        World.model_validate(data)


def test_disclosed_fact_must_exist(football_puzzle: Puzzle) -> None:
    """Only facts in the world can be explicitly disclosed by a puzzle."""
    data = deepcopy(football_puzzle.model_dump(mode="json"))
    data["disclosed_fact_ids"] = ["unknown-fact"]

    with pytest.raises(ValidationError, match=r"reference\(s\) do not exist"):
        Puzzle.model_validate(data)


def test_duplicate_references_are_rejected(football_puzzle: Puzzle) -> None:
    """All ID collections representing references reject repeated entries."""
    with pytest.raises(ValidationError, match="Duplicate Event participant"):
        Event.model_validate(
            {"id": "event", "description": "A goal", "participant_ids": ["p", "p"]}
        )

    with pytest.raises(ValidationError, match="Duplicate Fact related event"):
        Fact.model_validate(
            {
                "id": "fact",
                "statement": "A fact",
                "related_event_ids": ["event", "event"],
            }
        )

    with pytest.raises(ValidationError, match="Duplicate CausalRelation cause"):
        CausalRelation.model_validate(
            {
                "id": "cause",
                "cause_event_ids": ["event", "event"],
                "effect_event_id": "effect",
                "explanation": "A cause",
            }
        )

    puzzle_data = deepcopy(football_puzzle.model_dump(mode="json"))
    disclosed_id = puzzle_data["disclosed_fact_ids"][0]
    puzzle_data["disclosed_fact_ids"] = [disclosed_id, disclosed_id]
    with pytest.raises(ValidationError, match="Duplicate Puzzle disclosed fact"):
        Puzzle.model_validate(puzzle_data)


def test_causal_relation_requires_a_cause() -> None:
    """An empty cause set is structurally invalid."""
    data = _valid_world_data()
    data["causal_relations"] = [
        {
            "id": "cause",
            "cause_event_ids": [],
            "effect_event_id": "b",
            "explanation": "Missing cause",
        }
    ]

    with pytest.raises(ValidationError, match="at least one cause"):
        World.model_validate(data)


def test_self_referential_relations_are_rejected() -> None:
    """Temporal and causal relations cannot refer back to the same event."""
    temporal_data = _valid_world_data()
    temporal_data["temporal_relations"] = [
        {"earlier_event_id": "a", "later_event_id": "a"}
    ]
    with pytest.raises(ValidationError, match="before itself"):
        World.model_validate(temporal_data)

    causal_data = _valid_world_data()
    causal_data["causal_relations"] = [
        {
            "id": "cause",
            "cause_event_ids": ["a"],
            "effect_event_id": "a",
            "explanation": "Self-cause",
        }
    ]
    with pytest.raises(ValidationError, match="as one of its causes"):
        World.model_validate(causal_data)


def test_temporal_graph_must_be_acyclic() -> None:
    """A directed temporal cycle is rejected."""
    data = _valid_world_data()
    data["temporal_relations"] = [
        {"earlier_event_id": "a", "later_event_id": "b"},
        {"earlier_event_id": "b", "later_event_id": "c"},
        {"earlier_event_id": "c", "later_event_id": "a"},
    ]

    with pytest.raises(ValidationError, match="Temporal graph must be acyclic"):
        World.model_validate(data)


def test_causal_graph_must_be_acyclic() -> None:
    """A directed causal cycle is rejected independently of temporal order."""
    data = _valid_world_data()
    data["causal_relations"] = [
        {
            "id": "a-causes-b",
            "cause_event_ids": ["a"],
            "effect_event_id": "b",
            "explanation": "First edge",
        },
        {
            "id": "b-causes-c",
            "cause_event_ids": ["b"],
            "effect_event_id": "c",
            "explanation": "Second edge",
        },
        {
            "id": "c-causes-a",
            "cause_event_ids": ["c"],
            "effect_event_id": "a",
            "explanation": "Cycle-closing edge",
        },
    ]

    with pytest.raises(ValidationError, match="Causal graph must be acyclic"):
        World.model_validate(data)


def test_disconnected_temporal_and_causal_components_are_valid() -> None:
    """Both DAG validators accept two independent event components."""
    data = _valid_world_data()
    data["events"].append(
        {"id": "d", "description": "Fourth event", "participant_ids": []}
    )
    data["temporal_relations"] = [
        {"earlier_event_id": "a", "later_event_id": "b"},
        {"earlier_event_id": "c", "later_event_id": "d"},
    ]
    data["causal_relations"] = [
        {
            "id": "cause-a-b",
            "cause_event_ids": ["a"],
            "effect_event_id": "b",
            "explanation": "First independent component",
        },
        {
            "id": "cause-c-d",
            "cause_event_ids": ["c"],
            "effect_event_id": "d",
            "explanation": "Second independent component",
        },
    ]

    world = World.model_validate(data)

    assert len(world.temporal_relations) == 2
    assert len(world.causal_relations) == 2


def test_multiple_causes_are_supported() -> None:
    """A single effect may reference multiple distinct cause events."""
    data = _valid_world_data()
    data["causal_relations"] = [
        {
            "id": "joint-cause",
            "cause_event_ids": ["a", "b"],
            "effect_event_id": "c",
            "explanation": "Both events contributed to the effect.",
        }
    ]

    world = World.model_validate(data)

    assert world.causal_relations[0].cause_event_ids == ("a", "b")


def test_multiple_cause_relations_can_share_a_downstream_effect() -> None:
    """Distinct multi-cause relations may converge without creating a cycle."""
    data = _valid_world_data()
    data["causal_relations"] = [
        {
            "id": "first-cause-set",
            "cause_event_ids": ["a", "b"],
            "effect_event_id": "d",
            "explanation": "The first combination contributes to event d.",
        },
        {
            "id": "second-cause-set",
            "cause_event_ids": ["b", "c"],
            "effect_event_id": "d",
            "explanation": "The second combination contributes to event d.",
        },
    ]
    data["events"].append(
        {"id": "d", "description": "Fourth event", "participant_ids": []}
    )

    world = World.model_validate(data)

    assert world.causal_relations[0].effect_event_id == "d"
    assert world.causal_relations[1].effect_event_id == "d"


def test_temporal_order_does_not_create_causal_relation() -> None:
    """An acyclic temporal ordering is valid without any causal assertion."""
    data = _valid_world_data()
    data["temporal_relations"] = [
        {"earlier_event_id": "a", "later_event_id": "b"}
    ]

    world = World.model_validate(data)

    assert world.temporal_relations
    assert world.causal_relations == ()


def test_validated_puzzle_and_world_are_deeply_immutable(
    football_puzzle: Puzzle,
) -> None:
    """Frozen models and tuple collections block ordinary nested mutation."""
    with pytest.raises(ValidationError, match="frozen"):
        football_puzzle.world.events = ()

    with pytest.raises(ValidationError, match="frozen"):
        football_puzzle.world.events[0].description = "Changed after validation"

    with pytest.raises(AttributeError):
        football_puzzle.world.events[0].participant_ids.append("another-player")

    with pytest.raises(TypeError):
        football_puzzle.tags[0] = "changed"

    with pytest.raises(ValidationError, match="frozen"):
        football_puzzle.tags += ("new-tag",)


def test_model_copy_updates_are_revalidated(football_puzzle: Puzzle) -> None:
    """The supported copy API cannot bypass cross-model domain validation."""
    with pytest.raises(ValidationError, match=r"reference\(s\) do not exist"):
        football_puzzle.model_copy(update={"disclosed_fact_ids": ("missing",)})