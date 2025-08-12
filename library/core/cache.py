"""
Asynchronous cache module using aiosqlite.
"""
import aiosqlite
from .config import config

_db = None

async def get_cache_db():
    """Get the cache database connection."""
    return _db


async def init_cache():
    """Initialize the cache database."""
    global _db
    if config.DATABASE_URL.startswith("sqlite"):
        _db = await aiosqlite.connect(config.SQLITE_PATH)


async def close_cache():
    """Close the cache database connection."""
    if _db:
        await _db.close()


async def get(key: str):
    """Get a value from the cache."""
    if not _db:
        return None
    cursor = await _db.execute("SELECT value FROM cache WHERE key = ?", (key,))
    row = await cursor.fetchone()
    return row[0] if row else None


async def set(key: str, value: str):
    """Set a value in the cache."""
    if not _db:
        return
    await _db.execute(
        "INSERT OR REPLACE INTO cache (key, value) VALUES (?, ?)", (key, value)
    )
    await _db.commit()
