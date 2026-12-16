"""Initialise the MongoDB part of ClubStage (collection `concert_reviews`).

Run directly (`python -m nosql.seed_mongo`) or through `python init_db.py`.
The script drops the collection first, so it can be re-run at any time.
"""
import json
from datetime import datetime
from pathlib import Path

from pymongo import ASCENDING, DESCENDING, MongoClient

import config

DATA_FILE = Path(__file__).with_name("concert_reviews.json")


def load_reviews():
    with open(DATA_FILE, encoding="utf-8") as f:
        reviews = json.load(f)
    for r in reviews:
        r["created_at"] = datetime.fromisoformat(r["created_at"])
    return reviews


def seed(db=None):
    if db is None:
        db = MongoClient(config.MONGO_URI)[config.MONGO_DB]
    col = db["concert_reviews"]
    col.drop()
    result = col.insert_many(load_reviews())
    col.create_index([("concert_id", ASCENDING)])
    col.create_index([("tags", ASCENDING)])
    col.create_index([("created_at", DESCENDING)])
    return len(result.inserted_ids)


if __name__ == "__main__":
    print(f"Inserted {seed()} documents into concert_reviews.")
