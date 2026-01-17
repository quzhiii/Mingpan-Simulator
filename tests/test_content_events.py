"""Tests for content event system."""

import sys
sys.path.insert(0, 'src')

from xianxia.content import (
    ContentEvent,
    ContentEventPool,
    ContentEventLoader,
    select_content_event,
)


def test_content_event_creation():
    """Test creating a content event from dict."""
    data = {
        "id": "test_event",
        "tags": ["test", "sample"],
        "base_weight_ppm": 100000,
        "text": "Test event text",
        "options": [
            {"text": "Option 1", "effects": [{"stat": "hp", "delta": -10}]}
        ]
    }
    event = ContentEvent(data)
    assert event.id == "test_event"
    assert event.tags == ["test", "sample"]
    assert event.base_weight_ppm == 100000
    assert event.text == "Test event text"
    assert len(event.options) == 1


def test_content_pool_tag_filtering():
    """Test tag-based filtering in event pool."""
    events = [
        ContentEvent({"id": "e1", "tags": ["combat", "danger"], "base_weight_ppm": 100000, "text": "E1", "options": []}),
        ContentEvent({"id": "e2", "tags": ["exploration", "safe"], "base_weight_ppm": 100000, "text": "E2", "options": []}),
        ContentEvent({"id": "e3", "tags": ["combat", "safe"], "base_weight_ppm": 100000, "text": "E3", "options": []}),
    ]
    pool = ContentEventPool(events)

    combat_events = pool.get_by_tag("combat")
    assert len(combat_events) == 2

    safe_events = pool.get_by_tag("safe")
    assert len(safe_events) == 2

    # Multi-tag filtering (any)
    any_match = pool.get_by_tags(["combat", "exploration"], require_all=False)
    assert len(any_match) == 3

    # Multi-tag filtering (all)
    all_match = pool.get_by_tags(["combat", "safe"], require_all=True)
    assert len(all_match) == 1
    assert all_match[0].id == "e3"


def test_weighted_sampling():
    """Test deterministic weighted sampling."""
    import random

    events = [
        ContentEvent({"id": "rare", "tags": [], "base_weight_ppm": 10000, "text": "Rare", "options": []}),
        ContentEvent({"id": "common", "tags": [], "base_weight_ppm": 100000, "text": "Common", "options": []}),
        ContentEvent({"id": "uncommon", "tags": [], "base_weight_ppm": 50000, "text": "Uncommon", "options": []}),
    ]
    pool = ContentEventPool(events)

    # Use seeded RNG for determinism
    rng = random.Random(12345)

    results = {}
    for _ in range(100):
        event = pool.sample_weighted(rng)
        results[event.id] = results.get(event.id, 0) + 1

    # Common should appear most often
    assert results["common"] > results["uncommon"]
    assert results["uncommon"] > results.get("rare", 0)


def test_content_loader():
    """Test loading events from YAML files."""
    loader = ContentEventLoader()
    pools = loader.load_all()

    # Check that pools were loaded
    assert len(pools) >= 2

    # Check real world events
    real_world_pool = loader.get_real_world_pool()
    assert len(real_world_pool.events) >= 30

    # Check xianxia events
    xianxia_pool = loader.get_xianxia_pool()
    assert len(xianxia_pool.events) >= 30


def test_select_content_event():
    """Test selecting events based on context."""
    # Test real world selection
    event = select_content_event(
        chapter="real_world",
        world_seed=12345,
        turn=5,
        context={"age_group": "teen"}
    )
    assert event is not None
    assert isinstance(event, ContentEvent)

    # Test xianxia selection
    event = select_content_event(
        chapter="xianxia",
        world_seed=12345,
        turn=1,
        context={"realm": "mortal"}
    )
    assert event is not None
    assert isinstance(event, ContentEvent)

    # Test determinism - same seed should give same event
    event1 = select_content_event(
        chapter="real_world",
        world_seed=99999,
        turn=10
    )
    event2 = select_content_event(
        chapter="real_world",
        world_seed=99999,
        turn=10
    )
    assert event1.id == event2.id


def test_event_effects():
    """Test that event options have effects."""
    loader = ContentEventLoader()
    pool = loader.get_real_world_pool()

    # Find an event with options
    for event in pool.events:
        if event.options:
            option = event.options[0]
            assert "text" in option
            assert "effects" in option
            break
    else:
        assert False, "No events with options found"


if __name__ == "__main__":
    print("Running content event tests...")
    test_content_event_creation()
    print("  [OK] Content event creation")
    test_content_pool_tag_filtering()
    print("  [OK] Tag filtering")
    test_weighted_sampling()
    print("  [OK] Weighted sampling")
    test_content_loader()
    print("  [OK] Content loader")
    test_select_content_event()
    print("  [OK] Content selection")
    test_event_effects()
    print("  [OK] Event effects")
    print("\nAll tests passed!")
