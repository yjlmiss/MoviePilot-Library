"""
数据库连接管理
支持 PostgreSQL 和 SQLite，提供同步和异步连接
"""

import logging
from typing import Optional
from sqlalchemy import create_engine, Engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine
from sqlalchemy.pool import QueuePool, NullPool

from ..core.config import Settings

logger = logging.getLogger(__name__)

# 全局引擎实例
_sync_engine: Optional[Engine] = None
_async_engine: Optional[AsyncEngine] = None


def get_database_engine() -> Engine:
    """获取同步数据库引擎"""
    global _sync_engine
    if _sync_engine is None:
        _sync_engine = _create_sync_engine()
    return _sync_engine


def get_async_database_engine() -> AsyncEngine:
    """获取异步数据库引擎"""
    global _async_engine
    if _async_engine is None:
        _async_engine = _create_async_engine()
    return _async_engine


def _create_sync_engine() -> Engine:
    """创建同步数据库引擎"""
    settings = Settings()
    database_url = settings.DATABASE_URL
    
    # 根据数据库类型配置连接参数
    if database_url.startswith("sqlite"):
        # SQLite 配置
        connect_args = {
            "timeout": settings.DB_TIMEOUT,
            "check_same_thread": False
        }
        if settings.DB_WAL_ENABLE:
            connect_args["isolation_level"] = None
        
        engine = create_engine(
            database_url,
            echo=settings.DB_ECHO,
            connect_args=connect_args,
            poolclass=NullPool  # SQLite 使用 NullPool
        )
        
        # 启用 WAL 模式
        if settings.DB_WAL_ENABLE:
            with engine.connect() as conn:
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA synchronous=NORMAL")
                conn.execute("PRAGMA cache_size=10000")
                conn.execute("PRAGMA temp_store=MEMORY")
                logger.info("SQLite WAL mode enabled")
    
    elif database_url.startswith("postgresql"):
        # PostgreSQL 配置
        engine = create_engine(
            database_url,
            echo=settings.DB_ECHO,
            poolclass=QueuePool,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_POOL_OVERFLOW,
            pool_recycle=settings.DB_POOL_RECYCLE,
            pool_timeout=settings.DB_POOL_TIMEOUT,
            pool_pre_ping=settings.DB_POOL_PRE_PING,
            pool_reset_on_return="commit"
        )
        logger.info("PostgreSQL engine created with connection pool")
    
    else:
        raise ValueError(f"Unsupported database URL: {database_url}")
    
    return engine


def _create_async_engine() -> AsyncEngine:
    """创建异步数据库引擎"""
    settings = Settings()
    database_url = settings.DATABASE_URL
    
    # 转换为异步连接字符串
    if database_url.startswith("sqlite"):
        async_url = database_url.replace("sqlite:///", "sqlite+aiosqlite:///")
        connect_args = {
            "timeout": settings.DB_TIMEOUT,
            "check_same_thread": False
        }
        if settings.DB_WAL_ENABLE:
            connect_args["isolation_level"] = None
        
        engine = create_async_engine(
            async_url,
            echo=settings.DB_ECHO,
            connect_args=connect_args,
            poolclass=NullPool
        )
    
    elif database_url.startswith("postgresql"):
        # 转换为异步 PostgreSQL 连接
        async_url = database_url.replace("postgresql+psycopg2://", "postgresql+asyncpg://")
        engine = create_async_engine(
            async_url,
            echo=settings.DB_ECHO,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_POOL_OVERFLOW,
            pool_recycle=settings.DB_POOL_RECYCLE,
            pool_timeout=settings.DB_POOL_TIMEOUT,
            pool_pre_ping=settings.DB_POOL_PRE_PING
        )
        logger.info("Async PostgreSQL engine created")
    
    else:
        raise ValueError(f"Unsupported database URL: {database_url}")
    
    return engine


def close_database_engines():
    """关闭数据库引擎"""
    global _sync_engine, _async_engine
    
    if _sync_engine:
        _sync_engine.dispose()
        _sync_engine = None
        logger.info("Sync database engine disposed")
    
    if _async_engine:
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # 如果事件循环正在运行，创建任务来关闭引擎
                loop.create_task(_async_engine.dispose())
            else:
                loop.run_until_complete(_async_engine.dispose())
        except RuntimeError:
            # 如果没有事件循环，直接关闭
            pass
        _async_engine = None
        logger.info("Async database engine disposed")
