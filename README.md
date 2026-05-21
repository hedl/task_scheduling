# Task Scheduling System

一个灵活的任务调度系统，支持定时任务和异步任务，适用于团队/小型企业场景。

## 功能特性

- **定时任务**: 基于 APScheduler，支持 Cron 表达式调度
- **异步任务**: Redis 队列模式，后台 Worker 消费
- **双重接口**: REST API + CLI 命令行
- **持久化存储**: 基于 Redis，任务状态可靠存储
- **任务超时**: 300 秒超时自动终止
- **日志管理**: 基于 RotatingFileHandler 的日志管理，支持日志轮转
- **任务启停**: 支持启用/禁用任务，禁用后不会执行
- **执行历史**: 完整的任务执行记录与统计分析

## 技术栈

| 组件 | 技术 |
|------|------|
| 语言 | Python 3.10+ |
| Web 框架 | FastAPI |
| 任务调度 | APScheduler |
| 存储 | Redis |
| CLI | Typer |
| 前端 | React + Vite + Recharts |

## 项目结构

```
task_scheduling/
├── frontend/                # React 前端
│   ├── src/
│   │   ├── pages/         # 页面组件
│   │   ├── services/       # API 服务
│   │   ├── App.jsx        # 主应用
│   │   └── index.css      # 样式
│   └── package.json
├── logs/                  # 日志文件目录
├── scripts/               # 任务脚本目录
├── src/task_scheduling/
│   ├── __init__.py
│   ├── main.py           # FastAPI 入口
│   ├── cli.py            # CLI 入口
│   ├── config.py         # 配置管理
│   ├── logging_config.py # 日志配置
│   ├── models/
│   │   ├── __init__.py
│   │   └── task.py       # 数据模型
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── redis.py      # Redis 存储层
│   │   └── history.py    # 执行历史存储
│   ├── scheduler/
│   │   ├── __init__.py
│   │   ├── scheduler.py  # 定时调度器
│   │   └── worker.py     # 异步 Worker
│   └── api/
│       ├── __init__.py
│       └── routes.py     # API 路由
├── pyproject.toml
└── README.md
```

## 安装

### 前置要求

- Python 3.10+
- Redis 服务

### 安装步骤

```bash
# 克隆项目后进入目录
cd task_scheduling

# 安装依赖
pip install -e .
```

### 配置

通过环境变量配置（可选）：

| 环境变量 | 默认值 | 说明 |
|----------|--------|------|
| TASK_SCHEDULING_REDIS_HOST | localhost | Redis 主机 |
| TASK_SCHEDULING_REDIS_PORT | 6379 | Redis 端口 |
| TASK_SCHEDULING_REDIS_DB | 0 | Redis 数据库 |
| TASK_SCHEDULING_REDIS_PASSWORD | - | Redis 密码 |
| TASK_SCHEDULING_API_HOST | 0.0.0.0 | API 监听地址 |
| TASK_SCHEDULING_API_PORT | 8000 | API 监听端口 |
| TASK_SCHEDULING_LOG_LEVEL | INFO | 日志级别 (DEBUG/INFO/WARNING/ERROR) |
| TASK_SCHEDULING_LOG_DIR | logs | 日志文件目录 |
| TASK_SCHEDULING_LOG_MAX_BYTES | 10485760 | 单个日志文件最大大小 (10MB) |
| TASK_SCHEDULING_LOG_BACKUP_COUNT | 5 | 日志文件保留数量 |
| TASK_SCHEDULING_SCHEDULER_MAX_WORKERS | 20 | 最大并发任务数 |

## 快速开始

### 1. 启动服务

```bash
# 启动 API 服务
python -m task_scheduling.main
```

服务启动后访问 http://localhost:8000 查看 API 文档。

### 2. 创建第一个任务

```bash
# 创建定时任务 (每分钟执行一次)
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "打印时间",
    "task_type": "scheduled",
    "schedule": "* * * * *",
    "command": "python scripts/print_time.py"
  }'

# 创建异步任务
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "发送通知",
    "task_type": "async",
    "command": "python scripts/notify.py"
  }'
```

### 3. 查看任务

```bash
# 列出所有任务
curl http://localhost:8000/tasks

# 查看单个任务
curl http://localhost:8000/tasks/<task_id>
```

## Cron 表达式

定时任务使用 Cron 表达式调度，格式为：`分 时 日 月 周`

### 常用示例

| 表达式 | 说明 |
|--------|------|
| `* * * * *` | 每分钟 |
| `*/5 * * * *` | 每 5 分钟 |
| `*/15 * * * *` | 每 15 分钟 |
| `0 * * * *` | 每小时整点 |
| `0 */2 * * *` | 每 2 小时 |
| `0 0 * * *` | 每天午夜 |
| `0 2 * * *` | 每天凌晨 2 点 |
| `0 9 * * 1` | 每周一早上 9 点 |
| `0 9 * * 1-5` | 工作日早上 9 点 |
| `30 9 * * *` | 每天 9:30 |
| `0 0 1 * *` | 每月 1 号午夜 |
| `0 0 * * 0` | 每周日午夜 |

### 字段说明

```
┌───────────── 分钟 (0-59)
│ ┌───────────── 小时 (0-23)
│ │ ┌───────────── 日 (1-31)
│ │ │ ┌───────────── 月 (1-12)
│ │ │ │ ┌───────────── 周 (0-6, 0=周日)
│ │ │ │ │
* * * * *
```

## API 接口

基础 URL: `http://localhost:8000`

### 健康检查

```bash
# 检查服务状态
curl http://localhost:8000/health
```

响应：
```json
{
  "status": "healthy",
  "redis": "connected"
}
```

### 创建定时任务

```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "备份数据库",
    "task_type": "scheduled",
    "schedule": "0 2 * * *",
    "command": "pg_dump mydb > backup.sql",
    "description": "每天凌晨备份数据库"
  }'
```

### 创建异步任务

```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "发送欢迎邮件",
    "task_type": "async",
    "command": "python scripts/send_email.py user@example.com"
  }'
```

### 查询任务列表

```bash
# 所有任务
curl http://localhost:8000/tasks

# 格式化输出
curl -s http://localhost:8000/tasks | python -m json.tool
```

### 查询单个任务

```bash
curl http://localhost:8000/tasks/<task_id>
```

### 更新任务

```bash
curl -X PUT http://localhost:8000/tasks/<task_id> \
  -H "Content-Type: application/json" \
  -d '{
    "name": "新名称",
    "schedule": "*/10 * * * *"
  }'
```

### 删除任务

```bash
curl -X DELETE http://localhost:8000/tasks/<task_id>
```

### 手动触发任务

```bash
curl -X POST http://localhost:8000/tasks/<task_id>/run
```

### 查询执行历史

```bash
# 获取所有任务的执行记录
curl http://localhost:8000/tasks/executions

# 获取指定任务的执行记录
curl http://localhost:8000/tasks/<task_id>/executions
```

### 查询执行统计

```bash
# 获取全局执行统计
curl http://localhost:8000/tasks/stats

# 获取指定任务的执行统计
curl http://localhost:8000/tasks/<task_id>/stats
```

## 前端界面

项目包含一个 React 前端，提供可视化的任务管理界面。

### 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端访问地址：http://localhost:5173

### 前端功能

- **任务列表**: 查看所有任务，支持启用/禁用切换
- **任务详情**: 查看任务执行历史、统计图表
- **执行统计**: 全局执行趋势、成功率统计
- **创建/编辑任务**: 表单界面，简化任务配置

## CLI 命令

```bash
# 查看帮助
python -m task_scheduling.cli --help

# 列出所有任务
python -m task_scheduling.cli list-tasks

# 创建定时任务
python -m task_scheduling.cli create-task \
  "MyTask" \
  scheduled \
  "*/5 * * * *" \
  "echo 'Hello'"

# 创建异步任务
python -m task_scheduling.cli create-task \
  "MyAsyncTask" \
  async \
  "echo 'World'"

# 查看任务详情
python -m task_scheduling.cli get-task <task_id>

# 手动触发任务
python -m task_scheduling.cli run-task <task_id>

# 删除任务
python -m task_scheduling.cli delete-task <task_id>

# 检查健康状态
python -m task_scheduling.cli health
```

## 任务脚本

### 脚本存放位置

建议放在项目根目录的 `scripts/` 文件夹下：

```
task_scheduling/
├── scripts/
│   ├── print_time.py      # 打印当前时间
│   ├── send_email.py      # 发送邮件
│   ├── backup.py          # 数据库备份
│   └── cleanup.sh         # 清理脚本
└── ...
```

### 示例脚本

**print_time.py** - 打印当前时间：
```python
#!/usr/bin/env python3
from datetime import datetime
print(f"Current time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
```

**long_task.py** - 有趣的计时器任务，带进度条、旋转动画和随机有趣消息

### 创建任务时引用脚本

```bash
# 定时执行 Python 脚本
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "打印时间",
    "task_type": "scheduled",
    "schedule": "*/5 * * * *",
    "command": "python scripts/print_time.py"
  }'

# 异步执行带参数的任务
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "耗时任务",
    "task_type": "async",
    "command": "python scripts/long_task.py 30"
  }'
```

**注意**: 任务执行时工作目录为项目根目录。

## 任务状态

| 状态 | 说明 |
|------|------|
| pending | 等待执行 |
| running | 执行中 |
| completed | 执行成功 |
| failed | 执行失败 |

## 任务类型

| 类型 | 说明 | 上次未完成时 |
|------|------|-------------|
| scheduled | 定时任务，按 Cron 表达式自动调度 | 跳过执行 |
| async | 异步任务，进入队列等待 Worker 处理 | 排队等候 |

### 两种任务类型对比

```
场景：每分钟执行一次耗时任务 (假设任务需要 2 分钟)

定时任务 (scheduled):
  10:00 → 任务开始
  10:01 → 跳过 (上次还在跑)
  10:02 → 执行 (上次已完成)
  (每分钟只会执行一次)

异步任务 (async):
  10:00 → 任务开始，加入队列
  10:01 → 新任务加入队列
  10:02 → 新任务加入队列
  10:03 → 任务完成，立即执行队列中的任务
  (会按顺序执行所有排队的任务)
```

## 任务超时

每个任务执行有 **300 秒超时**，超时后自动终止并标记为 failed。

这是为了防止：
- 任务卡死
- 资源占用
- 影响其他任务

## 日志管理

### 日志文件位置

```
logs/
├── task_scheduling.log        # 当前日志文件
├── task_scheduling.log.1     # 轮转日志 1
├── task_scheduling.log.2     # 轮转日志 2
├── ...
└── task_scheduling.log.5     # 轮转日志 5
```

### 日志内容

日志记录包括：
- 系统启动/关闭事件
- Redis 连接状态
- 任务创建/更新/删除操作
- 任务执行结果 (stdout/stderr)
- 任务超时终止记录
- CLI 操作记录

### 日志级别配置

```bash
# 默认 INFO 级别
TASK_SCHEDULING_LOG_LEVEL=DEBUG python -m task_scheduling.main
```

## 开发

```bash
# 进入项目目录
cd task_scheduling

# 安装开发依赖
pip install -e .

# 代码检查
python -m py_compile src/task_scheduling/**/*.py
```

## 已知问题

### Windows 编码问题

Windows 控制台默认使用 GBK 编码，如果任务脚本输出中文或特殊字符，可能导致：
- 任务输出无法正确显示
- subprocess 解码失败导致静默吞掉输出

**解决方案**：任务脚本添加编码修复：

```python
#!/usr/bin/env python3
import sys
import io

# Windows 控制台编码修复
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
```

## 更新日志

### 2026-05-22
- **新增**: 任务启用/禁用功能
  - 任务新增 `enabled` 字段，支持动态开关
  - 禁用后的任务不会自动执行
  - 前端支持启用/禁用切换按钮
- **新增**: 执行历史记录与统计
  - 完整的任务执行记录存储
  - API 接口: `/tasks/executions`, `/tasks/stats`
  - 单任务执行历史: `/tasks/<id>/executions`, `/tasks/<id>/stats`
- **新增**: React 前端界面
  - 任务列表页面，支持启用/禁用切换
  - 执行统计页面，展示成功/失败趋势
  - 任务详情页面，包含执行图表与历史记录
  - 使用 Recharts 实现数据可视化

### 2026-05-21
- **修复**: Windows 环境下 subprocess 输出编码问题
  - `scheduler.py` 和 `worker.py` 添加 `encoding="utf-8", errors="replace"`
  - 修复任务输出被静默吞掉的问题
- **优化**: `long_task.py` 移除 emoji 字符，避免 Windows GBK 编码错误

## License

MIT