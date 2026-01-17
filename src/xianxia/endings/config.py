"""Ending Configuration - Goals and endings system

Phase B - Goals and Endings

Goal Types (目标类型):
- cultivation: 修炼目标（达到某个境界）
- karma: 业力目标（达到某业力水平）
- collection: 收集目标（获得物品）
- time_survival: 生存目标（存活回合数）
- special: 特殊目标（如完成特定事件）

Ending Types (结局类型):
- ascension: 飞升（达到最高境界）
- natural_death: 寿终正寝
- killed: 被杀
- tribulation_failed: 渡劫失败
- karmic_retribution: 业力报应
- void_dissolution: 虚空消散（修炼错误）
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable
from enum import Enum


class GoalType(str, Enum):
    """目标类型"""
    CULTIVATION = "cultivation"       # 修炼目标
    KARMA = "karma"                   # 业力目标
    COLLECTION = "collection"         # 收集目标
    TIME_SURVIVAL = "time_survival"   # 生存目标
    SPECIAL = "special"               # 特殊目标


class EndingType(str, Enum):
    """结局类型"""
    ASCENSION = "ascension"                   # 飞升
    NATURAL_DEATH = "natural_death"           # 寿终正寝
    KILLED = "killed"                         # 被杀
    TRIBULATION_FAILED = "tribulation_failed" # 渡劫失败
    KARMIC_RETRIBUTION = "karmic_retribution" # 业力报应
    VOID_DISSOLUTION = "void_dissolution"     # 虚空消散
    REINCARNATION = "reincarnation"           # 转世（未达成任何结局）


@dataclass
class Goal:
    """游戏目标"""
    id: str
    name: str
    description: str
    goal_type: GoalType
    target_value: int  # 目标值
    current_value: int = 0  # 当前进度
    completed: bool = False
    hidden: bool = False  # 是否隐藏目标

    def check_completion(self) -> bool:
        """检查目标是否完成"""
        return self.current_value >= self.target_value

    def get_progress_percent(self) -> float:
        """获取完成百分比"""
        if self.target_value == 0:
            return 0.0
        return min(1.0, self.current_value / self.target_value)


@dataclass
class EndingCondition:
    """结局条件"""
    ending_type: EndingType
    name: str
    description: str
    check_func: Callable[[Dict], bool]  # 检查函数
    priority: int = 0  # 优先级（数值越高优先级越高）


# Predefined endings
ENDING_CONDITIONS = [
    EndingCondition(
        ending_type=EndingType.ASCENSION,
        name="Celestial Ascension (飞升成仙)",
        description="达到元婴期以上境界",
        check_func=lambda state: state.get("realm_level", 0) >= 4,
        priority=100
    ),
    EndingCondition(
        ending_type=EndingType.NATURAL_DEATH,
        name="Peaceful Passing (寿终正寝)",
        description="在人道境界自然死亡，业力平衡",
        check_func=lambda state: (
            state.get("cause_of_death") == "old_age" and
            state.get("realm") == "human" and
            state.get("balance_score", 0) >= 0.7
        ),
        priority=80
    ),
    EndingCondition(
        ending_type=EndingType.TRIBULATION_FAILED,
        name="Tribulation Failure (渡劫失败)",
        description="突破境界时失败，身死道消",
        check_func=lambda state: state.get("cause_of_death") == "breakthrough_failed",
        priority=70
    ),
    EndingCondition(
        ending_type=EndingType.KARMIC_RETRIBUTION,
        name="Karmic Retribution (业力报应)",
        description="业力失衡，遭致恶报",
        check_func=lambda state: (
            max(state.get("karma_vector", {}).values(), default=0) >= 800000 and
            state.get("dominant_karma") in ["anger", "greed"]
        ),
        priority=60
    ),
    EndingCondition(
        ending_type=EndingType.VOID_DISSOLUTION,
        name="Void Dissolution (虚空消散)",
        description="修炼走火入魔，身体崩溃",
        check_func=lambda state: state.get("cause_of_death") == "cultivation_error",
        priority=50
    ),
    EndingCondition(
        ending_type=EndingType.KILLED,
        name="Premature Death (意外身亡)",
        description="被敌人或环境杀死",
        check_func=lambda state: state.get("cause_of_death") in ["combat", "trap", "poison"],
        priority=40
    ),
    EndingCondition(
        ending_type=EndingType.REINCARNATION,
        name="Ordinary Reincarnation (普通转世)",
        description="未达成任何特殊结局，进入轮回",
        check_func=lambda state: True,  # Always available
        priority=0  # Lowest priority
    ),
]


# Predefined goals
PREDEFINED_GOALS = [
    Goal(
        id="reach_qi_condensation",
        name="Enter Qi Condensation (入炼气期)",
        description="突破到炼气期",
        goal_type=GoalType.CULTIVATION,
        target_value=1,
    ),
    Goal(
        id="reach_foundation",
        name="Establish Foundation (筑基成功)",
        description="突破到筑基期",
        goal_type=GoalType.CULTIVATION,
        target_value=2,
    ),
    Goal(
        id="reach_core_formation",
        name="Form Core (结丹大成)",
        description="突破到结丹期",
        goal_type=GoalType.CULTIVATION,
        target_value=3,
    ),
    Goal(
        id="accumulate_virtue",
        name="Virtuous Cultivator (善业修士)",
        description="善业力达到 50%",
        goal_type=GoalType.KARMA,
        target_value=500000,
    ),
    Goal(
        id="survive_100_turns",
        name="Centenarian (百岁老人)",
        description="存活 100 回合",
        goal_type=GoalType.TIME_SURVIVAL,
        target_value=100,
    ),
    Goal(
        id="collect_3_herbs",
        name="Herb Collector (草药收集者)",
        description="收集 3 个草药",
        goal_type=GoalType.COLLECTION,
        target_value=3,
    ),
    Goal(
        id="ascend_to_nascent",
        name="Nascent Soul (元婴大道)",
        description="突破到元婴期",
        goal_type=GoalType.CULTIVATION,
        target_value=4,
        hidden=True,
    ),
]


def get_ending_description(ending_type: EndingType) -> str:
    """获取结局描述"""
    descriptions = {
        EndingType.ASCENSION: """
你突破了凡人的界限，达到元婴期以上的境界。
天道感应，雷劫降临。你凭借深厚的修为成功渡劫，
在漫天金光中飞升仙界，从此长生不老，与天地同寿。
【结局：飞升成仙】
        """,
        EndingType.NATURAL_DEATH: """
你在人道境界度过了一生，修行养生，积德行善。
在某个宁静的夜晚，你安详地闭上双眼，走完了充实的一生。
因为你生前行善积德，来世将投生到善道。
【结局：寿终正寝】
        """,
        EndingType.TRIBULATION_FAILED: """
在突破境界的关键时刻，你遭遇了天劫。
雷劫威能太强，你的修为不足以抵抗。
在雷电的轰击下，你的身体崩溃，神魂消散。
【结局：渡劫失败】
        """,
        EndingType.KARMIC_RETRIBUTION: """
你生前造下的业债终于到了偿还的时候。
因为你积累了大量的负面业力（嗔、贪、痴等），
你不得不堕入恶道，承受相应的报应。
【结局：业力报应】
        """,
        EndingType.VOID_DISSOLUTION: """
在修炼过程中，你走火入魔，体内灵气失控。
虚空的力量撕裂了你的身体和灵魂，
你在痛苦中消散于虚无之中。
【结局：虚空消散】
        """,
        EndingType.KILLED: """
你的生命在修行途中意外终结。
或许是被敌人所杀，或许是遭遇了致命的危险。
你还没来得及完成自己的目标，就不得不离开这个世界。
【结局：意外身亡】
        """,
        EndingType.REINCARNATION: """
你结束了这一世的旅程，虽然没有达成什么伟大的成就，
但这也是一种经历。
带着你积累的业力和记忆，你将进入轮回，
开始新的一生。
【结局：普通转世】
        """,
    }
    return descriptions.get(ending_type, "Unknown ending.")


def check_ending_conditions(state: Dict) -> Optional[EndingCondition]:
    """
    检查所有结局条件，返回优先级最高的匹配结局

    Args:
        state: 游戏状态字典

    Returns:
        匹配的结局条件，如果没有则返回 None
    """
    # 按优先级排序
    sorted_conditions = sorted(
        ENDING_CONDITIONS,
        key=lambda c: c.priority,
        reverse=True
    )

    for condition in sorted_conditions:
        if condition.check_func(state):
            return condition

    return None


def calculate_ending_score(
    completed_goals: List[Goal],
    final_realm: str,
    karma_vector: Dict[str, int],
    turns_survived: int
) -> int:
    """
    计算结局得分

    Args:
        completed_goals: 已完成的目标列表
        final_realm: 最终境界
        karma_vector: 最终业力
        turns_survived: 存活回合数

    Returns:
        结局得分（0-1000）
    """
    score = 0

    # 完成的目标（每个 50 分）
    score += len(completed_goals) * 50

    # 境界加成
    realm_scores = {
        "mortal": 0,
        "qi_condensation": 50,
        "foundation_establishment": 150,
        "core_formation": 300,
        "nascent_soul": 600,
    }
    score += realm_scores.get(final_realm, 0)

    # 善业加成
    virtue = karma_vector.get("virtue", 0)
    score += (virtue // 10000)  # 每 1% 善业 1 分

    # 存活时间加成
    score += min(100, turns_survived)  # 每回合 1 分，最多 100 分

    return min(1000, score)  # 最高 1000 分
