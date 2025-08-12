"""
数据库会话管理
提供同步和异步数据库会话的创建和管理
"""

from contextlib import contextmanager
from typing import Generator, AsyncGenerator
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from .connection import get_database_engine, get_async_database_engine

# 创建会话工厂
SyncSessionLocal = sessionmaker(
    bind=get_database_engine(),
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)

AsyncSessionLocal = async_sessionmaker(
    bind=get_async_database_engine(),
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """获取同步数据库会话的上下文管理器"""
    session = SyncSessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


async def get_async_db_session() -> AsyncGenerator[AsyncSession, None]:
    """获取异步数据库会话的异步生成器"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def get_db_session_direct() -> Session:
    """直接获取同步数据库会话（需要手动管理）"""
    return SyncSessionLocal()


async def get_async_db_session_direct() -> AsyncSession:
    """直接获取异步数据库会话（需要手动管理）"""
    return AsyncSessionLocal()
