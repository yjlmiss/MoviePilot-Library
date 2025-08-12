# 信息库服务交付计划（阶段、验收标准与测试用例）

本文档定义信息库服务（Library Service）的分阶段交付计划，每阶段包含明确的验收标准与测试用例清单，覆盖：元数据缓存、图片缓存、API、并发控制、存储后端、插件化刮削器（含 Playwright）与运维管理等。

## 0. 目标与范围

- 目标：提供稳定可扩展的影视元数据与图片缓存服务，供核心服务调用，支持插件化刮削器与热更新。
- 范围：数据库模型与迁移、抓取与缓存、图片处理与强缓存、API、并发控制、可插拔存储、插件管理、监控与限流、管理接口。

---

## 1. 阶段里程碑与验收标准

### 阶段0：基础环境与骨架
- 工作项：
  - 配置 `DATABASE_URL`（PostgreSQL/SQLite）与基础配置模块
  - 启动/健康检查 `/healthz`
- 验收标准：
  - 服务可启动，`/healthz` 返回 200
  - 以环境变量切换 SQLite 和 PostgreSQL 均可运行

### 阶段1：数据模型与迁移
- 工作项：
  - 用 SQLAlchemy 定义：`media`、`external_id`、`provider_payload`、`artwork`、`artwork_variant`
  - 配置 Alembic，生成首版迁移
- 验收标准：
  - 迁移执行后表结构与约束正确，回滚/重跑无错误

### 阶段2：元数据抓取与缓存（TMDB 优先）
- 工作项：
  - 接入 TMDB；写入 `provider_payload` 原始 JSON 与 `media`/`external_id`
  - TTL 与条件请求（ETag/Last-Modified）
- 验收标准：
  - `GET /v1/media/tmdb/{type}/{id}?autocreate=true` 首次可落库并返回
  - `expires_at` 内命中缓存，过期后 304 仅续期

### 阶段3：图片缓存与变体
- 工作项：
  - 原图下载去重（sha256），写入 `artwork`
  - 变体生成与缓存，`artwork_variant` 记录
  - 接口 `GET /v1/images/{artwork_id}`、`/v1/images/by-hash/{hash}`；ETag/Cache-Control
- 验收标准：
  - 首次 200，后续相同参数 `If-None-Match` 返回 304
  - 非法参数 400；不支持格式自动回退

### 阶段4：对外 API 与批量能力
- 工作项：
  - `GET /v1/media/{provider}/{type}/{id}`
  - `POST /v1/media/bulk`（≤100）
  - `POST /v1/media/refresh`（后台刷新）
- 验收标准：
  - 批量接口幂等且吞吐稳定；刷新可观测入队与完成

### 阶段5：并发控制与后台任务
- 工作项：
  - 同一 `canonical_key` 刷新互斥（DB/Redis 锁）
  - 刷新与变体预生成后台化
- 验收标准：
  - 并发 50 请求同一 `canonical_key` 实际仅一次上游抓取

### 阶段6：可插拔存储（S3/本地）
- 工作项：
  - 存储接口抽象；实现 `LocalStorage` 与 `S3Storage`
  - 支持 MinIO；可配置 `S3_BASE_URL` 走 CDN
- 验收标准：
  - 切换后无需改业务代码即可读写；S3 URL 可直链访问且带缓存头

### 阶段7：刮削器插件化与热更新（requests/httpx + Playwright）
- 工作项：
  - 插件接口/清单规范；加载器与目录监听（热更新）
  - Playwright 运行时（共享浏览器、隔离 context、超时/资源限制）
  - 依赖隔离（每插件独立 venv）
- 验收标准：
  - 无需重启，新增/更新插件即可生效；崩溃隔离
  - Playwright 插件可抓取动态内容并产出规范化数据

### 阶段8：管理与运维接口
- 工作项：
  - `POST /v1/admin/evict` 变体清理（LRU/TTL/过滤）
  - `GET /v1/admin/stats`（命中率、容量、热度）
  - `POST /v1/admin/merge`（重复媒体合并）
- 验收标准：
  - 清理按条件生效，统计准确；合并后引用与索引一致

### 阶段9：观测与限流
- 工作项：
  - 指标（Prometheus/OpenMetrics）与结构化日志
  - 上游抓取与图片派生速率限制与指数退避
- 验收标准：
  - 可观测请求量/延迟/错误率/上游调用量；限流与退避生效

### 阶段10：与核心服务集成回归
- 工作项：
  - 在核心服务配置信息库地址；`.nfo` 使用库服务数据
  - （可选）“已拥有”状态回传并在内容发现展示
- 验收标准：
  - 端到端流程闭环：搜索→下载→整理→写 `.nfo` 与图片→前端展示

---

## 2. 测试用例清单

### 2.1 元数据缓存
- 新增命中：首次 `autocreate=true` 创建并返回
- 命中缓存：`expires_at` 内不上游
- 过期刷新：返回旧值并后台刷新；`force_refresh=true` 同步刷新
- 条件请求：304 续期
- 异常：4xx/5xx/网络超时/限流退避
- 语言回退：`zh-CN -> zh -> en -> original_language`

### 2.2 图片与变体
- 去重：相同内容 hash 只保留一份原图
- 变体：不同 `w/h/fit/format/q` 可复用缓存
- 强缓存：`ETag`、`immutable`、304 命中
- 错参：非法尺寸/格式 400，AVIF 不支持时回退
- 边界：超大图、损坏图、透明通道

### 2.3 存储
- Local 与 S3 切换无业务改动
- MinIO 集成与直链访问
- S3 异常时的降级（如设计有）

### 2.4 API 正确性
- `GET /v1/media/...`：成功/不存在/非法 provider 参数
- `POST /v1/media/bulk`：≤100 限制、部分快速失败、顺序保持
- `POST /v1/media/refresh`：入队成功、幂等
- `GET /v1/images/...`：参数校验、200/304 行为

### 2.5 并发与锁
- 同一 `canonical_key` 并发刷新仅一次上游
- 同一外部ID并发创建仅一条记录成功

### 2.6 管理与清理
- `admin/evict`：按未访问 N 天清理变体，保留原图
- `admin/stats`：统计数据一致
- `admin/merge`：合并后引用迁移正确

### 2.7 安全
- 路径遍历/越权访问防护
- 插件沙箱：限制导入、CPU/内存/时间限制
- 网络访问白名单，防 SSRF

### 2.8 插件（requests/httpx）
- 安装/启用/禁用/更新（热更新）
- 插件失败不影响主进程
- 依赖独立 venv 与冲突处理

### 2.9 插件（Playwright）
- 浏览器实例复用与上下文隔离
- 代理/UA/超时/反爬策略
- 动态渲染页面字段抽取正确
- CI 通过本地 fixtures 或打标跳过

---

## 3. 插件化刮削器设计（摘要）

- 目录：`plugins/{provider}/`；清单：`plugin.yaml`（name/version/entry/deps/capabilities/permissions）
- 接口：`get_capabilities`、`fetch_media`、`search`、`fetch_images`
- 运行：
  - MVP：进程内加载（importlib）+ watchdog 热重载
  - 增强：子进程隔离 + JSON-RPC/gRPC 通信，平滑热更新
- Playwright：共享浏览器、隔离 context、资源限制、白名单与超时

---

## 4. 风险与回退

- 上游反爬与字段变更：保留 `provider_payload` 原始快照；规范化器可热修复；插件可热更新
- 存储容量压力：变体 LRU/TTL 清理与容量阈值 GC；原图长期保留
- 插件崩溃：子进程隔离与自动拉起；主流程回退到可用抓取器
- 数据迁移失败：Alembic 回滚；灰度发布

---

## 5. 里程碑交付物

- 设计与计划文档：`docs/library-metadata-cache.md`、`docs/library-delivery-plan.md`
- 模型与迁移：SQLAlchemy 模型、Alembic 迁移脚本
- 接口：`/v1/media/*`、`/v1/images/*`、管理接口与插件管理接口（逐步交付）
- CI 测试：覆盖上述测试用例的自动化用例与基准脚本


