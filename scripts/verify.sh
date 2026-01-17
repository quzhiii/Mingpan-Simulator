#!/bin/bash
# Xianxia World Engine - Determinism Verification Script
# Validates that game replay produces identical StateHash

set -e

echo "==================================="
echo "Xianxia World Engine - Verify"
echo "==================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# Step 1: Run pytest
echo "Step 1: Running pytest..."
if python -m pytest tests/ -q --tb=no; then
    echo -e "${GREEN}[OK]${NC} All tests passed"
else
    echo -e "${RED}[FAIL]${NC} Tests failed"
    exit 1
fi
echo ""

# Step 2: Determinism test via Python
echo "Step 2: Running determinism test..."
python -c "
import sys
sys.path.insert(0, 'src')

import json
import tempfile
from pathlib import Path

from xianxia.engine.state import WorldState, EntityState, Clock
from xianxia.engine.hashing import compute_state_hash
from xianxia.engine.queue import EventQueue
from xianxia.engine.events.models import create_game_start_event, create_move_event, create_turn_end_event

# Use a fixed seed
SEED = 12345

def run_game():
    '''Run a short game and return events and final hash'''
    # Create initial state
    initial_state = WorldState(
        world_seed=SEED,
        turn_count=0,
        clock=Clock(year=1, month=1, day=1, hour=0),
        player=EntityState(
            entity_id='player',
            name='Test Player',
            hp=100000,
            max_hp=100000,
            essence=50000,
            max_essence=50000,
            location='origin',
            innate_stats={},
            constraints=[],
            inventory={'potion': 3},
        )
    )

    # Create events
    events = [
        create_game_start_event(SEED),
        create_move_event('player', 'origin', 'forest', turn=1),
        create_turn_end_event(1),
        create_move_event('player', 'forest', 'mountain', turn=2),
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

# Run first game
print('  Running game session 1...')
events1, hash1 = run_game()
print(f'  Session 1 StateHash: {hash1[:16]}...')

# Replay with same events
print('  Replaying game session 2...')
import tempfile
with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
    log_path = f.name
    for event_json in events1:
        f.write(event_json + '\\n')

# Load events and replay
initial_state = WorldState(
    world_seed=SEED,
    turn_count=0,
    clock=Clock(year=1, month=1, day=1, hour=0),
    player=EntityState(
        entity_id='player',
        name='Test Player',
        hp=100000,
        max_hp=100000,
        essence=50000,
        max_essence=50000,
        location='origin',
        innate_stats={},
        constraints=[],
        inventory={'potion': 3},
    )
)

from xianxia.engine.events.models import GameEvent
events_reloaded = []
with open(log_path, 'r') as f:
    for line in f:
        if line.strip():
            events_reloaded.append(GameEvent(**json.loads(line)))

queue = EventQueue()
queue.extend(events_reloaded)
final_state2, _ = queue.process(initial_state)
hash2 = compute_state_hash(final_state2)

print(f'  Session 2 StateHash: {hash2[:16]}...')

# Clean up
Path(log_path).unlink()

# Compare
if hash1 == hash2:
    print('')
    print('  ✓ StateHash MATCHES - determinism verified!')
    sys.exit(0)
else:
    print('')
    print('  ✗ StateHash MISMATCH - determinism FAILED!')
    print(f'    Hash1: {hash1}')
    print(f'    Hash2: {hash2}')
    sys.exit(1)
"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}[OK]${NC} Determinism verified"
else
    echo -e "${RED}[FAIL]${NC} Determinism check failed"
    exit 1
fi
echo ""

# Summary
echo "==================================="
echo -e "${GREEN}ALL CHECKS PASSED${NC}"
echo "==================================="
echo ""
echo "The engine is deterministic and ready for production."
