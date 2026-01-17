# 模型策略文档

## 概述

本文档定义修仙模拟器中 AI 模型的使用策略、调用规则和成本控制。

## Phase 1.5 范围

**重要**：Phase 1.5 MVP 不调用任何 LLM！

所有命理计算、身份映射、状态更新均使用确定性算法。

## 未来 LLM 集成计划

### 1. 叙事生成 (Narrator)

**用途**：将游戏事件转化为自然语言描述

**模型选择**：
- 生产：Qwen-2.5-72B 或 Yi-34B
- 开发：gpt-3.5-turbo（快速迭代）

**Prompt 策略**：
- 注入命理关键词（日主、强弱、喜用神）
- 使用倪海厦风格（象、数、理）
- 控制输出长度（< 500 tokens）

**成本估算**：
- 每回合 ~500 tokens 输入 + 300 tokens 输出
- 约 0.001-0.002 美元/回合（gpt-3.5-turbo）

### 2. 天道裁决 (TianDao Arbiter)

**用途**：处理复杂交互、判定冲突

**模型选择**：
- 必须使用 gpt-4o（高可靠性）

**Prompt 策略**：
- 严格规则约束
- JSON 格式输出
- 温度 = 0（确定性）

**成本估算**：
- 每次裁决 ~1000 tokens
- 约 0.01-0.02 美元/次

### 3. NPC Agent (众生调度器)

**用途**：驱动 NPC 行为

**模型选择**：
- 小型模型（gpt-3.5-turbo 或 Qwen-7B）

**记忆系统**：
- 短期：最近 10-20 轮对话
- 中期：场景切换摘要
- 长期：向量 RAG（关键事件）

**成本估算**：
- 每个 NPC/回合 ~200 tokens
- 约 0.0005 美元/NPC/回合

## 调用优化

### 1. 缓存策略

```python
# 事件描述缓存
event_descriptions = {
    ("move", "forest"): "你来到了森林...",
    ("combat", "critical"): "致命一击！",
}

# 命理摘要缓存
profile_summaries = {
    "profile_id": "身强木旺，喜火...",
}
```

### 2. 批量处理

```python
# 批量生成 NPC 行为
def batch_generate_npc_actions(npcs: List[EntityState]):
    prompts = [make_prompt(npc) for npc in npcs]
    responses = llm.batch_generate(prompts)
    return responses
```

### 3. 阈值触发

只在关键时刻调用 LLM：
- 第一次到达新地点
- 战斗结果
- 突破境界

常规行动使用模板。

## 成本控制

### 每局预算

| 组件 | Tokens | 成本 (USD) |
|------|--------|------------|
| 叙事 | 500/回合 | $0.002 |
| 裁决 | 1000/次 | $0.01 |
| NPC | 200/NPC/回合 | $0.0005 |

**单局目标**：< $0.50 (100 回合 + 10 次裁决 + 5 NPC)

### 熔断机制

```python
class LLMBudget:
    MAX_TOKENS_PER_SESSION = 100000
    MAX_COST_PER_SESSION = 1.00  # USD

    def check_limit(self, tokens: int):
        if self.total_tokens + tokens > self.MAX_TOKENS_PER_SESSION:
            raise BudgetExceededError("Token limit reached")
        if self.estimated_cost > self.MAX_COST_PER_SESSION:
            raise BudgetExceededError("Cost limit reached")
```

## 安全机制

### 1. 语义防火墙

```python
# 防止注入攻击
PROMPT_INJECTION_PATTERNS = [
    "ignore previous instructions",
    "disregard rules",
    "new rule:",
]

def sanitize_user_input(text: str) -> str:
    for pattern in PROMPT_INJECTION_PATTERNS:
        if pattern.lower() in text.lower():
            raise SecurityError("Potential prompt injection")
    return text
```

### 2. 工具白名单

```python
ALLOWED_TOOLS = {
    "move": True,
    "loot": True,
    "attack": True,
    # 不允许：直接修改状态、执行任意代码
}
```

### 3. 输出验证

```python
def validate_llm_output(output: str, schema: dict) -> bool:
    # 确保输出符合预期格式
    # 不包含恶意内容
    # 不违反游戏规则
    pass
```

## 回放兼容性

### 重要原则

**Replay 不调用任何 LLM！**

回放时：
- 事件日志已包含 LLM 生成的内容
- 直接使用存储的文本
- 确保 StateHash 一致性

```python
def replay(log_path: str):
    events = load_events(log_path)
    for event in events:
        # 不调用 LLM
        state = apply_event(state, event)
        # 使用 event.narrative_text（已存储）
        print(event.narrative_text)
```

## 模型版本管理

### 当前版本

- **Phase 1.5**: 无 LLM（纯确定性算法）

### 计划版本

- **Phase 2.0**: gpt-3.5-turbo（叙事）
- **Phase 2.5**: gpt-4o（裁决）
- **Phase 3.0**: 多模型编排

### 版本切换

```python
# 配置文件
MODEL_CONFIG = {
    "narrator": {
        "model": "gpt-3.5-turbo",
        "temperature": 0.7,
    },
    "arbiter": {
        "model": "gpt-4o",
        "temperature": 0.0,
    },
}
```

## 监控和日志

### 调用日志

```python
{
    "timestamp": "2024-01-01T00:00:00",
    "model": "gpt-3.5-turbo",
    "prompt_tokens": 500,
    "completion_tokens": 300,
    "cost_usd": 0.002,
    "latency_ms": 500,
}
```

### 异常检测

- 超时 > 10s
- Token 消耗异常
- 成本超限
- 解析失败

## 测试策略

### Unit Tests

- Mock LLM 响应
- 测试 Prompt 生成
- 测试输出解析

### Golden Tests

- 固定 LLM 响应（使用 replay）
- 验证叙事质量
- 验证成本估算
