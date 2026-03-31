from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Iterable

import pandas as pd
import requests

from power_numbers.config import CACHE_DIR, DEFAULT_LOOKBACK_YEARS, POWERBALL_CSV_URL


@dataclass(frozen=True)
class DrawRecord:
    draw_date: datetime
    white_balls: tuple[int, int, int, int, int]
    powerball: int
    multiplier: int | None

    @property
    def doc_id(self) -> str:
        return self.draw_date.strftime("%Y-%m-%d")


def _normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame.columns = [column.strip().lower().replace(" ", "_") for column in frame.columns]
    return frame


def _download_csv(target_path: Path) -> Path:
    response = requests.get(POWERBALL_CSV_URL, timeout=30)
    response.raise_for_status()
    target_path.write_bytes(response.content)
    return target_path


def ensure_dataset(force_refresh: bool = False) -> Path:
    cache_path = CACHE_DIR / "powerball_draws.csv"
    if force_refresh or not cache_path.exists():
        return _download_csv(cache_path)
    return cache_path


def _split_numbers(value: str) -> tuple[tuple[int, int, int, int, int], int]:
    numbers = [int(part) for part in str(value).split()]
    if len(numbers) < 6:
        raise ValueError(f"Expected at least 6 numbers, received {value!r}")
    white_balls = tuple(sorted(numbers[:5]))
    return white_balls, numbers[5]


def _parse_multiplier(value: object) -> int | None:
    if pd.isna(value):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def load_draws(
    lookback_years: int = DEFAULT_LOOKBACK_YEARS,
    force_refresh: bool = False,
) -> list[DrawRecord]:
    csv_path = ensure_dataset(force_refresh=force_refresh)
    frame = pd.read_csv(csv_path)
    frame = _normalize_columns(frame)

    if "draw_date" not in frame.columns or "winning_numbers" not in frame.columns:
        raise ValueError(
            "Unexpected dataset format. Expected draw_date and winning_numbers columns."
        )

    frame["draw_date"] = pd.to_datetime(frame["draw_date"], utc=True, errors="coerce")
    frame = frame.dropna(subset=["draw_date", "winning_numbers"]).copy()

    cutoff = pd.Timestamp.now(tz=UTC) - pd.DateOffset(years=lookback_years)
    frame = frame.loc[frame["draw_date"] >= cutoff].sort_values("draw_date")

    records: list[DrawRecord] = []
    for row in frame.to_dict(orient="records"):
        white_balls, powerball = _split_numbers(row["winning_numbers"])
        records.append(
            DrawRecord(
                draw_date=row["draw_date"].to_pydatetime(),
                white_balls=white_balls,
                powerball=powerball,
                multiplier=_parse_multiplier(row.get("multiplier")),
            )
        )

    return records


def to_frame(records: Iterable[DrawRecord]) -> pd.DataFrame:
    rows = []
    for record in records:
        rows.append(
            {
                "draw_date": record.draw_date.date().isoformat(),
                "white_1": record.white_balls[0],
                "white_2": record.white_balls[1],
                "white_3": record.white_balls[2],
                "white_4": record.white_balls[3],
                "white_5": record.white_balls[4],
                "powerball": record.powerball,
                "multiplier": record.multiplier,
            }
        )
    return pd.DataFrame(rows)
