"""
数据库初始化脚本
用于创建数据库、表和初始数据
"""

import logging
import asyncio
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from .connection import get_database_engine, get_async_database_engine
from .models import create_all_tables, create_all_tables_async

logger = logging.getLogger(__name__)


def init_database():
    """初始化数据库（同步版本）"""
    try:
        engine = get_database_engine()
        
        # 测试连接
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            logger.info("Database connection successful")
        
        # 创建所有表
        create_all_tables()
        logger.info("Database tables created successfully")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return False


async def init_database_async():
    """初始化数据库（异步版本）"""
    try:
        engine = get_async_database_engine()
        
        # 测试连接
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT 1"))
            logger.info("Database connection successful")
        
        # 创建所有表
        await create_all_tables_async()
        logger.info("Database tables created successfully")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return False


def create_database_if_not_exists():
    """如果数据库不存在则创建（仅 PostgreSQL）"""
    try:
        engine = get_database_engine()
        database_url = str(engine.url)
        
        if database_url.startswith("postgresql"):
            # 提取连接信息
            from urllib.parse import urlparse
            parsed = urlparse(database_url)
            
            # 创建不包含数据库名的连接字符串
            base_url = f"postgresql://{parsed.username}:{parsed.password}@{parsed.hostname}:{parsed.port}"
            
            # 连接到 postgres 数据库
            from sqlalchemy import create_engine
            base_engine = create_engine(base_url)
            
            database_name = parsed.path.lstrip('/')
            
            with base_engine.connect() as conn:
                # 检查数据库是否存在
                result = conn.execute(text(
                    "SELECT 1 FROM pg_database WHERE datname = :dbname"
                ), {"dbname": database_name})
                
                if not result.fetchone():
                    # 创建数据库
                    conn.execute(text(f"CREATE DATABASE {database_name}"))
                    conn.commit()
                    logger.info(f"Database '{database_name}' created successfully")
                else:
                    logger.info(f"Database '{database_name}' already exists")
            
            base_engine.dispose()
            
    except Exception as e:
        logger.error(f"Failed to create database: {e}")
        return False
    
    return True


if __name__ == "__main__":
    # 同步初始化
    if init_database():
        print("Database initialized successfully")
    else:
        print("Failed to initialize database")
    
    # 异步初始化
    # asyncio.run(init_database_async())
