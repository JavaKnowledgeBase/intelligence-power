from __future__ import annotations

from collections.abc import Iterable
from math import cos, pi, sin

import chromadb

from power_numbers.config import VECTOR_DIR
from power_numbers.data import DrawRecord


COLLECTION_NAME = "powerball_draws"


def _day_of_year_features(record: DrawRecord) -> tuple[float, float]:
    day_index = record.draw_date.timetuple().tm_yday / 366.0
    angle = 2 * pi * day_index
    return sin(angle), cos(angle)


def embed_draw(record: DrawRecord) -> list[float]:
    white_norm = [ball / 69.0 for ball in record.white_balls]
    powerball_norm = record.powerball / 26.0
    avg_white = sum(record.white_balls) / (len(record.white_balls) * 69.0)
    spread = (max(record.white_balls) - min(record.white_balls)) / 68.0
    odd_ratio = sum(ball % 2 for ball in record.white_balls) / len(record.white_balls)
    day_sin, day_cos = _day_of_year_features(record)
    multiplier_norm = (record.multiplier or 0) / 10.0
    return [
        *white_norm,
        powerball_norm,
        avg_white,
        spread,
        odd_ratio,
        day_sin,
        day_cos,
        multiplier_norm,
    ]


def draw_document(record: DrawRecord) -> str:
    white_text = " ".join(str(ball) for ball in record.white_balls)
    return (
        f"Draw date: {record.draw_date.date().isoformat()} | "
        f"White balls: {white_text} | "
        f"Powerball: {record.powerball} | "
        f"Multiplier: {record.multiplier or 'n/a'}"
    )


def get_collection():
    client = chromadb.PersistentClient(path=str(VECTOR_DIR))
    return client.get_or_create_collection(name=COLLECTION_NAME, metadata={"space": "cosine"})


def rebuild_store(records: Iterable[DrawRecord]) -> int:
    collection = get_collection()
    existing_count = collection.count()
    if existing_count:
        ids = collection.get(include=[])["ids"]
        if ids:
            collection.delete(ids=ids)

    record_list = list(records)
    if not record_list:
        return 0

    collection.add(
        ids=[record.doc_id for record in record_list],
        embeddings=[embed_draw(record) for record in record_list],
        documents=[draw_document(record) for record in record_list],
        metadatas=[
            {
                "draw_date": record.draw_date.date().isoformat(),
                "powerball": record.powerball,
                "white_balls": ",".join(str(ball) for ball in record.white_balls),
                "multiplier": record.multiplier,
            }
            for record in record_list
        ],
    )
    return len(record_list)


def similar_draws(query_record: DrawRecord, limit: int = 12) -> list[dict]:
    collection = get_collection()
    result = collection.query(
        query_embeddings=[embed_draw(query_record)],
        n_results=limit,
        include=["metadatas", "distances", "documents"],
    )

    matches = []
    for metadata, distance, document in zip(
        result["metadatas"][0],
        result["distances"][0],
        result["documents"][0],
    ):
        matches.append(
            {
                "metadata": metadata,
                "distance": distance,
                "document": document,
            }
        )
    return matches
