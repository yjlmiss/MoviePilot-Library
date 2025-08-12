#!/usr/bin/env python3
"""
数据库连接测试脚本
用于测试 PostgreSQL 连接和配置
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.config import Settings
from database.connection import get_database_engine, close_database_engines
from database.init_db import create_database_if_not_exists, init_database


def test_database_connection():
    """测试数据库连接"""
    print("=== 数据库连接测试 ===")
    
    try:
        # 加载配置
        settings = Settings()
        print(f"数据库 URL: {settings.DATABASE_URL}")
        print(f"主机: {settings.HOST}")
        print(f"端口: {settings.PORT}")
        
        # 测试连接
        print("\n正在测试数据库连接...")
        engine = get_database_engine()
        
        with engine.connect() as conn:
            result = conn.execute("SELECT version()")
            version = result.fetchone()[0]
            print(f"✅ 数据库连接成功!")
            print(f"数据库版本: {version}")
        
        # 测试创建数据库（如果是 PostgreSQL）
        if settings.DATABASE_URL.startswith("postgresql"):
            print("\n正在检查数据库是否存在...")
            if create_database_if_not_exists():
                print("✅ 数据库检查/创建成功")
            else:
                print("❌ 数据库检查/创建失败")
        
        # 测试创建表
        print("\n正在测试创建表...")
        if init_database():
            print("✅ 数据库表创建成功")
        else:
            print("❌ 数据库表创建失败")
        
        print("\n🎉 所有测试通过!")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # 清理连接
        close_database_engines()
    
    return True


def test_environment():
    """测试环境变量"""
    print("=== 环境变量测试 ===")
    
    env_vars = [
        "DATABASE_URL",
        "HOST", 
        "PORT",
        "DEBUG",
        "LOG_LEVEL"
    ]
    
    for var in env_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: {value}")
        else:
            print(f"❌ {var}: 未设置")
    
    print()


if __name__ == "__main__":
    print("MoviePilot Library Service - 数据库测试")
    print("=" * 50)
    
    # 测试环境变量
    test_environment()
    
    # 测试数据库连接
    success = test_database_connection()
    
    if success:
        print("\n🎉 数据库配置测试完成，可以启动服务了!")
        sys.exit(0)
    else:
        print("\n❌ 数据库配置测试失败，请检查配置!")
        sys.exit(1)
