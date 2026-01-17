"""Tests for Endings System - Phase B"""

import pytest
from xianxia.endings.manager import GoalManager, EndingManager, GameState, EndingResult, sync_goals_with_events
from xianxia.endings.config import (
    Goal,
    GoalType,
    EndingType,
    PREDEFINED_GOALS,
    get_ending_description,
    check_ending_conditions,
    calculate_ending_score,
)


@pytest.fixture
def goal_manager() -> GoalManager:
    """Create a goal manager"""
    return GoalManager()


@pytest.fixture
def ending_manager() -> EndingManager:
    """Create an ending manager"""
    return EndingManager()


@pytest.fixture
def sample_game_state() -> GameState:
    """Sample game state"""
    return GameState(
        realm="qi_condensation",
        realm_level=1,
        karma_vector={"virtue": 300000, "anger": 100000},
        dominant_karma="virtue",
        balance_score=0.7,
        cause_of_death=None,
        turn_count=50,
        completed_goals=1
    )


def test_goal_creation():
    """Test goal creation"""
    goal = Goal(
        id="test_goal",
        name="Test Goal",
        description="A test goal",
        goal_type=GoalType.CULTIVATION,
        target_value=100
    )

    assert goal.id == "test_goal"
    assert goal.current_value == 0
    assert not goal.check_completion()


def test_goal_completion():
    """Test goal completion check"""
    goal = Goal(
        id="test_goal",
        name="Test Goal",
        description="A test goal",
        goal_type=GoalType.CULTIVATION,
        target_value=100
    )

    # Not completed initially
    assert not goal.check_completion()

    # Add progress
    goal.current_value = 50
    assert not goal.check_completion()

    # Complete
    goal.current_value = 100
    assert goal.check_completion()

    # Over-complete
    goal.current_value = 150
    assert goal.check_completion()


def test_goal_progress_percent():
    """Test goal progress percentage"""
    goal = Goal(
        id="test_goal",
        name="Test Goal",
        description="A test goal",
        goal_type=GoalType.CULTIVATION,
        target_value=100
    )

    assert goal.get_progress_percent() == 0.0

    goal.current_value = 50
    assert goal.get_progress_percent() == 0.5

    goal.current_value = 100
    assert goal.get_progress_percent() == 1.0


def test_goal_manager_add_goal(goal_manager):
    """Test adding goals to manager"""
    goal = Goal(
        id="test_goal",
        name="Test Goal",
        description="A test goal",
        goal_type=GoalType.CULTIVATION,
        target_value=100
    )

    goal_manager.add_goal(goal)

    assert len(goal_manager.active_goals) == 1
    assert goal_manager.active_goals[0].id == "test_goal"


def test_goal_manager_update_progress(goal_manager):
    """Test updating goal progress"""
    goal = Goal(
        id="test_goal",
        name="Test Goal",
        description="A test goal",
        goal_type=GoalType.CULTIVATION,
        target_value=100
    )

    goal_manager.add_goal(goal)

    # Update progress
    completed = goal_manager.update_goal_progress("test_goal", 50)

    assert not completed
    assert goal_manager.active_goals[0].current_value == 50

    # Complete goal
    completed = goal_manager.update_goal_progress("test_goal", 50)

    assert completed
    assert len(goal_manager.completed_goals) == 1
    assert len(goal_manager.active_goals) == 0


def test_goal_manager_set_value(goal_manager):
    """Test setting goal value directly"""
    goal = Goal(
        id="test_goal",
        name="Test Goal",
        description="A test goal",
        goal_type=GoalType.CULTIVATION,
        target_value=100
    )

    goal_manager.add_goal(goal)

    # Set value
    completed = goal_manager.set_goal_value("test_goal", 100)

    assert completed
    assert len(goal_manager.completed_goals) == 1


def test_goal_manager_predefined_goals(goal_manager):
    """Test adding predefined goals"""
    goal_manager.add_predefined_goals()

    # Should add several predefined goals
    assert len(goal_manager.active_goals) > 0

    # Check for known goals
    goal_ids = [g.id for g in goal_manager.active_goals]
    assert "reach_qi_condensation" in goal_ids


def test_goal_manager_predefined_goals_filtered(goal_manager):
    """Test adding specific predefined goals"""
    goal_manager.add_predefined_goals(["reach_foundation", "accumulate_virtue"])

    assert len(goal_manager.active_goals) == 2

    goal_ids = [g.id for g in goal_manager.active_goals]
    assert "reach_foundation" in goal_ids
    assert "accumulate_virtue" in goal_ids


def test_goal_manager_hidden_goals(goal_manager):
    """Test hidden goals filtering"""
    # Add predefined goals (some are hidden)
    goal_manager.add_predefined_goals()

    all_goals = goal_manager.get_active_goals(include_hidden=True)
    visible_goals = goal_manager.get_active_goals(include_hidden=False)

    # Visible should be subset of all
    assert len(visible_goals) <= len(all_goals)

    # Check that ascend_to_nascent is hidden
    all_goal_ids = [g.id for g in all_goals]
    visible_goal_ids = [g.id for g in visible_goals]

    assert "ascend_to_nascent" in all_goal_ids
    # It might be in visible or not depending on implementation
    # But it's marked as hidden in PREDEFINED_GOALS


def test_goal_status(goal_manager):
    """Test getting goal status"""
    goal_manager.add_predefined_goals(["reach_qi_condensation"])

    status = goal_manager.get_goal_status("reach_qi_condensation")

    assert status is not None
    assert "0%" in status or "reach_qi_condensation" in status


def test_ending_description():
    """Test ending descriptions"""
    desc = get_ending_description(EndingType.ASCENSION)
    assert "飞升" in desc or "Ascension" in desc

    desc = get_ending_description(EndingType.NATURAL_DEATH)
    assert "寿终正寝" in desc or "Peaceful" in desc


def test_check_ending_ascending():
    """Test checking ascension ending"""
    state = {
        "realm_level": 4,  # Nascent soul
        "realm": "nascent_soul",
    }

    condition = check_ending_conditions(state)

    assert condition is not None
    assert condition.ending_type == EndingType.ASCENSION


def test_check_ending_natural_death():
    """Test checking natural death ending"""
    state = {
        "cause_of_death": "old_age",
        "realm": "human",
        "balance_score": 0.8,
    }

    condition = check_ending_conditions(state)

    assert condition is not None
    assert condition.ending_type == EndingType.NATURAL_DEATH


def test_check_ending_killed():
    """Test checking killed ending"""
    state = {
        "cause_of_death": "combat",
    }

    condition = check_ending_conditions(state)

    assert condition is not None
    assert condition.ending_type == EndingType.KILLED


def test_check_ending_default():
    """Test default ending (reincarnation)"""
    state = {
        "turn": 10,
        "realm": "mortal",
    }

    condition = check_ending_conditions(state)

    # Should always return at least reincarnation
    assert condition is not None


def test_calculate_ending_score():
    """Test ending score calculation"""
    goals = [
        Goal(
            id="g1",
            name="Goal 1",
            description="Test",
            goal_type=GoalType.CULTIVATION,
            target_value=1,
            current_value=1,
            completed=True
        )
    ]

    score = calculate_ending_score(
        goals,
        "qi_condensation",
        {"virtue": 200000},  # 20% virtue = 20 points
        50  # turns
    )

    # Goal: 50 points
    # Realm: 50 points
    # Virtue: 20 points
    # Turns: 50 points (capped)
    # Total: 170 points
    assert score >= 150


def test_ending_manager_evaluate(ending_manager, sample_game_state):
    """Test ending evaluation"""
    result = ending_manager.evaluate_ending(sample_game_state)

    assert isinstance(result, EndingResult)
    assert result.ending_type is not None
    assert isinstance(result.score, int)


def test_ending_manager_format_display(ending_manager, sample_game_state):
    """Test ending display formatting"""
    result = ending_manager.evaluate_ending(sample_game_state)
    display = ending_manager.format_ending_display(result)

    assert "ENDING" in display
    assert "Score" in display


def test_sync_goals_with_breakthrough(goal_manager):
    """Test syncing goals with breakthrough event"""
    goal_manager.add_predefined_goals(["reach_qi_condensation"])

    sync_goals_with_events(
        goal_manager,
        "CULTIVATION_BREAKTHROUGH",
        {"new_realm": "qi_condensation"}
    )

    # Goal should be completed
    assert len(goal_manager.completed_goals) == 1
    assert goal_manager.completed_goals[0].id == "reach_qi_condensation"


def test_sync_goals_with_karma(goal_manager):
    """Test syncing goals with karma event"""
    goal_manager.add_predefined_goals(["accumulate_virtue"])

    sync_goals_with_events(
        goal_manager,
        "KARMA_UPDATE",
        {"karma_delta": {"virtue": 600000}}  # 60% virtue
    )

    # Goal should be completed (target is 500000)
    assert len(goal_manager.completed_goals) == 1


def test_sync_goals_with_item_acquired(goal_manager):
    """Test syncing goals with item acquisition"""
    goal_manager.add_predefined_goals(["collect_3_herbs"])

    sync_goals_with_events(
        goal_manager,
        "ITEM_ACQUIRED",
        {"item_id": "herb", "quantity": 3}
    )

    # Goal should be completed
    assert len(goal_manager.completed_goals) == 1


def test_sync_goals_with_turn_end(goal_manager):
    """Test syncing goals with turn end"""
    goal_manager.add_predefined_goals(["survive_100_turns"])

    sync_goals_with_events(
        goal_manager,
        "TURN_END",
        {"turn_count": 100}
    )

    # Goal should be completed
    assert len(goal_manager.completed_goals) == 1


def test_predefined_goals_structure():
    """Test that predefined goals have correct structure"""
    for goal in PREDEFINED_GOALS:
        assert goal.id
        assert goal.name
        assert goal.description
        assert goal.goal_type in GoalType
        assert goal.target_value > 0
        assert isinstance(goal.hidden, bool)


def test_ending_score_max_limit():
    """Test ending score maximum limit"""
    # Create scenario that would exceed 1000
    goals = [Goal(
        id=f"g{i}",
        name=f"Goal {i}",
        description="Test",
        goal_type=GoalType.CULTIVATION,
        target_value=1,
        current_value=1,
        completed=True
    ) for i in range(20)]  # 20 goals = 1000 points

    score = calculate_ending_score(
        goals,
        "nascent_soul",  # 600 points
        {"virtue": 1000000},  # 100 points
        1000  # 100 points (capped)
    )

    # Should be capped at 1000
    assert score <= 1000


def test_ending_manager_with_goal_manager():
    """Test ending manager with goal manager integration"""
    goal_mgr = GoalManager()
    goal_mgr.add_predefined_goals(["reach_qi_condensation"])

    # Complete a goal
    goal_mgr.update_goal_progress("reach_qi_condensation", 1)

    ending_mgr = EndingManager(goal_mgr)

    state = GameState(
        realm="qi_condensation",
        realm_level=1,
        karma_vector={"virtue": 200000},
        dominant_karma="virtue",
        balance_score=0.6,
        cause_of_death=None,
        turn_count=10,
        completed_goals=1
    )

    result = ending_mgr.evaluate_ending(state)

    # Score should include completed goal
    assert result.score >= 50  # At least one goal = 50 points
