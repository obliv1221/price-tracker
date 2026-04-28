import aiosqlite
import time
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "prices.db"


async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    try:
        yield db
    finally:
        await db.close()


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL UNIQUE,
                title TEXT,
                image_url TEXT,
                created_at REAL NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL REFERENCES items(id),
                price REAL,
                price_text TEXT,
                scraped_at REAL NOT NULL
            )
        """)
        await db.commit()


async def insert_item(db: aiosqlite.Connection, url: str, title: str, image_url: str) -> int:
    cursor = await db.execute(
        "INSERT OR IGNORE INTO items (url, title, image_url, created_at) VALUES (?, ?, ?, ?)",
        (url, title, image_url, time.time()),
    )
    await db.commit()
    if cursor.lastrowid and cursor.lastrowid > 0:
        return cursor.lastrowid
    row = await db.execute_fetchall("SELECT id FROM items WHERE url = ?", (url,))
    return row[0]["id"]


async def insert_price(db: aiosqlite.Connection, item_id: int, price: float | None, price_text: str):
    await db.execute(
        "INSERT INTO price_history (item_id, price, price_text, scraped_at) VALUES (?, ?, ?, ?)",
        (item_id, price, price_text, time.time()),
    )
    await db.commit()


async def get_all_items(db: aiosqlite.Connection) -> list[dict]:
    rows = await db.execute_fetchall("""
        SELECT i.id, i.url, i.title, i.image_url, i.created_at,
               ph.price, ph.price_text, ph.scraped_at
        FROM items i
        LEFT JOIN price_history ph ON ph.id = (
            SELECT id FROM price_history WHERE item_id = i.id ORDER BY scraped_at DESC LIMIT 1
        )
        ORDER BY i.created_at DESC
    """)
    return [dict(r) for r in rows]


async def get_item_history(db: aiosqlite.Connection, item_id: int) -> list[dict]:
    rows = await db.execute_fetchall(
        "SELECT price, price_text, scraped_at FROM price_history WHERE item_id = ? ORDER BY scraped_at ASC",
        (item_id,),
    )
    return [dict(r) for r in rows]


async def get_all_item_ids(db: aiosqlite.Connection) -> list[int]:
    rows = await db.execute_fetchall("SELECT id, url FROM items")
    return [(r["id"], r["url"]) for r in rows]
