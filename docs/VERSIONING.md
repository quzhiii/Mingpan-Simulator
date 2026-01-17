# 版本管理规范

## 版本号格式

项目采用语义化版本 (Semantic Versioning)：`MAJOR.MINOR.PATCH`

- **MAJOR**: 破坏性变更（StateHash 格式改变等）
- **MINOR**: 新功能（向后兼容）
- **PATCH**: Bug 修复（不影响 StateHash）

当前版本：`0.1.0`

## StateHash 版本控制

### StateHash 计算

StateHash 是世界状态的唯一标识符，用于：
- 验证回放一致性
- 检测状态差异
- 调试和审计

### 影响因素

StateHash 基于 WorldState 的以下内容计算：
- `world_seed`
- `turn_count`
- `clock`
- `player` (全部字段)
- `npcs`
- `metaphysics_profile`

**不影响 StateHash**：
- 事件元数据（timestamp）
- LLM 生成的文本
- 审计日志

### 破坏性变更

以下变更需要增加 MAJOR 版本：
1. 修改 WorldState 结构
2. 修改 Canonical JSON 序列化规则
3. 修改哈希算法
4. 修改五行向量计算方式

以下变更只需要增加 MINOR 版本：
1. 添加新事件类型
2. 添加新属性（有默认值）
3. 添加新的映射规则

## 兼容性保证

### 向后兼容

- 旧版本的事件日志必须能在新版本中回放
- StateHash 计算必须保持稳定
- Canonical JSON 格式不能改变

### 迁移策略

如果必须进行破坏性变更：
1. 在新版本中同时支持新旧两种格式
2. 提供迁移工具
3. 在文档中明确说明迁移步骤
4. 标记旧版本为 deprecated

## JSON Schema

### WorldState Schema

见 `schemas/world_state.schema.json`

### Event Schema

见 `schemas/event.schema.json`

### MetaphysicsProfile Schema

见 `schemas/metaphysics_profile.schema.json`

## 版本发布流程

1. 更新版本号（pyproject.toml）
2. 更新 CHANGELOG.md
3. 运行全部测试
4. 生成 JSON Schema
5. 创建 git tag
6. 推送到远程仓库

## 回滚策略

如果发现严重问题：
1. 立即停止使用该版本
2. 回滚到上一个稳定版本
3. 分析问题根源
4. 发布修复版本

## 数据迁移

### 角色档案格式

档案格式可能变化，迁移规则：
- `0.1.x` → `0.2.x`: 自动迁移（代码处理）
- `0.x` → `1.x`: 手动迁移（提供工具）

### 事件日志格式

事件日志必须保持向后兼容，新版本必须能读取旧格式。

## StateHash 验证

每次修改后运行：
```bash
python -m pytest tests/test_replay_hash.py -v
```

确保 StateHash 在回放时保持一致。
