"""
Xianxia World Engine - FastAPI Backend

REST API for the cultivation simulator game engine.
All game interactions go through this API to ensure event sourcing
and determinism.
"""

import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from xianxia.engine.state import WorldState, EntityState, Clock
from xianxia.engine.hashing import compute_state_hash
from xianxia.engine.queue import EventQueue
from xianxia.engine.events.models import (
    GameEvent,
    create_game_start_event,
    create_turn_end_event,
    create_move_event,
    create_item_acquired_event,
    create_heal_event,
    create_item_consumed_event,
    create_meditation_complete_event,
    create_event,
)
from xianxia.engine.events.event_types import EventType
from xianxia.engine.events.payloads import (
    MetaphysicsProfileCreatedPayload,
    MetaphysicsEffectAppliedPayload,
)
from xianxia.metaphysics.bazi_engine import BaZiEngine
from xianxia.cli.paths import get_saves_dir, get_data_dir

# ============================================================================
# Pydantic Models for API
# ============================================================================


class NewGameRequest(BaseModel):
    """Request to create a new game"""
    seed: int = Field(default=12345, description="World seed for determinism")
    birth_datetime: Optional[str] = Field(
        default="1990-01-01T00:00:00",
        description="Birth datetime for character"
    )
    city: Optional[str] = Field(default="Beijing", description="Birth city")
    timezone: Optional[str] = Field(default="Asia/Shanghai", description="Timezone")
    occupation: Optional[str] = Field(default="Freelancer", description="Occupation")


class StepRequest(BaseModel):
    """Request to advance the game by one step"""
    event_log: list[dict] = Field(description="Current event log")
    action: str = Field(description="Action to take: move, loot, choice, etc.")
    params: dict[str, Any] = Field(default_factory=dict, description="Action parameters")


class SaveLoadRequest(BaseModel):
    """Request to save/load game state"""
    event_log: list[dict] = Field(description="Current event log")
    slot: str = Field(default="save_1", description="Save slot name")


class StateResponse(BaseModel):
    """Response with current game state"""
    state: dict[str, Any]
    state_hash: str
    turn: int
    available_actions: list[str]


class StepResponse(BaseModel):
    """Response after taking a step"""
    state: dict[str, Any]
    state_hash: str
    turn: int
    new_events: list[dict]
    current_event: Optional[dict[str, Any]] = None


class SaveResponse(BaseModel):
    """Response after saving"""
    success: bool
    slot: str
    timestamp: str


class ReplayResponse(BaseModel):
    """Response after replay verification"""
    success: bool
    original_hash: str
    replay_hash: str
    match: bool


# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(
    title="Xianxia World Engine API",
    description="REST API for the cultivation simulator",
    version="0.2.0"
)

# Enable CORS for web frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# In-Memory Game State (for demo purposes)
# =================================================================##

# In production, this would be managed per session/user
_games: dict[str, dict] = {}


def create_initial_state(seed: int, birth_info: Optional[dict] = None) -> WorldState:
    """Create initial game state"""
    return WorldState(
        world_seed=seed,
        turn_count=0,
        clock=Clock(year=1, month=1, day=1, hour=0),
        player=EntityState(
            entity_id="player",
            name="道友",
            hp=100000,
            max_hp=100000,
            essence=50000,
            max_essence=50000,
            location="origin",
            innate_stats={},
            constraints=[],
            inventory={"potion": 3},
            karma_vector={"virtue": 500000, "anger": 0, "greed": 0, "ignorance": 0, "jealousy": 0, "pride": 0},
        )
    )


def events_from_dicts(event_dicts: list[dict]) -> list[GameEvent]:
    """Convert list of dicts to GameEvent objects"""
    events = []
    for ed in event_dicts:
        events.append(GameEvent(**ed))
    return events


def state_to_dict(state: WorldState) -> dict:
    """Convert WorldState to dict for JSON response"""
    return {
        "world_seed": state.world_seed,
        "turn_count": state.turn_count,
        "clock": {
            "year": state.clock.year,
            "month": state.clock.month,
            "day": state.clock.day,
            "hour": state.clock.hour,
        },
        "player": {
            "entity_id": state.player.entity_id,
            "name": state.player.name,
            "hp": state.player.hp,
            "max_hp": state.player.max_hp,
            "essence": state.player.essence,
            "max_essence": state.player.max_essence,
            "location": state.player.location,
            "realm": state.player.realm,
            "innate_stats": state.player.innate_stats,
            "inventory": state.player.inventory,
            "karma_vector": state.player.karma_vector,
            "constraints": state.player.constraints,
        }
    }


# ============================================================================
# API Endpoints
# ============================================================================


@app.get("/")
async def root():
    """Root endpoint - API info"""
    return {
        "name": "Xianxia World Engine API",
        "version": "0.2.0",
        "status": "running"
    }


@app.post("/api/new_game", response_model=StateResponse)
async def new_game(request: NewGameRequest) -> StateResponse:
    """
    Create a new game session.

    Initializes a new game state with the given seed and birth information.
    Generates Bazi (Four Pillars) profile and applies metaphysics effects.
    Returns the initial state and event log.
    """
    # Create initial state
    initial_state = create_initial_state(request.seed)

    # Initialize Bazi engine
    bazi_engine = BaZiEngine()

    # Calculate Bazi profile from birth datetime
    bazi_result = bazi_engine.calculate(request.birth_datetime)

    # Generate innate stats based on Bazi
    # Map five elements to innate stats (using ppm units)
    innate_stats = {}
    element_stat_map = {
        "wood": "constitution",    # 体质
        "fire": "spirituality",    # 灵性
        "earth": "stability",      # 稳重
        "metal": "willpower",      # 意志
        "water": "wisdom",         # 智慧
    }

    for elem, ppm in bazi_result["element_vector_ppm"].items():
        stat_name = element_stat_map[elem]
        # Scale ppm to innate stat range (base 1,000,000 +/- element strength)
        innate_stats[stat_name] = 1000000 + (ppm - 200000)  # Center around 1M

    # Add special stats based on day master and strength
    innate_stats["bazi_potential"] = bazi_result["dm_strength_ppm"]

    # Generate constraints based on Bazi
    constraints = []
    day_master = bazi_result["day_master"]
    favored = bazi_result.get("favored_elements", [])

    # Add favored element constraints
    for elem in favored:
        constraints.append(f"favored_{elem}")

    # Add occupation-based constraints
    if request.occupation:
        constraints.append(f"occupation_{request.occupation.lower().replace(' ', '_')}")

    # Create event queue
    queue = EventQueue()

    # 1. Game start event
    game_start_event = create_game_start_event(request.seed)
    queue.enqueue(game_start_event)

    # 2. Metaphysics profile created event
    profile_payload = MetaphysicsProfileCreatedPayload(
        kind="METAPHYSICS_PROFILE_CREATED",
        profile_id=f"bazi_{request.seed}",
        birth_datetime=request.birth_datetime,
        timezone=request.timezone or "Asia/Shanghai",
        city=request.city,
        true_solar_time_iso=request.birth_datetime,
        bazi_data=bazi_result,
    )
    profile_event = create_event(
        EventType.METAPHYSICS_PROFILE_CREATED,
        profile_payload,
        turn=0
    )
    queue.enqueue(profile_event)

    # 3. Metaphysics effect applied event
    effect_payload = MetaphysicsEffectAppliedPayload(
        kind="METAPHYSICS_EFFECT_APPLIED",
        target_entity_id="player",
        innate_stats=innate_stats,
        constraints=constraints,
    )
    effect_event = create_event(
        EventType.METAPHYSICS_EFFECT_APPLIED,
        effect_payload,
        turn=0
    )
    queue.enqueue(effect_event)

    # Process all events
    final_state, event_log = queue.process(initial_state)

    # Convert to response
    state_dict = state_to_dict(final_state)
    state_hash = compute_state_hash(final_state)

    # Store in memory (in production, use session ID)
    game_id = f"game_{request.seed}_{datetime.now().timestamp()}"
    _games[game_id] = {
        "state": final_state,
        "event_log": event_log,
    }

    return StateResponse(
        state=state_dict,
        state_hash=state_hash,
        turn=0,
        available_actions=["move", "loot", "rest", "choice", "end_turn"]
    )


@app.post("/api/step", response_model=StepResponse)
async def step(request: StepRequest) -> StepResponse:
    """
    Advance the game by processing an action.

    Actions create events which are applied to the state.
    The event log is updated and returned.
    """
    # Reconstruct current state from event log
    seed = request.params.get("seed", 12345)
    initial_state = create_initial_state(seed)

    # Load and process existing events
    events = events_from_dicts(request.event_log)
    queue = EventQueue()

    # Add new action event based on action type
    turn = request.params.get("turn", 1)

    if request.action == "move":
        target = request.params.get("target", "forest")
        from_loc = request.params.get("from", "origin")
        new_event = create_move_event("player", from_loc, target, turn=turn)
    elif request.action == "loot":
        item_id = request.params.get("item_id", "herb")
        quantity = request.params.get("quantity", 1)
        new_event = create_item_acquired_event("player", item_id, quantity, "loot", turn=turn)
    elif request.action == "rest":
        # Generate meditation complete event (essence_gained: 5000 = +5 essence)
        essence_gained = request.params.get("essence_gained", 5000)
        duration = request.params.get("duration", 1)
        new_event = create_meditation_complete_event(
            "player",
            duration_ticks=duration,
            essence_gained=essence_gained,
            turn=turn
        )
    elif request.action == "end_turn":
        # Generate turn end event
        new_event = create_turn_end_event(turn)
    else:
        # Default: turn end event
        new_event = create_turn_end_event(turn)

    queue.extend(events)
    queue.enqueue(new_event)

    # Process all events
    current_state, full_event_log = queue.process(initial_state)

    # Get only new events
    new_events = full_event_log[len(events):]

    return StepResponse(
        state=state_to_dict(current_state),
        state_hash=compute_state_hash(current_state),
        turn=current_state.turn_count,
        new_events=[e.model_dump() for e in new_events],
    )


@app.get("/api/state")
async def get_state(event_log: str | None = None, seed: int = 12345) -> StateResponse:
    """
    Get the current game state from an event log.

    Replays the event log to compute the current state.
    """
    if event_log:
        # Parse event log from JSON string
        try:
            event_dicts = json.loads(event_log)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid event_log JSON")
    else:
        event_dicts = []

    # Reconstruct state
    initial_state = create_initial_state(seed)
    events = events_from_dicts(event_dicts)

    if events:
        queue = EventQueue()
        queue.extend(events)
        current_state, _ = queue.process(initial_state)
    else:
        current_state = initial_state

    return StateResponse(
        state=state_to_dict(current_state),
        state_hash=compute_state_hash(current_state),
        turn=current_state.turn_count,
        available_actions=["move", "loot", "rest", "choice"]
    )


@app.post("/api/save", response_model=SaveResponse)
async def save_game(request: SaveLoadRequest) -> SaveResponse:
    """
    Save the current game to a file.

    Saves the event log to a JSONL file in the saves directory.
    """
    saves_dir = get_saves_dir()
    save_path = saves_dir / f"{request.slot}.jsonl"

    # Write event log
    with open(save_path, 'w', encoding='utf-8') as f:
        for event_dict in request.event_log:
            f.write(json.dumps(event_dict, ensure_ascii=False) + '\n')

    timestamp = datetime.now().isoformat()

    return SaveResponse(
        success=True,
        slot=request.slot,
        timestamp=timestamp
    )


@app.post("/api/load", response_model=StepResponse)
async def load_game(request: SaveLoadRequest) -> StepResponse:
    """
    Load a saved game from a file.

    Reads the event log from a JSONL file and returns the current state.
    """
    saves_dir = get_saves_dir()
    save_path = saves_dir / f"{request.slot}.jsonl"

    if not save_path.exists():
        raise HTTPException(status_code=404, detail=f"Save slot '{request.slot}' not found")

    # Load event log
    events = []
    with open(save_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                events.append(GameEvent(**json.loads(line)))

    # Get seed from first event (game_start)
    seed = 12345
    if events and events[0].payload.kind == "game_start":
        seed = events[0].payload.world_seed

    # Process events
    initial_state = create_initial_state(seed)
    queue = EventQueue()
    queue.extend(events)
    current_state, _ = queue.process(initial_state)

    return StepResponse(
        state=state_to_dict(current_state),
        state_hash=compute_state_hash(current_state),
        turn=current_state.turn_count,
        new_events=[e.model_dump() for e in events],
    )


@app.post("/api/replay", response_model=ReplayResponse)
async def replay_verify(request: SaveLoadRequest) -> ReplayResponse:
    """
    Verify that replaying the event log produces the same StateHash.

    This is the core determinism check for the engine.
    """
    # First pass: compute original hash
    seed = 12345  # Extract from event log in production
    initial_state = create_initial_state(seed)

    events = events_from_dicts(request.event_log)

    queue = EventQueue()
    queue.extend(events)
    state1, _ = queue.process(initial_state)
    hash1 = compute_state_hash(state1)

    # Second pass: replay
    queue2 = EventQueue()
    queue2.extend(events)
    state2, _ = queue2.process(initial_state)
    hash2 = compute_state_hash(state2)

    match = hash1 == hash2

    return ReplayResponse(
        success=True,
        original_hash=hash1,
        replay_hash=hash2,
        match=match
    )


@app.get("/api/profile")
async def get_profile():
    """
    Get character profile information.

    Returns profile data if a character has been created.
    """
    profile_path = get_saves_dir() / "character_profile.json"

    if not profile_path.exists():
        raise HTTPException(status_code=404, detail="No character profile found")

    with open(profile_path, 'r', encoding='utf-8') as f:
        profile = json.load(f)

    return profile


# ============================================================================
# Development Server
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)
