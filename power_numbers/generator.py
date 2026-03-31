from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
import random

from power_numbers.config import DEFAULT_LINE_COUNT
from power_numbers.data import DrawRecord
from power_numbers.vector_store import similar_draws


@dataclass(frozen=True)
class SuggestedLine:
    white_balls: tuple[int, int, int, int, int]
    powerball: int
    confidence_note: str


def _reference_record(records: list[DrawRecord]) -> DrawRecord:
    recent = records[-12:] if len(records) >= 12 else records
    white_pool = [ball for draw in recent for ball in draw.white_balls]
    power_pool = [draw.powerball for draw in recent]

    white_counter = Counter(white_pool)
    power_counter = Counter(power_pool)

    top_whites = tuple(sorted(number for number, _ in white_counter.most_common(5)))
    top_powerball = power_counter.most_common(1)[0][0]
    return DrawRecord(
        draw_date=datetime.now(UTC),
        white_balls=top_whites,
        powerball=top_powerball,
        multiplier=None,
    )


def _weighted_pick(
    population: list[int],
    weights: list[float],
    count: int,
    rng: random.Random,
) -> list[int]:
    chosen: list[int] = []
    available = population.copy()
    weight_pool = weights.copy()
    for _ in range(min(count, len(available))):
        pick = rng.choices(available, weights=weight_pool, k=1)[0]
        index = available.index(pick)
        chosen.append(pick)
        del available[index]
        del weight_pool[index]
    return chosen


def generate_lines(
    records: list[DrawRecord],
    line_count: int = DEFAULT_LINE_COUNT,
    seed: int | None = None,
) -> tuple[list[SuggestedLine], list[dict]]:
    if len(records) < 20:
        raise ValueError("At least 20 draws are needed before generating suggestions.")

    rng = random.Random(seed)
    query = _reference_record(records)
    neighbors = similar_draws(query, limit=18)

    white_counter: Counter[int] = Counter()
    power_counter: Counter[int] = Counter()
    for index, match in enumerate(neighbors, start=1):
        weight = max(0.05, 1.15 - float(match["distance"]))
        balls = [int(part) for part in str(match["metadata"]["white_balls"]).split(",")]
        white_counter.update({ball: weight for ball in balls})
        power_counter.update({int(match["metadata"]["powerball"]): weight + (1 / index)})

    recent_records = records[-18:]
    for draw in recent_records:
        white_counter.update({ball: 0.35 for ball in draw.white_balls})
        power_counter.update({draw.powerball: 0.25})

    population = list(range(1, 70))
    white_weights = [white_counter[number] + 0.08 for number in population]
    power_population = list(range(1, 27))
    power_weights = [power_counter[number] + 0.1 for number in power_population]

    suggestions: list[SuggestedLine] = []
    seen: set[tuple[tuple[int, int, int, int, int], int]] = set()

    attempts = 0
    while len(suggestions) < line_count and attempts < line_count * 20:
        attempts += 1
        white_balls = tuple(sorted(_weighted_pick(population, white_weights, 5, rng)))
        powerball = rng.choices(power_population, weights=power_weights, k=1)[0]
        key = (white_balls, powerball)
        if key in seen:
            continue

        overlap = len(set(white_balls) & set(query.white_balls))
        confidence_note = (
            "near historical cluster"
            if overlap >= 2
            else "blended historical/random mix"
        )
        suggestions.append(
            SuggestedLine(
                white_balls=white_balls,
                powerball=powerball,
                confidence_note=confidence_note,
            )
        )
        seen.add(key)

    return suggestions, neighbors
