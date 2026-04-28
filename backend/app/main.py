import logging
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import aiosqlite

from app.db import get_db, init_db, insert_item, insert_price, get_all_items, get_item_history, get_all_item_ids
from app.scraper import scrape_product

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Price Tracker API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB = Annotated[aiosqlite.Connection, Depends(get_db)]


class AddItemRequest(BaseModel):
    url: str


@app.post("/items")
async def add_item(body: AddItemRequest, db: DB):
    result = await scrape_product(body.url)
    if result.error:
        raise HTTPException(status_code=422, detail=result.error)
    item_id = await insert_item(db, body.url, result.title, result.image_url)
    await insert_price(db, item_id, result.price, result.price_text)
    return {
        "id": item_id,
        "url": body.url,
        "title": result.title,
        "image_url": result.image_url,
        "price": result.price,
        "price_text": result.price_text,
    }


@app.get("/items")
async def list_items(db: DB):
    return await get_all_items(db)


@app.get("/items/{item_id}/history")
async def item_history(item_id: int, db: DB):
    history = await get_item_history(db, item_id)
    if not history:
        raise HTTPException(status_code=404, detail="Item not found or no history")
    return history


@app.post("/items/{item_id}/refresh")
async def refresh_item(item_id: int, db: DB):
    rows = await db.execute_fetchall("SELECT url FROM items WHERE id = ?", (item_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Item not found")
    url = rows[0]["url"]
    result = await scrape_product(url)
    if result.error:
        raise HTTPException(status_code=422, detail=result.error)
    await insert_price(db, item_id, result.price, result.price_text)
    return {"id": item_id, "price": result.price, "price_text": result.price_text}


@app.post("/refresh-all")
async def refresh_all(db: DB):
    items = await get_all_item_ids(db)
    results = []
    for item_id, url in items:
        result = await scrape_product(url)
        if not result.error:
            await insert_price(db, item_id, result.price, result.price_text)
            results.append({"id": item_id, "price": result.price})
        else:
            results.append({"id": item_id, "error": result.error})
    return results
