## MoviePilot-Library 影音信息库服务

独立的 FastAPI 服务，为 MoviePilot 提供刮削与元数据管理能力（TMDB 优先）。

### 环境要求
- Python 3.10+
- macOS/Linux/Windows 任一

### 安装与运行
1) 创建虚拟环境并安装依赖

```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
python -m pip install -U pip setuptools wheel
python -m pip install -r library/requirements.txt
```

2) 启动服务

```bash
uvicorn library.main:app --host 0.0.0.0 --port 3002 --log-level info
# 或直接
python library/main.py
```

启动成功后访问：
- 健康检查: http://127.0.0.1:3002/

### 配置说明
配置文件默认位置：`config/app.env`

关键配置（在 `library/core/config.py` 中定义，支持通过环境变量/`app.env` 覆盖）：
- `HOST`: 服务监听地址，默认 `0.0.0.0`
- `PORT`: 业务默认端口（用于 `python library/main.py` 直接运行），默认 `3001`（uvicorn 启动时以命令行端口为准）
- `TMDB_API_KEY`: TMDB API Key
- `TMDB_API_DOMAIN`: TMDB API 域名，默认 `api.themoviedb.org`
- `TMDB_IMAGE_DOMAIN`: TMDB 图片域名，默认 `image.tmdb.org`
- `TMDB_LOCALE`: TMDB 元数据语言，默认 `zh`
- `PROXY_HOST`: 可选，HTTP(S) 代理，示例 `http://127.0.0.1:7890`

首次运行会自动创建以下目录/文件：
- `config/category.yaml`（二级分类策略）
- `config/logs/`, `config/temp/`, `config/cookies/`

### API 速览
- GET `/` 服务健康检查
- GET `/api/v1/scrape/{mtype}/{tmdb_id}` 根据 TMDB ID 刮削媒体信息
  - `mtype`: `movie` 或 `tv`
  - `tmdb_id`: TMDB 的媒体 ID（整数）

示例：
```bash
# 电影 Fight Club (tmdb_id=550)
curl "http://127.0.0.1:3002/api/v1/scrape/movie/550"

# 电视剧 The Last of Us (示例 tmdb_id=100088)
curl "http://127.0.0.1:3002/api/v1/scrape/tv/100088"
```

返回示例（简化）：
```json
{
  "id": 550,
  "media_type": "movie",
  "title": "搏击俱乐部",
  "release_date": "1999-10-15",
  "genres": [...],
  "overview": "..."
}
```

### 变更记录
- 2025-08: 新增 `library/requirements.txt` 依赖项（python-dotenv、chardet、ruamel.yaml 等），修复 TMDB 模块导入问题（前向引用避免 `MetaBase` 导致的导入期 NameError）。

### 故障排查
- 启动报 `NameError: MetaBase is not defined`
  - 已在 `library/modules/themoviedb/__init__.py` 使用前向注解并补充必要枚举导入，更新代码后重启。
- 无法访问 TMDB 或报网络错误
  - 检查 `TMDB_API_KEY` 是否有效；必要时设置 `PROXY_HOST`。
- 端口冲突
  - 更换 `--port` 参数或修改进程占用。
