"""Canonical JSON 序列化 - 确保跨机器一致性"""

import json
from typing import Any, Dict

# 浮点数量化精度（保留6位小数）
FLOAT_PRECISION = 6


def canonical_dumps(obj: Any) -> str:
    """
    将对象序列化为 canonical JSON

    规则：
    1. 键按字母顺序排序
    2. 浮点数统一格式化为 6 位小数
    3. 去除所有空格
    4. 使用紧凑分隔符 (",", ":")

    注意：WorldState 不应该包含 float，此函数主要用于处理可能的边缘情况
    """
    def _serialize(value: Any) -> Any:
        if isinstance(value, dict):
            return {k: _serialize(v) for k, v in sorted(value.items())}
        elif isinstance(value, (list, tuple)):
            return [_serialize(item) for item in value]
        elif isinstance(value, float):
            # 统一格式化为 6 位小数
            return round(value, FLOAT_PRECISION)
        return value

    serialized = _serialize(obj)
    return json.dumps(
        serialized,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )


def canonical_loads(s: str) -> Any:
    """从 canonical JSON 反序列化"""
    return json.loads(s)


def canonical_from_model(model: Any) -> str:
    """从 Pydantic 模型生成 canonical JSON"""
    # 先转为 dict，确保字段按字母排序
    data = model.model_dump(mode="json", exclude_none=True)
    return canonical_dumps(data)


def get_canonical_dict(obj: Any) -> Dict[str, Any]:
    """
    获取对象的 canonical dict 表示

    用于生成 StateHash 的中间步骤
    """
    if hasattr(obj, "model_dump"):
        obj = obj.model_dump(mode="json", exclude_none=True)

    def _process(value: Any) -> Any:
        if isinstance(value, dict):
            return {k: _process(v) for k, v in sorted(value.items())}
        elif isinstance(value, (list, tuple)):
            return [_process(item) for item in value]
        elif isinstance(value, float):
            return round(value, FLOAT_PRECISION)
        return value

    return _process(obj)
