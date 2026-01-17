"""Ending Manager - Handle goals and endings

Phase B - Goals and Endings
"""

from typing import List, Dict, Optional
from dataclasses import dataclass

from .config import (
    Goal,
    GoalType,
    EndingCondition,
    EndingType,
    PREDEFINED_GOALS,
    check_ending_conditions,
    get_ending_description,
    calculate_ending_score,
)


@dataclass
class GameState:
    """游戏状态快照（用于结局判断）"""
    realm: str
    realm_level: int
    karma_vector: Dict[str, int]
    dominant_karma: str
    balance_score: float
    cause_of_death: Optional[str]
    turn_count: int
    completed_goals: int


@dataclass
class EndingResult:
    """结局结果"""
    ending_type: EndingType
    ending_name: str
    description: str
    score: int
    achieved_goals: List[Goal]
    next_realm_hint: Optional[str] = None


class GoalManager:
    """
    目标管理器 - 跟踪和管理游戏目标

    Features:
    - 跟踪目标进度
    - 检查目标完成状态
    - 计算完成百分比
    """

    def __init__(self):
        """初始化目标管理器"""
        self.active_goals: List[Goal] = []
        self.completed_goals: List[Goal] = []

    def add_goal(self, goal: Goal) -> None:
        """添加目标"""
        self.active_goals.append(goal)

    def add_predefined_goals(self, goal_ids: Optional[List[str]] = None) -> None:
        """添加预定义目标"""
        for goal in PREDEFINED_GOALS:
            if goal_ids is None or goal.id in goal_ids:
                # Create a copy to avoid modifying originals
                goal_copy = Goal(
                    id=goal.id,
                    name=goal.name,
                    description=goal.description,
                    goal_type=goal.goal_type,
                    target_value=goal.target_value,
                    current_value=0,
                    completed=False,
                    hidden=goal.hidden
                )
                self.add_goal(goal_copy)

    def update_goal_progress(self, goal_id: str, delta: int) -> bool:
        """
        更新目标进度

        Args:
            goal_id: 目标ID
            delta: 增量

        Returns:
            目标是否刚完成
        """
        # Find in active goals
        for goal in self.active_goals:
            if goal.id == goal_id and not goal.completed:
                old_completed = goal.check_completion()
                goal.current_value += delta
                new_completed = goal.check_completion()

                if new_completed and not old_completed:
                    goal.completed = True
                    self.completed_goals.append(goal)
                    self.active_goals.remove(goal)
                    return True

        return False

    def set_goal_value(self, goal_id: str, value: int) -> bool:
        """直接设置目标值"""
        for goal in self.active_goals:
            if goal.id == goal_id:
                old_value = goal.current_value
                goal.current_value = value

                if goal.check_completion() and not goal.completed:
                    goal.completed = True
                    self.completed_goals.append(goal)
                    self.active_goals.remove(goal)
                    return True

        return False

    def get_goal_progress(self, goal_id: str) -> Optional[float]:
        """获取目标完成进度（0.0-1.0）"""
        for goal in self.active_goals + self.completed_goals:
            if goal.id == goal_id:
                return goal.get_progress_percent()
        return None

    def get_active_goals(self, include_hidden: bool = False) -> List[Goal]:
        """获取活跃目标列表"""
        if include_hidden:
            return self.active_goals
        return [g for g in self.active_goals if not g.hidden]

    def get_completed_goals(self) -> List[Goal]:
        """获取已完成目标列表"""
        return self.completed_goals

    def get_goal_status(self, goal_id: str) -> Optional[str]:
        """获取目标状态描述"""
        for goal in self.active_goals + self.completed_goals:
            if goal.id == goal_id:
                if goal.completed:
                    return f"[已完成] {goal.name}"
                else:
                    progress = goal.get_progress_percent()
                    return f"[{progress*100:.0f}%] {goal.name}"
        return None


class EndingManager:
    """
    结局管理器 - 处理结局判断和生成

    Features:
    - 判断结局类型
    - 生成结局描述
    - 计算结局得分
    """

    def __init__(self, goal_manager: Optional[GoalManager] = None):
        """
        初始化结局管理器

        Args:
            goal_manager: 目标管理器（用于计算得分）
        """
        self.goal_manager = goal_manager or GoalManager()

    def evaluate_ending(self, game_state: GameState) -> EndingResult:
        """
        评估游戏结局

        Args:
            game_state: 游戏状态

        Returns:
            EndingResult 结局结果
        """
        # 检查结局条件
        state_dict = {
            "realm": game_state.realm,
            "realm_level": game_state.realm_level,
            "karma_vector": game_state.karma_vector,
            "dominant_karma": game_state.dominant_karma,
            "balance_score": game_state.balance_score,
            "cause_of_death": game_state.cause_of_death,
            "turn_count": game_state.turn_count,
        }

        condition = check_ending_conditions(state_dict)

        if condition is None:
            # Default to reincarnation
            condition = next(
                (c for c in PREDEFINED_GOALS if c.ending_type == EndingType.REINCARNATION),
                None
            )

        # 计算得分
        completed_goals = self.goal_manager.get_completed_goals()
        score = calculate_ending_score(
            completed_goals,
            game_state.realm,
            game_state.karma_vector,
            game_state.turn_count
        )

        # 获取描述
        description = get_ending_description(condition.ending_type)

        # 确定下一世提示
        next_hint = self._get_next_realm_hint(game_state, condition.ending_type)

        return EndingResult(
            ending_type=condition.ending_type,
            ending_name=condition.name,
            description=description.strip(),
            score=score,
            achieved_goals=completed_goals,
            next_realm_hint=next_hint
        )

    def _get_next_realm_hint(
        self,
        game_state: GameState,
        ending_type: EndingType
    ) -> Optional[str]:
        """获取下一世提示"""
        from ..reincarnation.config import determine_realm_from_karma

        if ending_type in [EndingType.ASCENSION]:
            return "You have ascended beyond the cycle of reincarnation."
        elif ending_type == EndingType.NATURAL_DEATH:
            next_realm = determine_realm_from_karma(game_state.karma_vector)
            return f"Based on your karma, you may be reborn in the {next_realm} realm."
        elif ending_type == EndingType.KARMIC_RETRIBUTION:
            dominant = max(game_state.karma_vector, key=game_state.karma_vector.get)
            return f"Your high {dominant} karma will influence your next life."
        elif ending_type == EndingType.REINCARNATION:
            next_realm = determine_realm_from_karma(game_state.karma_vector)
            return f"Your karma suggests you may be reborn in the {next_realm} realm."

        return None

    def format_ending_display(self, result: EndingResult) -> str:
        """格式化结局显示"""
        lines = []
        lines.append("=" * 60)
        lines.append(f"ENDING: {result.ending_name}")
        lines.append("=" * 60)

        lines.append(f"\nScore: {result.score} / 1000")

        if result.achieved_goals:
            lines.append("\nAchieved Goals:")
            for goal in result.achieved_goals:
                lines.append(f"  - {goal.name}")

        lines.append("\n" + result.description)

        if result.next_realm_hint:
            lines.append(f"\n{result.next_realm_hint}")

        lines.append("\n" + "=" * 60)
        return "\n".join(lines)


def sync_goals_with_events(
    goal_manager: GoalManager,
    event_type: str,
    event_data: Dict
) -> None:
    """
    根据事件同步目标进度

    Args:
        goal_manager: 目标管理器
        event_type: 事件类型
        event_data: 事件数据
    """
    if event_type == "CULTIVATION_BREAKTHROUGH":
        # 更新修炼目标
        realm = event_data.get("new_realm", "")
        realm_levels = {
            "qi_condensation": 1,
            "foundation_establishment": 2,
            "core_formation": 3,
            "nascent_soul": 4,
        }

        if realm in realm_levels:
            level = realm_levels[realm]
            goal_manager.update_goal_progress("reach_qi_condensation", 1)
            if level >= 2:
                goal_manager.update_goal_progress("reach_foundation", 1)
            if level >= 3:
                goal_manager.update_goal_progress("reach_core_formation", 1)
            if level >= 4:
                goal_manager.update_goal_progress("ascend_to_nascent", 1)

    elif event_type == "KARMA_UPDATE":
        # 更新业力目标
        karma_delta = event_data.get("karma_delta", {})
        if "virtue" in karma_delta:
            goal_manager.update_goal_progress(
                "accumulate_virtue",
                karma_delta["virtue"]
            )

    elif event_type == "ITEM_ACQUIRED":
        # 更新收集目标
        item_id = event_data.get("item_id", "")
        if item_id == "herb":
            goal_manager.update_goal_progress(
                "collect_3_herbs",
                event_data.get("quantity", 1)
            )

    elif event_type == "TURN_END":
        # 更新生存目标
        turn_count = event_data.get("turn_count", 0)
        goal_manager.set_goal_value("survive_100_turns", turn_count)
