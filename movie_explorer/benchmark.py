"""Compare the production index against the exhaustive reference locally."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import random
import statistics
import time

from .catalog import Catalog, MIN_SHARED, MAX_RECOMMENDATIONS
from .dataset import DEFAULT_DATA, load_catalog


def audit_catalog(catalog: Catalog) -> dict:
    groups = {"all_titles": [0, 0], "at_least_20_ratings": [0, 0]}
    for movie in catalog.movies:
        counts = catalog.shared_counts(movie.movie_id)
        if counts != catalog.shared_counts(movie.movie_id, exhaustive=True):
            raise RuntimeError(f"Incorrect overlap counts for movie {movie.movie_id}.")
        covered = sum(count >= MIN_SHARED for count in counts.values()) >= 5
        groups["all_titles"][0] += 1
        groups["all_titles"][1] += covered
        if movie.rating_count >= 20:
            groups["at_least_20_ratings"][0] += 1
            groups["at_least_20_ratings"][1] += covered
    return {
        name: {"movies_checked": total, "movies_with_at_least_5_candidates": covered,
               "top_5_coverage_percent": round(100 * covered / total, 2) if total else None}
        for name, (total, covered) in groups.items()
    }


def benchmark(catalog: Catalog) -> dict:
    rng = random.Random(507)
    groups = {"1-19 ratings": [], "20-99 ratings": [], "100+ ratings": []}
    for movie in catalog.movies:
        count = movie.rating_count
        if 1 <= count < 20:
            groups["1-19 ratings"].append(movie.movie_id)
        elif 20 <= count < 100:
            groups["20-99 ratings"].append(movie.movie_id)
        elif count >= 100:
            groups["100+ ratings"].append(movie.movie_id)

    results = {}
    for group, pool in groups.items():
        sample = rng.sample(pool, min(30, len(pool)))
        if not sample:
            continue
        durations: dict[bool, list[float]] = {False: [], True: []}
        for movie_id in sample:
            expected = catalog.recommend(movie_id, exhaustive=True)
            if catalog.recommend(movie_id) != expected:
                raise RuntimeError(f"Different rankings for movie {movie_id}.")
            for _ in range(5):
                order = [False, True]
                rng.shuffle(order)
                for exhaustive in order:
                    started = time.perf_counter_ns()
                    catalog.recommend(movie_id, exhaustive=exhaustive)
                    durations[exhaustive].append((time.perf_counter_ns() - started) / 1e6)
        results[group] = {
            "queries": len(sample), "runs_per_query": 5,
            "inverted_index_median_ms": round(statistics.median(durations[False]), 3),
            "exhaustive_scan_median_ms": round(statistics.median(durations[True]), 3),
        }
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, metavar="ZIP")
    parser.add_argument("--audit-all", action="store_true",
                        help="also verify exact overlap counts for every catalog movie and measure coverage")
    args = parser.parse_args()
    start = time.perf_counter()
    try:
        catalog = load_catalog(args.data)
    except ValueError as exc:
        parser.exit(1, f"Error: {exc}\n")
    result = {
        "python": platform.python_version(), "platform": platform.platform(),
        "catalog_titles": len(catalog.movies), "min_shared": MIN_SHARED,
        "top_k": MAX_RECOMMENDATIONS, "load_and_build_seconds": round(time.perf_counter() - start, 3),
        "query_timings": benchmark(catalog),
    }
    if args.audit_all:
        result["exact_overlap_audit"] = audit_catalog(catalog)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
