from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import uvicorn

from modules.themoviedb import TheMovieDbModule
from schemas.types import MediaType
from core.config import Settings
from api.health import router as health_router
from database.init_db import init_database, create_database_if_not_exists
from core.cache import init_cache, close_cache

# 全局模块实例
tmdb_module = TheMovieDbModule()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理，在启动时初始化模块，在关闭时停止模块。
    """
    print("Initializing database...")
    try:
        # 创建数据库（如果不存在）
        create_database_if_not_exists()
        # 初始化数据库表
        init_database()
        print("Database initialized successfully")
    except Exception as e:
        print(f"Failed to initialize database: {e}")
        # 在生产环境中，可能需要在这里退出应用
    
    print("Initializing cache...")
    await init_cache()

    print("Initializing TheMovieDbModule...")
    tmdb_module.init_module()
    yield
    print("Stopping TheMovieDbModule...")
    tmdb_module.stop()
    print("Closing cache...")
    await close_cache()

app = FastAPI(
    title="MoviePilot-Library",
    description="独立的影音信息库服务，提供刮削和元数据管理。",
    version="1.0.0",
    lifespan=lifespan
)

# 挂载静态文件目录
app.mount("/static", StaticFiles(directory="library/static"), name="static")

# 注册API路由
app.include_router(health_router)

@app.get("/ui", response_class=FileResponse, summary="获取前端UI页面")
async def get_ui():
    """
    提供一个简单的前端页面用于测试和展示刮削功能。
    """
    return "library/static/index.html"

@app.get("/")
async def root():
    return {"message": "MoviePilot-Library service is running.", "ui": "/ui"}

@app.get("/api/v1/scrape/{mtype}/{tmdb_id}", summary="根据ID刮削媒体信息")
async def scrape_by_id(mtype: str, tmdb_id: int):
    """
    根据TMDB ID刮削媒体信息
    - **mtype**: 媒体类型, 'movie' 或 'tv'
    - **tmdb_id**: TheMovieDb的媒体ID
    """
    media_type = None
    if mtype == "movie":
        media_type = MediaType.MOVIE
    elif mtype == "tv":
        media_type = MediaType.TV
    else:
        raise HTTPException(status_code=400, detail="无效的媒体类型，请使用 'movie' 或 'tv'。")

    try:
        media_info = await tmdb_module.async_recognize_media(tmdbid=tmdb_id, mtype=media_type)
        if media_info and media_info.tmdb_info:
            return media_info.tmdb_info
        else:
            raise HTTPException(status_code=404, detail=f"未找到TMDB ID为 {tmdb_id} 的媒体。")
    except Exception as e:
        print(f"刮削过程中发生错误: {e}")
        raise HTTPException(status_code=500, detail=f"刮削过程中发生内部错误: {e}")

if __name__ == "__main__":
    settings = Settings()
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
