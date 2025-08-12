"""
健康检查 API 接口
用于监控服务状态和数据库连接
"""

from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from ..database.connection import get_database_engine
from ..core.config import Settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/")
async def health_check():
    """基础健康检查"""
    return {
        "status": "healthy",
        "service": "MoviePilot Library Service",
        "version": "1.0.0"
    }


@router.get("/db")
async def database_health_check():
    """数据库连接健康检查"""
    try:
        engine = get_database_engine()
        
        # 测试数据库连接
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 as test"))
            row = result.fetchone()
            
            if row and row.test == 1:
                return {
                    "status": "healthy",
                    "database": "connected",
                    "message": "Database connection successful"
                }
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Database connection test failed"
                )
                
    except OperationalError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Database connection failed: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Health check failed: {str(e)}"
        )


@router.get("/config")
async def config_health_check():
    """配置健康检查"""
    try:
        settings = Settings()
        
        # 检查关键配置
        config_status = {
            "database_url": "configured" if settings.DATABASE_URL else "missing",
            "host": settings.HOST,
            "port": settings.PORT,
            "debug": settings.DEBUG,
            "log_level": settings.LOG_LEVEL
        }
        
        return {
            "status": "healthy",
            "config": config_status
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Configuration check failed: {str(e)}"
        )


@router.get("/ready")
async def readiness_check():
    """就绪状态检查（包含所有依赖）"""
    try:
        # 检查数据库连接
        engine = get_database_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        
        # 检查配置
        settings = Settings()
        if not settings.DATABASE_URL:
            raise Exception("Database URL not configured")
        
        return {
            "status": "ready",
            "message": "Service is ready to handle requests"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Service not ready: {str(e)}"
        )
