# Phase 1.5 规范文档

## 概述

Phase 1.5 实现了修仙模拟器的命理身份整合系统，将玩家的现实出生信息映射为游戏内的先天属性和约束。

## 核心组件

### 1. SolarTimeCorrector（真太阳时校正）

**功能**：将本地时间转换为真太阳时

**实现**：
- 离线计算，使用本地城市经纬度数据
- 基于天文算法计算均时差和经度改正
- 完全确定性，相同输入产生相同输出

**输入**：
- `naive_datetime`: 本地时间（ISO 8601）
- `tz`: 时区（如 Asia/Shanghai）
- `city`: 城市名称（用于查表）
- `latitude`/`longitude`: 直接指定经纬度（可选）

**输出**：
- `true_solar_time_iso`: 真太阳时（ISO 8601）
- `audit`: 审计信息（包含城市来源、校正量等）

### 2. BaZiEngine（八字引擎）

**功能**：计算命理信息

**实现**：
- 日主判定：根据真太阳时计算日干
- 五行向量：使用 ppm 单位，总和恒等于 1,000,000
- 日主强弱：基于得令、得地、得势的简化算法
- 喜用神：根据日主强弱判定喜忌五行

**输出**：
```python
{
    "day_master": str,              # 日主
    "element_vector_ppm": {        # 五行向量
        "wood": int,                # 木元素 ppm
        "fire": int,
        "earth": int,
        "metal": int,
        "water": int,
    },
    "dm_strength_ppm": int,        # 日主强弱 ppm
    "favored_elements": list[str]  # 喜用神
}
```

**确定性保证**：
- 所有计算使用整数 ppm
- 五行向量总和恒等于 1,000,000（尾差修正）
- 相同真太阳时产生相同结果

### 3. IdentityMapper（身份映射器）

**功能**：将五行向量映射为游戏属性

**映射规则**（mapping_rules.yml）：
```yaml
base_stats:
  constitution:  # 体质
    wood: 1.2    # 木 × 1.2
    earth: 1.3   # 土 × 1.3
  spirit:  # 精神
    fire: 1.3
  strength:  # 力量
    earth: 1.3
    metal: 1.4
  agility:  # 敏捷
    wood: 1.3
  perception:  # 感知
    metal: 1.3
    water: 1.4
```

**输出**：
- `innate_stats`: 先天属性（所有值为整数 ppm）
- `constraints`: 先天约束列表

### 4. MetaphysicsProfile（命理档案）

**结构**：
```python
{
    "birth_info": {
        "datetime": str,           # 原始出生时间
        "city": str,               # 城市
        "timezone": str,           # 时区
        "true_solar_time": str,    # 真太阳时
    },
    "bazi": BaZiEngine输出,
    "innate_stats": IdentityMapper输出,
    "constraints": list[str],
}
```

**特性**：
- 不可变（创建后不修改）
- 可序列化为 JSON
- 用于状态回放和审计

## 验证规则

### 三大 Invariant

1. **资源守恒**
   - HP 不能凭空增加（除非 HEAL 事件）
   - 背包物品不能凭空出现
   - HP 不能为负（Pydantic 验证）

2. **行动合法性**
   - 不能原地移动
   - 不能使用不拥有的物品
   - 不能丢弃不拥有的物品

3. **境界约束**
   - 凡人不能进入禁区（celestial_realm 等）

### 异常白名单

某些事件类型允许破坏 invariant：
- `GAME_START`: 游戏初始化
- `METAPHYSICS_EFFECT_APPLIED`: 命理效果
- `HEAL`: 治疗
- `REINCARNATION_EXECUTE`: 轮世

## 数据格式

### ppm（百万分比）

所有比例使用 ppm（1/1,000,000）：
- 1.0 = 1,000,000 ppm
- 50% = 500,000 ppm
- 0.1% = 1,000 ppm

**优势**：
- 避免浮点数精度问题
- 确保 StateHash 跨机器一致
- 易于序列化和比较

### Canonical JSON

所有 JSON 序列化遵循：
- 键按字母顺序排序
- 浮点数统一格式化为 6 位小数
- 去除所有空格
- 使用紧凑分隔符 (",", ":")

## 测试覆盖

### Golden Tests

- **SolarTimeCorrector**: 13 个测试用例
- **BaZiEngine**: 18 个测试用例
- **IdentityMapper**: 10 个测试用例
- **Validator**: 13 个测试用例

### 总测试数

81 个测试用例，全部通过

## 离线要求

- ✅ 运行时禁止联网
- ✅ 城市数据使用本地 CSV
- ✅ 命理计算使用离线算法
- ✅ 查不到城市时记录审计并回退

## 回放一致性

- ✅ Replay 不调用任何 LLM
- ✅ StateHash 跨回放完全一致
- ✅ 事件日志以 JSONL 格式存储

## 依赖版本锁定

```
pydantic>=2.10.0
pyyaml>=6.0.0
click>=8.1.0
```

所有依赖已锁定在 pyproject.toml 中。
