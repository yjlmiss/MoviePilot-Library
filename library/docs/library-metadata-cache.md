# 信息库服务：元数据与图片持久化缓存设计

本文档定义 MoviePilot「信息库服务（Library Service）」中，影视元数据与图片的持久化缓存方案。该方案旨在提供稳定、可复用、可扩展的缓存能力，支撑核心服务在不同场景下的高效查询与生成 `.nfo` 等下游能力。

## 目标与设计原则

- 一致性：以外部ID（TMDB/TVDB/IMDB/豆瓣等）为主键域，统一归并成内部ID。
- 可复用：原始数据与规范化数据并存，既保留源站JSON快照，也保存规范化后的结构化模型。
- 稳健的图片缓存：原图+派生变体，内容哈希去重，变体可再生。
- 可插拔存储：默认本地文件系统，可切 S3 兼容对象存储与 CDN。
- 强缓存友好：稳定URL、ETag、Cache-Control、不可变变体，以提升CDN/浏览器命中率。
- 易维护：TTL/条件请求刷新，后台队列化预生成与清理，提供管理接口。

## 技术栈与迁移

- 数据库：生产建议 PostgreSQL；单机/开发可用 SQLite。
- ORM：使用 SQLAlchemy（模型与查询）。
- 迁移：使用 Alembic（数据库模式版本化与升级）。

## 数据模型（概要）

统一将影片、剧集、季、集、人物、合集中台化为「媒体实体」，并维护外部ID映射与源站快照。图片采用原图与派生变体的两级结构。

### 表结构要点

1) 统一主实体与外部ID映射

- media：统一实体（movie|tv|season|episode|person|collection），含标题、年份、状态等。
- external_id：外部ID映射（provider+external_key 唯一）指向 media。

2) 源站JSON快照与TTL

- provider_payload：按 provider 存储原始JSON、ETag/Last-Modified、抓取时间、过期时间。

3) 结构化细表（可选，便于高效查询与聚合）

- movie、tv_show、season、episode、person、collection 等，按需拆表。
- alias_title：多语言标题/别名。
- credit：演职员信息。
- genre/keyword 及其关联表。

4) 图片缓存

- artwork：原图记录，含 content_hash、原始扩展名、尺寸、路径、类型（poster|backdrop|profile|logo|still 等）。
- artwork_variant：派生变体（宽高、适配方式、格式、质量、文件路径），可删后再生。

### 示例（仅关键字段，真实实现建议用 SQLAlchemy 定义）

```sql
CREATE TABLE media (
  id                BIGSERIAL PRIMARY KEY,
  media_type        VARCHAR(16) NOT NULL,        -- movie|tv|season|episode|person|collection
  canonical_key     VARCHAR(128) UNIQUE NOT NULL, -- 例: tmdb:movie:603
  title             TEXT,
  original_title    TEXT,
  year              INT,
  release_date      DATE,
  overview          TEXT,
  language          VARCHAR(8),
  runtime           INT,
  status            VARCHAR(32),
  popularity        DOUBLE PRECISION,
  rating            DOUBLE PRECISION,
  vote_count        INT,
  created_at        TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at        TIMESTAMP NOT NULL DEFAULT NOW(),
  expires_at        TIMESTAMP
);

CREATE TABLE external_id (
  id           BIGSERIAL PRIMARY KEY,
  media_id     BIGINT REFERENCES media(id) ON DELETE CASCADE,
  provider     VARCHAR(32) NOT NULL,            -- tmdb|tvdb|imdb|douban
  external_key VARCHAR(128) NOT NULL,
  UNIQUE (provider, external_key)
);

CREATE TABLE provider_payload (
  id            BIGSERIAL PRIMARY KEY,
  media_id      BIGINT REFERENCES media(id) ON DELETE CASCADE,
  provider      VARCHAR(32) NOT NULL,
  etag          TEXT,
  last_modified TEXT,
  fetched_at    TIMESTAMP NOT NULL DEFAULT NOW(),
  expires_at    TIMESTAMP,
  payload_json  JSONB NOT NULL
);

CREATE TABLE artwork (
  id              BIGSERIAL PRIMARY KEY,
  media_id        BIGINT REFERENCES media(id) ON DELETE CASCADE,
  artwork_type    VARCHAR(16) NOT NULL,         -- poster|backdrop|profile|logo|still
  source          VARCHAR(32) NOT NULL,         -- tmdb|douban|local
  source_key      TEXT,
  content_hash    CHAR(64) NOT NULL,            -- sha256
  original_ext    VARCHAR(8) NOT NULL,          -- jpg|png|webp
  original_path   TEXT NOT NULL,
  width           INT,
  height          INT,
  created_at      TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (content_hash)
);

CREATE TABLE artwork_variant (
  id                BIGSERIAL PRIMARY KEY,
  artwork_id        BIGINT REFERENCES artwork(id) ON DELETE CASCADE,
  width             INT,
  height            INT,
  fit               VARCHAR(8) NOT NULL,         -- cover|contain|inside|outside
  format            VARCHAR(8) NOT NULL,         -- webp|jpg|avif
  quality           INT NOT NULL,                -- 1-100
  file_path         TEXT NOT NULL,
  file_size         BIGINT,
  created_at        TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (artwork_id, width, height, fit, format, quality)
);
```

## 文件与对象存储

默认本地文件系统，可切换 S3 兼容对象存储，路径/Key 规则保持一致，方便迁移与CDN接入。

- 根路径：`<DATA_DIR>/artifacts/images/`
- 原图：`original/<hash_prefix>/<content_hash>.<ext>`
- 变体：`variants/<hash_prefix>/<content_hash>/<w>x<h>-<fit>-q<q>.<format>`

对象存储配置（示例）：`S3_ENDPOINT`、`S3_BUCKET`、`S3_ACCESS_KEY`、`S3_SECRET_KEY`、`S3_REGION`、`S3_BASE_URL`。

## 图片下载、变体生成与清理

- 下载：统一下载层（超时/重试/代理），完成后计算 sha256 内容哈希，命中去重；失败重试与熔断策略。
- 变体：默认按需生成，后台预生成常用规格（如海报 w=300,500；背景 w=780,1280；头像 w=180）。
- 编码：推荐 WebP（质量 85），可选 AVIF/JPEG；适配策略 `fit=cover|contain`。
- 清理：原图长期保留；变体按 LRU/TTL 清理或在存储配额高水位触发GC。

## 元数据缓存生命周期

- TTL 策略：
  - TMDB/TVDB：默认 30 天；热播剧/近期更新 7 天。
  - 豆瓣：可设 60 天或用 ETag/Last-Modified 维持。
- 刷新：
  - 正常读取：`expires_at > now()` 直接返回。
  - 过期：后台刷新（立即返回旧值）或 `force_refresh=true` 同步刷新。
  - 条件请求：如源站 304 则仅延长 `expires_at`。
- 并发控制：同一 `canonical_key` 刷新使用分布式锁（DB/Redis），请求级去重（短时窗口内复用结果）。

## API 设计（Library Service）

- `GET /v1/media/{provider}/{type}/{external_id}`
  - 参数：`autocreate`、`force_refresh`、`language`
  - 返回：规范化媒体结构 + 图片清单（按类型/语言/评分排序）
- `POST /v1/media/bulk`：批量查询（<=100）
- `POST /v1/media/refresh`：后台刷新指定 `canonical_key` 列表
- `GET /v1/search`：按标题/年份等搜索并落库
- `GET /v1/images/{artwork_id}` 或 `.../by-hash/{content_hash}`
  - 参数：`w`、`h`、`fit`、`q`、`format`
  - 响应：`ETag`、`Cache-Control: public, max-age=31536000, immutable`
- 管理接口：
  - `POST /v1/admin/evict`：清理变体（按条件或按媒体）
  - `GET /v1/admin/stats`：容量/命中率/热度
  - `POST /v1/admin/merge`：合并重复媒体记录

## 与核心服务的协作

1) 有外部ID：核心服务直接 `GET /v1/media/...`，返回结构化元数据与图片URL。
2) 无外部ID：先解析文件名得到候选（或由库服务提供 `/v1/parse`），再 `search`/`media` 落库。
3) 生成 `.nfo`：优先使用库服务返回的规范化结构与图片变体URL。
4) “已拥有”状态（可选）：核心服务在整理入库后回传占有记录，内容发现可做已拥有标记。

## 性能与可用性

- 缓存层：进程内LRU + 可选 Redis。
- 批量接口与HTTP Keep-Alive 降低RTT。
- 后台任务：刷新、预生成、清理由队列执行（Celery/ARQ/线程池）。
- 速率限制：按 provider 设置速率与指数退避重试，避免封禁。
- 观测：命中率、延迟、错误率、队列长度、磁盘/对象存储容量。

## 配置项建议（library/core/config.py）

- 数据库：`DATABASE_URL`（Postgres/SQLite）
- 存储：`STORAGE_BACKEND=local|s3`、`DATA_DIR`、`S3_*`
- 图片：`DEFAULT_FORMAT=webp`、`DEFAULT_QUALITY=85`、预生成规格（海报/背景/头像）
- 缓存：`METADATA_TTL_DAYS`、`HOT_TV_TTL_DAYS`、`ENABLE_CONDITIONAL_GET`
- 并发：`MAX_CONCURRENT_SCRAPES`、`LOCK_BACKEND=db|redis`

## 最小可实施路径（MVP）

1) 落库与查询：实现 `media`/`external_id`/`provider_payload`/`artwork`/`artwork_variant`，完成 `GET /v1/media/*` 与 `GET /v1/images/*`。
2) 刷新与条件请求：TTL 与 304 处理，过期后台刷新。
3) 存储扩展：接入 S3 与 CDN，加入清理工具与合并工具。

## 刮削器插件化与热更新

为提升扩展性与稳定性，刮削能力设计为“插件化 + 热更新”。支持两类实现：

- 纯 Python 网络抓取：`requests/httpx` + 选择器解析（lxml/bs4/selectolax）。
- 浏览器自动化抓取：`Playwright`（动态渲染、反爬适配）。

### 插件目录与清单

- 目录：`plugins/{provider_name}/`
- 清单：`plugin.yaml`
  - 字段示例：
    - `name`、`version`、`entry`（入口模块路径）
    - `deps`（依赖清单）
    - `capabilities`（支持能力：fetch/search/images 等）
    - `permissions`（网络/文件/进程等权限）

### 插件接口（建议）

- `def get_capabilities() -> dict`
- `async def fetch_media(by: str, value: str, type: str, language: str) -> NormalizedMedia`
- `async def search(query: str, year: int | None, language: str | None) -> list[NormalizedMedia]`
- `async def fetch_images(media: dict) -> list[ArtworkSpec]`

输出需符合统一规范化 Schema，便于直接写入 `media`/`external_id`/`provider_payload`/`artwork`。

### 加载与热更新

- MVP：进程内加载（importlib），使用文件变更监听（watchdog）触发重载。
- 增强：子进程隔离（推荐 Playwright），以 JSON-RPC/gRPC 通信；热更新即平滑重启子进程。
- 步骤：校验 `plugin.yaml` → 安装/更新依赖（独立 venv）→ 启动/健康检查 → 切换流量 → 卸载旧版本。

### Playwright 运行时要点

- 共享浏览器实例、隔离 context；超时、重试与资源限制（最大并发、CPU/内存上限）。
- 代理/UA/Headers 可配置；等待条件（网络空闲、选择器可见）后提取。
- 安全：页面请求域名白名单；脚本执行时间上限；文件系统沙箱。

## 安全与隔离

- 插件依赖隔离：每插件独立虚拟环境（`plugins/{name}/.venv`）。
- 沙箱：限制可导入模块，禁止危险系统调用；网络访问白名单与最大出站速率。
- 资源限制：子进程级 CPU/内存/执行时长限制；崩溃隔离与自动拉起。
- 输入校验：URL、尺寸、格式、语言等参数严格校验；防止路径遍历与注入。

## 配置参考（示例）

```
DATABASE_URL=postgresql+psycopg2://user:pass@db:5432/moviepilot
STORAGE_BACKEND=local # 或 s3
DATA_DIR=/data/moviepilot-library
S3_ENDPOINT=https://s3.example.com
S3_BUCKET=moviepilot
S3_ACCESS_KEY=xxx
S3_SECRET_KEY=yyy
S3_REGION=auto
S3_BASE_URL=https://cdn.example.com/moviepilot

DEFAULT_FORMAT=webp
DEFAULT_QUALITY=85
POSTER_SIZES=300,500
BACKDROP_SIZES=780,1280
PROFILE_SIZES=180

METADATA_TTL_DAYS=30
HOT_TV_TTL_DAYS=7
ENABLE_CONDITIONAL_GET=true

MAX_CONCURRENT_SCRAPES=8
LOCK_BACKEND=db
```

## 数据目录布局（本地存储）

```
<DATA_DIR>/
  artifacts/
    images/
      original/<hash_prefix>/<content_hash>.<ext>
      variants/<hash_prefix>/<content_hash>/<w>x<h>-<fit>-q<q>.<format>
  cache/
  logs/
  tmp/
```

## 故障与回退策略

- 上游失败：返回最近一次成功快照并标记 `stale=true`，后台重试；超过阈值触发降级策略与告警。
- 插件失败：记录错误并隔离，自动退回备用插件或内置抓取器；多次失败自动熔断。
- 存储异常：本地与 S3 可配置降级；写失败回滚数据库事务，避免“记录存在/文件缺失”。

## 版本化与兼容性

- 数据库：Alembic 迁移管理版本（升级/回滚），生产上线前必须执行迁移脚本。
- API：采用 `/v1/...` 版本前缀，新增字段向后兼容；破坏性变更需 `/v2`。


