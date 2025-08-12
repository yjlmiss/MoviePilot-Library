# MoviePilot Library Service - 数据库配置

## 概述

信息库服务支持 PostgreSQL 和 SQLite 两种数据库后端，默认配置为 PostgreSQL。

## 快速开始

### 1. 环境配置

复制环境配置模板（DEV/SIT 二选一或都创建）：
```bash
# DEV
cp config.env.example config.dev.env
# SIT
cp config.env.example config.sit.env
```

SIT 环境示例（可选）：
```bash
cp config.env.example .env.sit
# 编辑 .env.sit，设置：
# DATABASE_URL=postgresql+psycopg2://postgres:Db33Db33@localhost:5432/library
# 其余项沿用模板默认值
```

运行时选择环境方式（两种其一）：
- 临时：`source .env.sit && python main.py`
- 或者将 `.env.sit` 内容合并进 `.env`

编辑对应环境文件，配置数据库连接：
```bash
# DEV 示例（原始配置保留）
DATABASE_URL=postgresql+psycopg2://postgres:Db33Db33@192.168.2.109:5432/moviepilot_library

# SIT 示例（数据库名为 library，并指向本机）
# DATABASE_URL=postgresql+psycopg2://postgres:Db33Db33@localhost:5432/library

# 服务配置
HOST=0.0.0.0
PORT=3001
DEBUG=false
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 测试数据库连接

```bash
python test_db.py
```

### 4. 启动服务

```bash
# DEV 环境
APP_ENV=dev python main.py

# SIT 环境
APP_ENV=sit python main.py
```

## 数据库配置详解

### PostgreSQL 配置

- **连接字符串格式**：`postgresql+psycopg2://username:password@host:port/database`
- **连接池配置**：
  - `DB_POOL_SIZE`: 连接池大小（默认 10）
  - `DB_POOL_OVERFLOW`: 溢出连接数（默认 20）
  - `DB_POOL_RECYCLE`: 连接回收时间（默认 300 秒）
  - `DB_POOL_TIMEOUT`: 获取连接超时（默认 30 秒）

### SQLite 配置

- **连接字符串格式**：`sqlite:///./library.db`
- **WAL 模式**：默认启用，提升并发性能
- **超时配置**：`DB_TIMEOUT`（默认 60 秒）

## 健康检查接口

服务启动后，可通过以下接口检查状态：

- **基础健康检查**：`GET /health/`
- **数据库健康检查**：`GET /health/db`
- **配置健康检查**：`GET /health/config`
- **就绪状态检查**：`GET /health/ready`

## 数据库迁移

使用 Alembic 管理数据库版本：

```bash
# 初始化迁移
alembic init alembic

# 生成迁移脚本
alembic revision --autogenerate -m "Initial migration"

# 执行迁移
alembic upgrade head

# 查看迁移历史
alembic history

# 回滚迁移
alembic downgrade -1
```

## 故障排除

### 常见问题

1. **连接被拒绝**
   - 检查 PostgreSQL 服务是否运行
   - 验证 IP 地址和端口
   - 确认防火墙设置

2. **认证失败**
   - 检查用户名和密码
   - 确认 PostgreSQL 用户权限

3. **数据库不存在**
   - 服务会自动创建数据库（如果用户有权限）
   - 手动创建：`CREATE DATABASE moviepilot_library;`

### 日志查看

服务启动时会显示详细的连接和初始化日志，包括：
- 数据库连接状态
- 表创建结果
- 配置加载信息

## 开发说明

### 目录结构

```
library/
├── database/           # 数据库相关
│   ├── __init__.py
│   ├── connection.py   # 连接管理
│   ├── session.py      # 会话管理
│   ├── models.py       # 模型定义
│   └── init_db.py      # 初始化脚本
├── api/                # API 接口
│   └── health.py       # 健康检查
├── core/               # 核心配置
│   └── config.py       # 配置管理
├── alembic/            # 数据库迁移
├── config.env.example  # 环境配置模板
├── requirements.txt    # 依赖列表
└── test_db.py         # 连接测试脚本
```

### 扩展数据库

1. 在 `database/models/` 目录下添加新模型
2. 在 `database/models.py` 中导入新模型
3. 生成并执行迁移脚本

### 配置优先级（library 专用）

1. 环境变量（最高优先级）
2. `library/config.{APP_ENV}.env`
3. `library/.env.{APP_ENV}`
4. `library/.env`
5. `library/config.env.example`（最低优先级）
