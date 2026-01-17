"""StateHash - 基于 BLAKE2b 的确定性哈希

Phase 1.5+ 规范：统一使用 BLAKE2b (Python hashlib 内置)
"""

import hashlib
from typing import Optional, Dict, Any

from .state import WorldState
from .canonical import canonical_from_model, canonical_dumps


def compute_state_hash(state: WorldState) -> str:
    """
    计算 WorldState 的 StateHash

    算法：BLAKE2b (digest_size=32)

    规则：
    1. 使用 canonical JSON 序列化（排序、去空格、统一格式）
    2. 使用 BLAKE2b 哈希算法（32 字节摘要）
    3. 返回十六进制哈希值（64 字符）

    注意：StateHash 仅基于确定性的游戏状态，不包含 LLM 生成的文本
    """
    from .canonical import get_canonical_dict

    # 获取 canonical dict
    canonical_data = get_canonical_dict(state)

    # 序列化为 JSON
    json_str = canonical_dumps(canonical_data)

    # 计算 BLAKE2b 哈希
    hash_obj = hashlib.blake2b(json_str.encode("utf-8"), digest_size=32)
    return hash_obj.hexdigest()


def compute_hash_from_dict(data: Dict[str, Any]) -> str:
    """从字典计算哈希值（使用 BLAKE2b）"""
    from .canonical import canonical_dumps

    json_str = canonical_dumps(data)
    hash_obj = hashlib.blake2b(json_str.encode("utf-8"), digest_size=32)
    return hash_obj.hexdigest()


def compute_hash_from_string(s: str) -> str:
    """从字符串计算哈希值（使用 BLAKE2b）"""
    hash_obj = hashlib.blake2b(s.encode("utf-8"), digest_size=32)
    return hash_obj.hexdigest()
