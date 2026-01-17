#!/usr/bin/env python
"""Xianxia World Engine - Determinism Verification Script

Validates that game replay produces identical StateHash.
"""

import sys
import json
import tempfile
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from xianxia.engine.state import WorldState, EntityState, Clock
from xianxia.engine.hashing import compute_state_hash
from xianxia.engine.queue import EventQueue
from xianxia.engine.events.models import (
    create_game_start_event,
    create_move_event,
    create_turn_end_event,
    GameEvent
)


def run_game(seed: int = 12345):
    """Run a short game and return events and final hash."""
    # Create initial state
    initial_state = WorldState(
        world_seed=seed,
        turn_count=0,
        clock=Clock(year=1, month=1, day=1, hour=0),
        player=EntityState(
            entity_id="player",
            name="Test Player",
            hp=100000,
            max_hp=100000,
            essence=50000,
            max_essence=50000,
            location="origin",
            innate_stats={},
            constraints=[],
            inventory={"potion": 3},
        )
    )

    # Create events
    events = [
        create_game_start_event(seed),
        create_move_event("player", "origin", "forest", turn=1),
        create_turn_end_event(1),
        create_move_event("player", "forest", "mountain", turn=2),
        create_turn_end_event(2),
    ]

    # Process events
    queue = EventQueue()
    queue.extend(events)
    final_state, event_log = queue.process(initial_state)

    # Return events and hash
    event_jsons = [e.model_dump_json() for e in event_log]
    final_hash = compute_state_hash(final_state)

    return event_jsons, final_hash


def verify_determinism():
    """Verify that replay produces identical StateHash."""
    SEED = 12345

    print("=" * 50)
    print("Xianxia World Engine - Determinism Check")
    print("=" * 50)
    print()

    # Run first game
    print("Running game session 1...")
    events1, hash1 = run_game(SEED)
    print(f"  Session 1 StateHash: {hash1[:16]}...")
    print()

    # Replay with same events
    print("Replaying game session 2...")
    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
        log_path = f.name
        for event_json in events1:
            f.write(event_json + "\n")

    # Load events and replay
    initial_state = WorldState(
        world_seed=SEED,
        turn_count=0,
        clock=Clock(year=1, month=1, day=1, hour=0),
        player=EntityState(
            entity_id="player",
            name="Test Player",
            hp=100000,
            max_hp=100000,
            essence=50000,
            max_essence=50000,
            location="origin",
            innate_stats={},
            constraints=[],
            inventory={"potion": 3},
        )
    )

    events_reloaded = []
    with open(log_path, "r") as f:
        for line in f:
            if line.strip():
                events_reloaded.append(GameEvent(**json.loads(line)))

    queue = EventQueue()
    queue.extend(events_reloaded)
    final_state2, _ = queue.process(initial_state)
    hash2 = compute_state_hash(final_state2)

    print(f"  Session 2 StateHash: {hash2[:16]}...")
    print()

    # Clean up
    Path(log_path).unlink()

    # Compare
    print("=" * 50)
    if hash1 == hash2:
        print("[OK] StateHash MATCHES - determinism verified!")
        print("=" * 50)
        return 0
    else:
        print("[FAIL] StateHash MISMATCH - determinism FAILED!")
        print(f"  Hash1: {hash1}")
        print(f"  Hash2: {hash2}")
        print("=" * 50)
        return 1


if __name__ == "__main__":
    sys.exit(verify_determinism())
