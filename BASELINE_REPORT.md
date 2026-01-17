# Xianxia World Engine - Baseline Report

**Generated:** 2026-01-16
**Phase:** M0 - 基线体检
**Goal:** 从 CLI 演示升级为可玩的 Web 小游戏

---

## 1. 项目现状

### 1.1 基础信息
- **当前版本:** 0.2.0
- **Python 要求:** >=3.11
- **测试覆盖:** 247 个测试用例，全部通过
- **主要依赖:** pydantic>=2.10.0, click>=8.1.0, pyyaml>=6.0.0

### 1.2 已实现模块

| 模块 | 文件 | 状态 | 功能 |
|------|------|------|------|
| **核心引擎** | engine/ | ✅ | WorldState, EntityState, Canonical JSON, StateHash |
| **事件系统** | engine/events/ | ✅ | 18种事件类型, EventQueue, Projector |
| **验证器** | engine/validator.py | ✅ | 三大 Invariant (资源守恒, 行动合法性, 境界约束) |
| **命理系统** | metaphysics/ | ✅ | 真太阳时校正, 八字引擎 |
| **身份映射** | identity_mapper/ | ✅ | 五行→属性映射 |
| **选择引擎** | choice/ | ✅ | 事件选择系统 |
| **业力系统** | karma/ | ✅ | 业力计算与面板 |
| **境界系统** | realm/ | ✅ | 境界管理 |
| **轮回系统** | reincarnation/ | ✅ | 轮回执行 |
| **劫难系统** | tribulation/ | ✅ | 劫难事件 |
| **结局系统** | endings/ | ✅ | 结局判定 |
| **轮回周期** | cycle/ | ✅ | 轮回周期管理 |
| **新手引导** | newlife/ | ✅ | 角色创建 |
| **CLI 入口** | cli/main.py | ✅ | 命令行界面 |

---

## 2. 确定性分析

### 2.1 发现的问题

| 严重性 | 位置 | 问题 | 影响 |
|--------|------|------|------|
| **HIGH** | `reincarnation/config.py:119` | 使用 `hash()` 作为 RNG 种子 | 跨机器 StateHash 不一致 |
| MEDIUM | `cycle/manager.py:96,339,360` | `datetime.now()` 用于 cycle_id 生成 | ID 重复风险（低） |
| LOW | `newlife/character.py:158,213,284` | `datetime.now()` 用于 profile_id | 仅用于 ID，不影响状态 |

### 2.2 根因分析

```python
# reincarnation/config.py:119 - 问题代码
rng = random.Random(hash(f"{stat}{old_value}"))  # Deterministic
```

**问题:** Python 内置 `hash()` 函数在不同 Python 运行中可能返回不同值（由于 hash randomization）。

**影响:** 继承计算中的随机变体可能跨机器不一致，导致轮回后状态不同。

### 2.3 验证状态

- ✅ 所有 247 个测试通过
- ⚠️ 缺少端到端 determinism 验证脚本
- ⚠️ 缺少跨机器 StateHash 验证

---

## 3. 架构评估

### 3.1 事件溯源架构 ✅
- 事件驱动状态变化
- Projector 纯函数
- EventQueue 管理副作用链
- **状态:** 完整实现

### 3.2 确定性引擎 ✅
- StateHash 基于 BLAKE2b
- Canonical JSON 序列化
- ppm 单位避免 float
- **状态:** 完整实现

### 3.3 回放系统 ✅
- CLI 支持完整回放
- 事件日志 JSONL 格式
- **状态:** 基础完成，需 Web API

---

## 4. Web 化缺口

### 4.1 后端缺口

| 需求 | 状态 | 说明 |
|------|------|------|
| FastAPI 服务器 | ❌ 缺失 | 需创建 |
| `/api/new_game` | ❌ 缺失 | 创建新游戏 |
| `/api/step` | ❌ 缺失 | 推进游戏 |
| `/api/state` | ❌ 缺失 | 获取当前状态 |
| `/api/save` | ❌ 缺失 | 保存存档 |
| `/api/load` | ❌ 缺失 | 加载存档 |
| `/api/replay` | ❌ 缺失 | 回放验证 |
| `/api/profile` | ❌ 缺失 | 获取角色档案 |

### 4.2 前端缺口

| 需求 | 状态 | 说明 |
|------|------|------|
| React + Vite 项目 | ❌ 缺失 | 需创建 |
| Landing 页面 | ❌ 缺失 | 登录/建档 |
| Game 页面 | ❌ 缺失 | 主游戏界面 |
| Ending 页面 | ❌ 缺失 | 结局展示 |
| 暗色主题 | ❌ 缺失 | 桌面优先 |
| 业力可视化 | ❌ 缺失 | 三维条/环形 |
| 过场动画 | ❌ 缺失 | 章节转换 |

### 4.3 内容缺口

| 需求 | 状态 | 说明 |
|------|------|------|
| real_world_events.yml | ❌ 缺失 | >=30 现实事件 |
| xianxia_events.yml | ❌ 缺失 | >=30 修仙事件 |
| 权重整数化采样 | ⚠️ 部分实现 | 需尾差修正 |

### 4.4 自动化缺口

| 需求 | 状态 | 说明 |
|------|------|------|
| verify.sh | ❌ 缺失 | 确定性验证 |
| dev.sh | ❌ 缺失 | 一键启动 |
| E2E 测试 | ❌ 缺失 | Playwright |

---

## 5. 里程碑计划

### M0: 基线体检与规划 (当前)
- [x] 运行 pytest 验证
- [x] 生成 BASELINE_REPORT.md
- [ ] 创建 scripts/verify.sh

**验收:** pytest + verify 通过

### M1: 发布闸门最小集
- [ ] 清除 `hash()` 风险
- [ ] 修复资源路径 (importlib.resources)

**验收:** 新 venv 安装后 verify 通过

### M2: FastAPI API 完整
- [ ] 实现 7 个 API 端点

**验收:** 脚本走通 5 次 step + replay ✅

### M3: 前端 UI 落地
- [ ] 四页面完整实现
- [ ] 暗色主题 + 业力可视化

**验收:** 10 次选择不中断，回放校验 ✅

### M4: 内容包接入
- [ ] 60+ 事件 YAML

**验收:** 固定 seed 10 回合事件序列稳定

### M5: 轮回桥接
- [ ] 两条轮回路径
- [ ] 印记 3 选 1

**验收:** 端到端闭环完成

### M6: E2E 自动化
- [ ] Playwright 完整闭环

**验收:** 一键通过

### M7: 发布准备
- [ ] README 三条命令
- [ ] 录屏友好

**验收:** 陌生人 10 分钟跑起来

---

## 6. 风险清单

| 风险 | 影响 | 缓解策略 |
|------|------|----------|
| `hash()` 不确定 | 跨机器 StateHash 不一致 | 使用 BLAKE2b 替代 |
| `datetime.now()` 滥用 | 状态不可重现 | 仅用于 ID/审计 |
| 资源路径硬编码 | 安装后无法运行 | 使用 importlib.resources |
| 缺少 E2E 测试 | 回归风险 | 尽早添加 Playwright |

---

## 7. 下一步行动

1. **立即:** 创建 `scripts/verify.sh` 验证脚本
2. **M1:** 修复 `reincarnation/config.py:119` 的 `hash()` 问题
3. **M1:** 添加 `src/xianxia/rng.py` 统一 RNG 模块
4. **M2:** 创建 `backend/` 目录并实现 FastAPI

---

## 8. 总结

**优势:**
- 核心引擎架构扎实
- 事件溯源完整实现
- 247 个测试全部通过

**劣势:**
- 缺少 Web API 层
- 缺少前端 UI
- 缺少游戏内容 YAML
- 有 1 个高优先级确定性问题

**结论:** 项目基础良好，从 M0 开始逐步推进可完成产品化。
