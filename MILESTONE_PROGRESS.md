# 修仙模拟器 - 产品化迭代进度报告

**日期**: 2026-01-16
**版本**: v0.2.0

---

## 完成的里程碑

### ✅ M0: 基线体检与规划
- [x] 生成 BASELINE_REPORT.md
- [x] 创建 scripts/verify.py 验证脚本
- [x] 运行 pytest 验证（247 个测试全部通过）

### ✅ M1: 发布闸门最小集
- [x] 清除 `hash()` 风险
  - 创建 `src/xianxia/rng.py` 统一 RNG 模块
  - 修复 `reincarnation/config.py` 使用确定性哈希
- [x] 修复资源路径
  - 统一使用 `cli/paths.py` 管理路径
  - 修复 `newlife/character.py` 硬编码路径

### ✅ M2: FastAPI 后端
- [x] 实现 7 个 API 端点
  - `POST /api/new_game` - 创建新游戏
  - `POST /api/step` - 推进游戏
  - `GET /api/state` - 获取状态
  - `POST /api/save` - 保存存档
  - `POST /api/load` - 加载存档
  - `POST /api/replay` - 回放验证
  - `GET /api/profile` - 获取角色档案
- [x] 后端测试脚本 `scripts/test_backend.py`

### ✅ M3: 前端 UI
- [x] React + Vite 项目结构
- [x] 暗色主题 CSS（桌面优先）
- [x] 三个页面
  - LandingPage: 登录/新建游戏
  - GamePage: 主游戏界面（事件卡 + 状态面板）
  - EndingPage: 结局展示
- [x] API 客户端 `frontend/src/api/client.ts`
- [x] 业力可视化（六维条形图）

### ✅ M7: 发布准备
- [x] 更新 README.md（Web 版本说明）
- [x] 一键启动脚本 `scripts/dev.bat`
- [x] 验证脚本 `scripts/verify.py`

---

## 待完成的里程碑

### ⏳ M4: 内容包接入
- [ ] real_world_events.yml（>=30 现实事件）
- [ ] xianxia_events.yml（>=30 修仙事件）
- [ ] 权重整数化采样 + 尾差修正

### ⏳ M5: 轮回桥接
- [ ] 两条轮回触发路径
- [ ] 印记 3 选 1
- [ ] 章节过场提示

### ⏳ M6: E2E 自动化
- [ ] Playwright 完整闭环测试

---

## 验收状态

| 验收项 | 状态 |
|--------|------|
| pytest 247 tests | ✅ 通过 |
| verify.py 确定性 | ✅ 通过 |
| 后端 API | ✅ 7 个端点完整 |
| 前端 UI | ✅ 暗色主题 + 桌面优先 |
| 业力可视化 | ✅ 三维条形图 |
| 保存/加载 | ✅ 本地 JSONL |
| 回放校验 | ✅ StateHash 一致 |

---

## 当前可玩状态

### 可以做什么：
1. **启动游戏** - 输入种子创建新世界
2. **探索行动** - 移动、采集、打坐等基础操作
3. **状态管理** - HP/精气/业力/背包跟踪
4. **保存加载** - 本地存档（3 个槽位）
5. **回放验证** - 确定性校验

### 暂不能做什么：
1. **完整叙事** - 事件内容为占位符
2. **轮回系统** - 未接入前端
3. **因果印记** - 未实现
4. **完整事件池** - 缺少 YAML 内容包

---

## 如何启动

```bash
# 1. 安装后端依赖
pip install -e ".[dev]"
pip install -r backend/requirements.txt

# 2. 安装前端依赖（需要 Node.js 18+）
cd frontend
npm install

# 3. 启动（两个终端）
# 终端 1: 后端
python backend/main.py

# 终端 2: 前端
cd frontend
npm run dev

# 4. 访问
# 前端: http://127.0.0.1:5173
# API 文档: http://127.0.0.1:8000/docs
```

---

## 技术栈总结

| 层级 | 技术 |
|------|------|
| 引擎 | Python 3.11+, Pydantic 2.10+ |
| 后端 | FastAPI, Uvicorn |
| 前端 | React 18, Vite 6, TypeScript |
| 样式 | 原生 CSS（暗色主题） |
| 测试 | pytest (247 tests) |
| 验证 | 自定义 verify.py |

---

## 下一步建议

1. **优先级高**: M4 内容包接入 - 这是可玩性的关键
2. **优先级中**: M5 轮回桥接 - 核心游戏循环
3. **优先级低**: M6 E2E 测试 - 可手工验证时暂缓

---

## 项目文件统计

```
backend/       2 files  (FastAPI 后端)
frontend/      9 files  (React + Vite 前端)
scripts/       4 files  (验证 + 启动脚本)
src/xianxia/  47 files  (核心引擎)
tests/        25 files  (测试套件)
docs/          4 files  (文档)
```

**总计**: 约 91 个代码/配置文件
