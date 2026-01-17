# 修仙模拟器：计算神学引擎

一个基于事件溯源和确定性状态的修仙世界引擎 - Web 小游戏

## 特性

- ✅ **确定性状态引擎**：StateHash 保证跨机器一致性
- ✅ **事件溯源架构**：所有状态变化通过事件
- ✅ **Phase 1.5 命理系统**：真太阳时 + 八字 + 身份映射
- ✅ **Web UI**：暗色桌面优先界面，高可读性
- ✅ **完整回放支持**：Replay 不调用任何 LLM
- ✅ **一键保存/加载**：本地 JSONL 存档

## 快速开始（Web 版本）

### 方式一：一键启动（推荐）

```bash
# Windows
scripts\dev.bat

# Linux/Mac
./scripts/dev.sh
```

这将自动启动：
- 后端：http://127.0.0.1:8000（FastAPI）
- 前端：http://127.0.0.1:5173（React + Vite）
- API 文档：http://127.0.0.1:8000/docs

### 方式二：手动启动

**1. 安装依赖**

```bash
# 后端依赖（Python）
cd xianxia-world-engine
pip install -e ".[dev]"
pip install -r backend/requirements.txt

# 前端依赖（Node.js 18+）
cd frontend
npm install
```

**2. 启动后端**

```bash
# 方式 A: 直接运行
python backend/main.py

# 方式 B: 使用 uvicorn
uvicorn backend.main:app --reload --port 8000
```

**3. 启动前端**

```bash
cd frontend
npm run dev
```

**4. 访问游戏**

打开浏览器访问 http://127.0.0.1:5173

## 验证确定性

运行确定性验证脚本：

```bash
# Windows
python scripts\verify.py

# Linux/Mac
python scripts/verify.py
```

预期输出：
```
[OK] StateHash MATCHES - determinism verified!
```

### 基本使用

#### 1. 创建新角色

```bash
python -c "import sys; sys.path.insert(0, 'src'); from xianxia.cli.main import cli; cli(['new-character', '--birth', '1992-08-19T08:00:00', '--city', 'Beijing', '--tz', 'Asia/Shanghai', '--privacy', 'True'])"
```

输出示例：
```
=== 创建新角色 ===
出生时间: 1992-08-19T08:00:00
出生地点: Beijing (Asia/Shanghai)

[1/4] 计算真太阳时...
  真太阳时: 1992-08-19T08:11:19
  审计: 城市=offline_csv, 校正=11.32分钟

[2/4] 计算八字命理...
  日主: ding
  日主强弱: 20.0%

[3/4] 映射先天属性...
  先天属性:
    constitution: 97.0%
    spirit: 97.0%
    ...

[4/4] 创建角色档案...
档案已保存: saves/character_profile.json
```

#### 2. 开始游戏

```bash
python -c "import sys; sys.path.insert(0, 'src'); from xianxia.cli.main import cli; cli(['start', '--seed', '123', '--turns', '3'])"
```

输出示例：
```
=== 修仙世界 === (seed=123)
游戏开始！事件日志: saves/run_123.jsonl
StateHash: 29f3f580622708e7...

运行 3 回合...
完成 3 回合
最终 StateHash: e6f666a842199719...
```

#### 3. 回放游戏

```bash
python -c "import sys; sys.path.insert(0, 'src'); from xianxia.cli.main import cli; cli(['replay', '--seed', '123', '--log', 'saves/run_123.jsonl'])"
```

输出示例：
```
=== 回放游戏 === (seed=123)
日志: saves/run_123.jsonl
加载 8 个事件

回放完成
最终 StateHash: e6f666a842199719...

=== 验证结果 ===
[OK] 未调用任何 LLM
[OK] 状态确定可重现
```

## 测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行特定测试
pytest tests/test_canonical_json.py -v
pytest tests/test_hashing.py -v
pytest tests/test_replay_hash.py -v
pytest tests/test_solar_time_golden.py -v
pytest tests/test_bazi_golden.py -v
pytest tests/test_identity_mapping.py -v
pytest tests/test_validator_invariants.py -v
```

**测试覆盖**：81 个测试用例，全部通过

## 项目结构

```
xianxia-world-engine/
├── src/xianxia/        # 核心引擎
│   ├── engine/         # 状态引擎、事件系统
│   ├── metaphysics/    # 命理系统（八字、真太阳时）
│   ├── rng.py          # 统一确定性 RNG
│   ├── karma/          # 业力系统
│   ├── realm/          # 境界系统
│   ├── reincarnation/  # 轮回系统
│   ├── tribulation/    # 劫难系统
│   ├── cycle/          # 轮回周期
│   ├── endings/        # 结局系统
│   └── cli/            # 命令行界面
├── backend/            # FastAPI 后端
│   ├── main.py         # API 服务器
│   └── requirements.txt
├── frontend/           # React + Vite 前端
│   ├── src/
│   │   ├── api/        # API 客户端
│   │   ├── pages/      # 页面组件
│   │   ├── components/ # UI 组件
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
├── data/               # 游戏数据
│   ├── cities_latlon.csv
│   ├── choice_events.yml
│   └── tribulation_events.yml
├── scripts/            # 工具脚本
│   ├── verify.py       # 确定性验证
│   ├── dev.bat         # 一键启动（Windows）
│   └── dev.sh          # 一键启动（Linux/Mac）
├── tests/              # 测试套件（247 个测试）
├── docs/               # 文档
│   ├── BASELINE_REPORT.md
│   └── PHASE1_5_SPEC.md
└── saves/              # 运行时存档
```

## Web UI 功能

### 三个页面

1. **Landing Page（登录页）**
   - 输入世界种子开始新游戏
   - 快速加载存档（3 个槽位）

2. **Game Page（游戏页）**
   - 左侧：事件卡 + 行动选项（带后果提示）
   - 右侧：状态面板（HP、精气、业力、背包）
   - 顶部：保存/加载/回放校验/重开按钮

3. **Ending Page（结局页）**
   - 显示本世成就
   - StateHash 验证
   - 开启新轮回

### 暗色主题特性

- 深色背景 (#0a0a0a)
- 高对比度文字 (#e0e0e0)
- 金色/紫色强调色
- 业力条可视化
- 响应式桌面优先（1440x900）

## Phase 1.5 功能

### 命理系统

- **SolarTimeCorrector**: 真太阳时校正（离线）
- **BaZiEngine**: 八字计算（日主、五行向量、强弱）
- **IdentityMapper**: 五行→属性映射

### 状态引擎

- **事件溯源**: 所有状态变化通过事件
- **WorldState**: 唯一真理来源
- **Projector**: 纯函数事件投影
- **EventQueue**: 副作用链管理

### 验证系统

- **资源守恒**: HP/物品不能凭空出现
- **行动合法性**: 不能执行非法操作
- **境界约束**: 凡人限制

## 约束条件

### 确定性

- ✅ 禁止 float 进入 WorldState
- ✅ 所有比例使用 ppm（1/1,000,000）
- ✅ 五行向量总和恒等于 1,000,000
- ✅ Canonical JSON（排序、去空格）

### 离线与安全

- ✅ 运行时禁止联网
- ✅ 城市数据使用离线 CSV
- ✅ 所有依赖版本锁定

### 回放一致性

- ✅ Replay 不调用任何 LLM
- ✅ StateHash 跨回放完全一致

## 技术栈

- Python 3.11+
- Pydantic 2.10+ (强类型)
- Click 8.1+ (CLI)
- BLAKE2b (哈希)

## 开发路线图

- [x] Phase 1.5: 命理身份整合
- [ ] Phase 2.0: LLM 叙事集成
- [ ] Phase 2.5: NPC Agent
- [ ] Phase 3.0: 完整轮回系统

## 许可证

MIT
