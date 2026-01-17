"""
E2E (End-to-End) Automated Test Suite

Simulates a complete gameplay loop:
1. Real World (birth -> life events -> death/awakening)
2. Bardo (intermediate state -> realm selection -> imprint selection)
3. Xianxia World (cultivation -> events -> ending)
4. Replay verification (StateHash consistency)
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, 'src')

from xianxia.engine.state import WorldState, EntityState, Clock
from xianxia.engine.hashing import compute_state_hash
from xianxia.engine.queue import EventQueue
from xianxia.engine.events.models import (
    GameEvent,
    create_game_start_event,
    create_turn_end_event,
)
from xianxia.content.events import select_content_event
from xianxia.content.bridge import (
    create_reincarnation_bridge,
    ReincarnationPath,
    Chapter,
)


class E2ETestRunner:
    """End-to-end test runner for the complete game loop."""

    def __init__(self, seed: int = 99999):
        """Initialize the test runner.

        Args:
            seed: World seed for determinism
        """
        self.seed = seed
        self.event_log: list[GameEvent] = []
        self.final_hash: str = ""
        self.bridge = create_reincarnation_bridge(seed)
        self.current_chapter = Chapter.REAL_WORLD

    def create_initial_state(self) -> WorldState:
        """Create the initial game state."""
        return WorldState(
            world_seed=self.seed,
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
                realm="mortal",
                innate_stats={},
                constraints=[],
                inventory={"potion": 3},
                karma_vector={
                    "virtue": 500000,
                    "anger": 0,
                    "greed": 0,
                    "ignorance": 0,
                    "jealousy": 0,
                    "pride": 0,
                },
            )
        )

    def run_real_world_phase(self, state: WorldState, turns: int = 10) -> WorldState:
        """Run the real world phase.

        Args:
            state: Initial state
            turns: Number of turns to run

        Returns:
            Final state of real world phase
        """
        print(f"\n=== Real World Phase ({turns} turns) ===")

        queue = EventQueue()
        queue.enqueue(create_game_start_event(self.seed))
        state, log = queue.process(state)
        self.event_log.extend(log)

        for turn in range(1, turns + 1):
            # Select a content event for this turn
            event = select_content_event(
                chapter="real_world",
                world_seed=self.seed,
                turn=turn,
                context={"age_group": "young_adult" if turn < 30 else "adult"}
            )

            if event:
                print(f"  Turn {turn}: {event.id} - {event.text[:30]}...")

                # Apply event effects (simplified)
                # In real game, this would be done through event projection
                karma_changes = event.options[0].get("effects", [])
                for effect in karma_changes:
                    if isinstance(effect, dict):
                        stat = effect.get("stat", "")
                        delta = effect.get("delta", 0)
                        if stat.startswith("karma_"):
                            karma_type = stat.replace("karma_", "")
                            if karma_type in state.player.karma_vector:
                                state.player.karma_vector[karma_type] = max(
                                    0,
                                    state.player.karma_vector[karma_type] + delta
                                )

            # End turn event
            queue.enqueue(create_turn_end_event(turn))

        state, log = queue.process(state)
        self.event_log.extend(log)

        print(f"  Real World phase complete. HP: {state.player.hp}")
        return state

    def trigger_death_or_awakening(self, state: WorldState) -> dict:
        """Trigger death or awakening to enter bardo.

        Args:
            state: Current state

        Returns:
            Bardo state information
        """
        print(f"\n=== Death/Awakening Trigger ===")

        # Force death for testing
        state.player.hp = 0

        path = self.bridge.get_trigger_path(state.player.hp)
        print(f"  Path: {path.value}")

        death_context = {
            "path": path,
            "turn": state.turn_count,
            "hp": state.player.hp,
            "karma": state.player.karma_vector
        }

        bardo_state = self.bridge.enter_bardo(death_context)
        print(f"  Entered bardo. Turns remaining: {bardo_state['turns_remaining']}")
        print(f"  {bardo_state['message'][:100]}...")

        self.current_chapter = Chapter.BARDO
        return bardo_state

    def run_bardo_phase(self) -> dict:
        """Run the bardo phase (realm/imprint selection).

        Returns:
            Transition info to xianxia world
        """
        print(f"\n=== Bardo Phase ===")

        # Get available realms
        karma_vector = {"virtue": 700000, "anger": 100000, "greed": 100000}
        realms = self.bridge.get_available_realms(karma_vector)

        print(f"  Available realms:")
        for realm in realms[:3]:
            print(f"    - {realm['name']}")

        # Get available imprints
        imprints = self.bridge.get_available_imprints(karma_vector)

        print(f"  Available imprints:")
        for imprint in imprints:
            print(f"    - {imprint.name} ({imprint.rarity})")

        # Auto-select for testing (first realm, first imprint)
        selected_realm = realms[0]["id"]
        selected_imprint = imprints[0].id

        print(f"  Selected realm: {selected_realm}")
        print(f"  Selected imprint: {imprints[0].name}")

        # Transition
        transition = self.bridge.transition_to_xianxia(selected_realm, selected_imprint)

        print(f"  Transitioned to xianxia world!")
        self.current_chapter = Chapter.XIANXIA

        return transition

    def run_xianxia_phase(self, state: WorldState, turns: int = 10) -> WorldState:
        """Run the xianxia cultivation phase.

        Args:
            state: State after bardo (will be modified for xianxia)
            turns: Number of cultivation turns

        Returns:
            Final state of xianxia phase
        """
        print(f"\n=== Xianxia Phase ({turns} turns) ===")

        # Modify state for xianxia world
        state.player.realm = "outer_disciple"
        state.player.location = "sect_entrance"
        state.player.hp = 100000  # Revive with full HP
        state.player.essence = 80000  # Boosted essence

        queue = EventQueue()

        for turn in range(1, turns + 1):
            # Select a xianxia event
            event = select_content_event(
                chapter="xianxia",
                world_seed=self.seed,
                turn=turn,
                context={"realm": state.player.realm}
            )

            if event:
                print(f"  Turn {turn}: {event.id} - {event.text[:30]}...")

            # End turn event
            queue.enqueue(create_turn_end_event(state.turn_count + turn))

        state, log = queue.process(state)
        self.event_log.extend(log)

        print(f"  Xianxia phase complete. Realm: {state.player.realm}")
        return state

    def trigger_ending(self, state: WorldState) -> str:
        """Trigger an ending.

        Args:
            state: Current state

        Returns:
            Ending type
        """
        print(f"\n=== Ending ===")

        # For testing, trigger a peaceful death ending
        ending = "peaceful_death"

        print(f"  Ending: {ending}")
        print(f"  Final StateHash: {self.final_hash[:16]}...")

        return ending

    def verify_replay(self) -> bool:
        """Verify that replay produces the same StateHash.

        Returns:
            True if replay matches original
        """
        print(f"\n=== Replay Verification ===")

        # Save event log to temp file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
            log_path = Path(f.name)
            for event in self.event_log:
                f.write(event.model_dump_json() + "\n")

        # Replay
        initial_state = self.create_initial_state()

        # Load events
        import json
        events = []
        with open(log_path, "r") as f:
            for line in f:
                if line.strip():
                    events.append(GameEvent(**json.loads(line)))  # Use json.loads

        queue = EventQueue()
        queue.extend(events)
        replay_state, _ = queue.process(initial_state)
        replay_hash = compute_state_hash(replay_state)

        # Clean up
        log_path.unlink()

        # Compare
        match = self.final_hash == replay_hash
        print(f"  Original Hash: {self.final_hash[:16]}...")
        print(f"  Replay Hash:   {replay_hash[:16]}...")
        print(f"  Match: {match}")

        return match

    def run_full_e2e_test(self) -> bool:
        """Run the complete end-to-end test.

        Returns:
            True if all tests pass
        """
        print("=" * 60)
        print("Xianxia World Engine - E2E Automated Test")
        print("=" * 60)
        print(f"Seed: {self.seed}")

        try:
            # Phase 1: Real World
            state = self.create_initial_state()
            state = self.run_real_world_phase(state, turns=10)

            # Phase 2: Death/Awakening -> Bardo
            self.trigger_death_or_awakening(state)
            self.run_bardo_phase()

            # Phase 3: Xianxia World
            state = self.run_xianxia_phase(state, turns=10)
            self.final_hash = compute_state_hash(state)

            # Phase 4: Ending
            self.trigger_ending(state)

            # Phase 5: Replay Verification
            replay_ok = self.verify_replay()

            print("\n" + "=" * 60)
            if replay_ok:
                print("[SUCCESS] E2E test passed!")
                print("=" * 60)
                return True
            else:
                print("[FAIL] E2E test failed - replay mismatch!")
                print("=" * 60)
                return False

        except Exception as e:
            print(f"\n[ERROR] E2E test failed with exception: {e}")
            import traceback
            traceback.print_exc()
            return False


def main():
    """Main entry point for E2E tests."""
    runner = E2ETestRunner(seed=99999)
    success = runner.run_full_e2e_test()

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
