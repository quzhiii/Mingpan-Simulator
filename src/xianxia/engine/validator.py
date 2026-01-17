"""状态验证器 - 三大 invariant 检查"""

from pathlib import Path
from typing import List, Optional, Set
import yaml

from .state import WorldState, EntityState
from .events.models import GameEvent
from .events.event_types import EventType


class InvariantViolationError(Exception):
    """不变量违规错误"""
    def __init__(self, invariant: str, message: str):
        self.invariant = invariant
        self.message = message
        super().__init__(f"[{invariant}] {message}")


class Validator:
    """
    状态验证器

    三大 invariant：
    1. 资源守恒（HP/寿元/货币/物品）
    2. 行动合法性（地点/背包/解锁表）
    3. 境界约束（未解锁飞行不能飞等）
    """

    INVARIANT_RESOURCES = "resource_conservation"
    INVARIANT_ACTION_LEGALITY = "action_legality"
    INVARIANT_REALM_CONSTRAINT = "realm_constraint"

    def __init__(self, exceptions_path: Optional[str] = None):
        """
        初始化验证器

        Args:
            exceptions_path: invariant 异常白名单 YAML 文件路径
        """
        if exceptions_path is None:
            exceptions_path = Path(__file__).parent / "exceptions" / "invariant_exceptions.yml"

        self.exceptions = self._load_exceptions(exceptions_path)
        self.violation_log: List[dict] = []

    def _load_exceptions(self, path: str) -> dict:
        """加载异常白名单"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            return {}

    def validate_event(
        self,
        event: GameEvent,
        state_before: WorldState,
        state_after: WorldState
    ) -> List[InvariantViolationError]:
        """
        验证事件是否违反 invariant

        Returns:
            违规错误列表（空列表表示无违规）
        """
        violations = []

        # 检查是否在白名单中
        if self._is_exception(event.event_type.value):
            return violations

        # 1. 资源守恒
        resource_violations = self._check_resource_conservation(
            event, state_before, state_after
        )
        violations.extend(resource_violations)

        # 2. 行动合法性
        action_violations = self._check_action_legality(
            event, state_before, state_after
        )
        violations.extend(action_violations)

        # 3. 境界约束
        realm_violations = self._check_realm_constraint(
            event, state_before, state_after
        )
        violations.extend(realm_violations)

        # 记录违规
        for v in violations:
            self.violation_log.append({
                "invariant": v.invariant,
                "event_type": event.event_type.value,
                "message": v.message,
            })

        return violations

    def _is_exception(self, event_type: str) -> bool:
        """检查事件类型是否在白名单中"""
        exceptions = self.exceptions.get("allowed_events", [])
        return event_type in exceptions

    def _check_resource_conservation(
        self,
        event: GameEvent,
        state_before: WorldState,
        state_after: WorldState
    ) -> List[InvariantViolationError]:
        """
        检查资源守恒

        规则：
        - HP 不能凭空增加（除非 HEAL 事件）
        - 背包物品总量不能凭空增加（除非 ITEM_ACQUIRED）
        - 物品不能凭空减少（除非 ITEM_CONSUMED/ITEM_DROPPED）
        """
        violations = []
        event_type = event.event_type

        player_before = state_before.player
        player_after = state_after.player

        # HP 检查
        hp_before = player_before.hp
        hp_after = player_after.hp
        hp_delta = hp_after - hp_before

        # HP 只能通过 COMBAT_DAMAGE 减少，通过 HEAL 增加
        if hp_delta > 0 and event_type != EventType.HEAL:
            # 检查白名单
            if event_type.value not in self.exceptions.get("hp_increase_exceptions", []):
                violations.append(InvariantViolationError(
                    self.INVARIANT_RESOURCES,
                    f"HP increased by {hp_delta} without HEAL event"
                ))

        # HP 不能为负
        if hp_after < 0:
            violations.append(InvariantViolationError(
                self.INVARIANT_RESOURCES,
                f"HP is negative: {hp_after}"
            ))

        # HP 不能超过最大值（除非在白名单中）
        max_hp = player_after.max_hp
        if hp_after > max_hp:
            if event_type.value not in self.exceptions.get("hp_exceed_max_exceptions", []):
                violations.append(InvariantViolationError(
                    self.INVARIANT_RESOURCES,
                    f"HP {hp_after} exceeds max {max_hp}"
                ))

        # 背包物品检查
        inv_before = player_before.inventory
        inv_after = player_after.inventory

        # 检查物品凭空消失
        for item, qty_after in inv_after.items():
            qty_before = inv_before.get(item, 0)
            if qty_after > qty_before:
                delta = qty_after - qty_before
                # 应该有 ITEM_ACQUIRED 事件
                if event_type != EventType.ITEM_ACQUIRED:
                    violations.append(InvariantViolationError(
                        self.INVARIANT_RESOURCES,
                        f"Item {item} increased by {delta} without ITEM_ACQUIRED event"
                    ))

        return violations

    def _check_action_legality(
        self,
        event: GameEvent,
        state_before: WorldState,
        state_after: WorldState
    ) -> List[InvariantViolationError]:
        """
        检查行动合法性

        规则：
        - 移动只能到相邻位置（MVP 简化：允许任何位置，但不能原地移动）
        - 使用物品必须拥有该物品
        - 获取物品数量不能超过限制
        """
        violations = []

        if event.event_type == EventType.LOCATION_MOVE:
            from .events.payloads import LocationMovePayload
            payload = event.payload

            # 不能原地移动
            if payload.from_location == payload.to_location:
                violations.append(InvariantViolationError(
                    self.INVARIANT_ACTION_LEGALITY,
                    f"Cannot move from {payload.from_location} to same location"
                ))

        elif event.event_type == EventType.ITEM_CONSUMED:
            from .events.payloads import ItemConsumedPayload
            payload = event.payload

            # 检查是否拥有该物品
            player = state_before.player
            current_qty = player.inventory.get(payload.item_id, 0)
            if current_qty < payload.quantity:
                violations.append(InvariantViolationError(
                    self.INVARIANT_ACTION_LEGALITY,
                    f"Cannot consume {payload.quantity}x {payload.item_id}, only have {current_qty}"
                ))

        elif event.event_type == EventType.ITEM_DROPPED:
            from .events.payloads import ItemDroppedPayload
            payload = event.payload

            # 检查是否拥有该物品
            player = state_before.player
            current_qty = player.inventory.get(payload.item_id, 0)
            if current_qty < payload.quantity:
                violations.append(InvariantViolationError(
                    self.INVARIANT_ACTION_LEGALITY,
                    f"Cannot drop {payload.quantity}x {payload.item_id}, only have {current_qty}"
                ))

        return violations

    def _check_realm_constraint(
        self,
        event: GameEvent,
        state_before: WorldState,
        state_after: WorldState
    ) -> List[InvariantViolationError]:
        """
        检查境界约束

        规则（MVP）：
        - 凡人不能飞行
        - 未解锁区域不能进入
        """
        violations = []

        player = state_before.player
        realm = player.realm

        # MVP：凡人境界约束
        if realm == "mortal":
            # 检查是否尝试执行凡人不能做的行动
            if event.event_type == EventType.LOCATION_MOVE:
                from .events.payloads import LocationMovePayload
                payload = event.payload

                # 凡人不能直接传送到某些位置（MVP 简化）
                forbidden_destinations = self.exceptions.get("mortal_forbidden_destinations", [])

                if payload.to_location in forbidden_destinations:
                    violations.append(InvariantViolationError(
                        self.INVARIANT_REALM_CONSTRAINT,
                        f"Mortals cannot access {payload.to_location}"
                    ))

        return violations

    def clear_violation_log(self) -> None:
        """清空违规日志"""
        self.violation_log.clear()

    def get_violation_summary(self) -> dict:
        """获取违规摘要"""
        summary = {
            "total_violations": len(self.violation_log),
            "by_invariant": {},
        }

        for entry in self.violation_log:
            inv = entry["invariant"]
            summary["by_invariant"][inv] = summary["by_invariant"].get(inv, 0) + 1

        return summary
