"""测试 Canonical JSON 序列化"""

import json
from xianxia.engine.canonical import canonical_dumps, canonical_loads, get_canonical_dict


def test_canonical_dumps_sorts_keys():
    """测试键按字母顺序排序"""
    data = {"z": 1, "a": 2, "m": 3}
    result = canonical_dumps(data)
    # JSON 应该是 {"a":2,"m":3,"z":1}（排序后）
    assert result == '{"a":2,"m":3,"z":1}'


def test_canonical_dumps_no_spaces():
    """测试去除空格"""
    data = {"a": 1, "b": 2}
    result = canonical_dumps(data)
    assert " " not in result
    assert "\n" not in result


def test_canonical_dumps_nested():
    """测试嵌套结构"""
    data = {
        "outer": {
            "z": 1,
            "a": 2
        },
        "b": 3
    }
    result = canonical_dumps(data)
    # 外层和内层都应该排序
    parsed = json.loads(result)
    assert list(parsed.keys()) == ["b", "outer"]
    assert list(parsed["outer"].keys()) == ["a", "z"]


def test_canonical_dumps_float_precision():
    """测试浮点数精度格式化"""
    data = {"value": 3.14159265359}
    result = canonical_dumps(data)
    assert "3.141593" in result


def test_canonical_loads():
    """测试反序列化"""
    json_str = '{"a":1,"b":2}'
    result = canonical_loads(json_str)
    assert result == {"a": 1, "b": 2}


def test_get_canonical_dict():
    """测试获取 canonical dict"""
    data = {"z": 1, "a": {"y": 2, "x": 3}}
    result = get_canonical_dict(data)
    # 检查排序
    assert list(result.keys()) == ["a", "z"]
    assert list(result["a"].keys()) == ["x", "y"]


def test_canonical_roundtrip():
    """测试序列化-反序列化往返"""
    original = {
        "name": "test",
        "value": 123,
        "nested": {"a": 1, "b": 2}
    }
    serialized = canonical_dumps(original)
    deserialized = canonical_loads(serialized)
    assert deserialized == original
