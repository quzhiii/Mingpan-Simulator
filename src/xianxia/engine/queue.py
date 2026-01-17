"""事件队列 - 管理事件处理流程"""

from typing import List, Tuple, Optional
from collections import deque

from .state import WorldState
from .events.models import GameEvent
from .projector import apply_event


class ValidationError(RuntimeError):
    """验证错误 - invariant 违规"""
    def __init__(self, invariant: str, message: str, event_type: str):
        self.invariant = invariant
        self.message = message
        self.event_type = event_type
        super().__init__(f"[{invariant}] {message} (event: {event_type})")


class EventQueue:
    """
    事件队列 - 负责处理事件的副作用链

    确保事件处理的确定性和可回放性
    集成 Validator 检查 invariant 违规
    """

    # 每回合最大事件数（防止无限循环）
    MAX_EVENTS_PER_TURN = 100

    # 全局循环保护计数器
    MAX_TOTAL_EVENTS = 10000

    def __init__(self, validator: Optional["Validator"] = None, strict: bool = False):
        """
        初始化事件队列

        Args:
            validator: 状态验证器实例
            strict: 是否严格模式（违反 invariant 立即抛出异常）
        """
        self._queue: deque[GameEvent] = deque()
        self._processed_count = 0
        self._loop_guard_triggered = False
        self._validator = validator
        self._strict = strict
        self._violations: List[dict] = []

    def enqueue(self, event: GameEvent) -> None:
        """将事件加入队列"""
        self._queue.append(event)

    def extend(self, events: List[GameEvent]) -> None:
        """批量添加事件"""
        self._queue.extend(events)

    def process(self, state: WorldState) -> Tuple[WorldState, List[GameEvent]]:
        """
        处理队列中的所有事件

        返回: (最终状态, 处理的事件日志)
        """
        event_log: List[GameEvent] = []
        current_state = state

        while self._queue:
            # 循环保护
            self._processed_count += 1
            if self._processed_count > self.MAX_TOTAL_EVENTS:
                self._loop_guard_triggered = True
                raise RuntimeError(f"Loop guard triggered: processed {self._processed_count} events")

            # 取出事件
            event = self._queue.popleft()

            # 保存状态前副本用于验证
            state_before = current_state

            # 应用事件
            try:
                current_state, new_events = apply_event(current_state, event)
            except Exception as e:
                # 记录错误但继续处理
                raise RuntimeError(f"Error processing event {event.event_type}: {e}") from e

            # 验证 invariant（如果启用）
            if self._validator is not None:
                violations = self._validator.validate_event(event, state_before, current_state)
                if violations:
                    for v in violations:
                        violation_info = {
                            "invariant": v.invariant,
                            "event_type": event.event_type.value,
                            "message": v.message,
                        }
                        self._violations.append(violation_info)

                        if self._strict:
                            raise ValidationError(
                                v.invariant, v.message, event.event_type.value
                            ) from v

            # 记录已处理事件
            event_log.append(event)

            # 将新产生的事件加入队列
            if new_events:
                self.extend(new_events)

        return current_state, event_log

    def clear(self) -> None:
        """清空队列"""
        self._queue.clear()
        self._processed_count = 0
        self._loop_guard_triggered = False
        self._violations.clear()

    def get_violations(self) -> List[dict]:
        """获取所有 invariant 违规记录"""
        return self._violations.copy()

    def has_violations(self) -> bool:
        """是否有 invariant 违规"""
        return len(self._violations) > 0

    @property
    def size(self) -> int:
        """队列大小"""
        return len(self._queue)

    @property
    def is_empty(self) -> bool:
        """队列是否为空"""
        return len(self._queue) == 0

    @property
    def processed_count(self) -> int:
        """已处理事件数"""
        return self._processed_count

    @property
    def loop_guard_triggered(self) -> bool:
        """是否触发循环保护"""
        return self._loop_guard_triggered


def process_events(
    state: WorldState,
    events: List[GameEvent],
    validator: Optional["Validator"] = None,
    strict: bool = False
) -> Tuple[WorldState, List[GameEvent]]:
    """
    便捷函数：处理一系列事件

    Args:
        state: 初始状态
        events: 事件列表
        validator: 可选的状态验证器
        strict: 是否严格模式

    返回: (最终状态, 完整事件日志)
    """
    queue = EventQueue(validator=validator, strict=strict)
    queue.extend(events)
    return queue.process(state)


def apply_single_event(state: WorldState, event: GameEvent) -> Tuple[WorldState, List[GameEvent]]:
    """
    便捷函数：应用单个事件

    返回: (新状态, 触发的新事件)
    """
    return apply_event(state, event)
