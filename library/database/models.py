"""
数据库模型定义
包含所有数据库表的 SQLAlchemy 模型
"""

from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import MetaData

# 创建基础模型类
Base = declarative_base()

# 导入所有模型（后续会逐步添加）
# from .models.media import Media, ExternalId, ProviderPayload
# from .models.artwork import Artwork, ArtworkVariant

# 创建所有表
def create_all_tables():
    """创建所有数据库表"""
    from .connection import get_database_engine
    engine = get_database_engine()
    Base.metadata.create_all(bind=engine)


async def create_all_tables_async():
    """异步创建所有数据库表"""
    from .connection import get_async_database_engine
    engine = get_async_database_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
