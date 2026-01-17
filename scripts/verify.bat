@echo off
REM Xianxia World Engine - Determinism Verification Script (Windows)
REM Validates that game replay produces identical StateHash

setlocal enabledelayedexpansion

echo ===================================
echo Xianxia World Engine - Verify
echo ===================================
echo.

REM Script directory
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..

cd /d "%PROJECT_ROOT%"

REM Step 1: Run pytest
echo Step 1: Running pytest...
python -m pytest tests/ -q --tb=no
if %ERRORLEVEL% NEQ 0 (
    echo [FAIL] Tests failed
    exit /b 1
)
echo [OK] All tests passed
echo.

REM Step 2: Determinism test via Python
echo Step 2: Running determinism test...
python -c "import sys; sys.path.insert(0, 'src'); exec('''
import json
import tempfile
from pathlib import Path

from xianxia.engine.state import WorldState, EntityState, Clock
from xianxia.engine.hashing import compute_state_hash
from xianxia.engine.queue import EventQueue
from xianxia.engine.events.models import create_game_start_event, create_move_event, create_turn_end_event, GameEvent

SEED = 12345

def run_game():
    initial_state = WorldState(
        world_seed=SEED,
        turn_count=0,
        clock=Clock(year=1, month=1, day=1, hour=0),
        player=EntityState(
            entity_id=\"player\",
            name=\"Test Player\",
            hp=100000,
            max_hp=100000,
            essence=50000,
            max_essence=50000,
            location=\"origin\",
            innate_stats={},
            constraints=[],
            inventory={\"potion\": 3},
        )
    )

    events = [
        create_game_start_event(SEED),
        create_move_event(\"player\", \"origin\", \"forest\", turn=1),
        create_turn_end_event(1),
        create_move_event(\"player\", \"forest\", \"mountain\", turn=2),
        create_turn_end_event(2),
    ]

    queue = EventQueue()
    queue.extend(events)
    final_state, event_log = queue.process(initial_state)

    event_jsons = [e.model_dump_json() for e in event_log]
    final_hash = compute_state_hash(final_state)

    return event_jsons, final_hash

print(\"  Running game session 1...\")
events1, hash1 = run_game()
print(f\"  Session 1 StateHash: {hash1[:16]}...\")

print(\"  Replaying game session 2...\")
with tempfile.NamedTemporaryFile(mode=\"w\", suffix=\".jsonl\", delete=False) as f:
    log_path = f.name
    for event_json in events1:
        f.write(event_json + \"\\n\")

initial_state = WorldState(
    world_seed=SEED,
    turn_count=0,
    clock=Clock(year=1, month=1, day=1, hour=0),
    player=EntityState(
        entity_id=\"player\",
        name=\"Test Player\",
        hp=100000,
        max_hp=100000,
        essence=50000,
        max_essence=50000,
        location=\"origin\",
        innate_stats={},
        constraints=[],
        inventory={\"potion\": 3},
    )
)

events_reloaded = []
with open(log_path, \"r\") as f:
    for line in f:
        if line.strip():
            events_reloaded.append(GameEvent(**json.loads(line)))

queue = EventQueue()
queue.extend(events_reloaded)
final_state2, _ = queue.process(initial_state)
hash2 = compute_state_hash(final_state2)

print(f\"  Session 2 StateHash: {hash2[:16]}...\")

Path(log_path).unlink()

if hash1 == hash2:
    print(\"\")
    print(\"  OK StateHash MATCHES - determinism verified!\")
    sys.exit(0)
else:
    print(\"\")
    print(\"  FAIL StateHash MISMATCH - determinism FAILED!\")
    print(f\"    Hash1: {hash1}\")
    print(f\"    Hash2: {hash2}\")
    sys.exit(1)
''')"
if %ERRORLEVEL% NEQ 0 (
    echo [FAIL] Determinism check failed
    exit /b 1
)
echo [OK] Determinism verified
echo.

REM Summary
echo ===================================
echo ALL CHECKS PASSED
echo ===================================
echo.
echo The engine is deterministic and ready for production.
