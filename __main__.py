"""Command line entry point for Movie Explorer."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .catalog import Catalog, HIGH_RATING, MAX_RECOMMENDATIONS, MIN_SHARED
from .dataset import DEFAULT_DATA, load_catalog


def _show_search(catalog: Catalog, title: str, limit: int = 20) -> None:
    movies = catalog.search(title, limit)
    if not movies:
        print(f'No movie titles match "{title.strip()}".')
        return
    print("ID | Title | Genres | Ratings")
    for movie in movies:
        print(f"{movie.movie_id} | {movie.title} | {', '.join(movie.genres)} | {movie.rating_count:,}")


def _show_recommendations(catalog: Catalog, movie_id: int, min_shared: int = MIN_SHARED,
                          limit: int = MAX_RECOMMENDATIONS) -> None:
    movie = catalog.get_movie(movie_id)
    results = catalog.recommend(movie_id, min_shared=min_shared, limit=limit)
    print(f"Similar to {movie.title} [ID {movie_id}]")
    if not results:
        print(f"Insufficient overlap: no other movie shares at least {min_shared} high-rating viewers.")
        return
    print("ID | Title | Jaccard | Shared viewers who rated both movies >= 4")
    for row in results:
        print(f"{row.movie.movie_id} | {row.movie.title} | {row.similarity:.3f} | {row.shared_count:,}")
    if len(results) < limit:
        print(f"Found {len(results)} of {limit} requested with at least {min_shared} shared high-rating viewers.")


def _show_comparison(catalog: Catalog, first_id: int, second_id: int) -> None:
    pair = catalog.compare(first_id, second_id)
    print(f"Viewers who rated each movie {HIGH_RATING} or higher")
    print(f"{pair.first.title} [ID {first_id}]: {pair.first_count:,}")
    print(f"{pair.second.title} [ID {second_id}]: {pair.second_count:,}")
    print(f"Shared high-rating viewers: {pair.shared_count:,}")
    print(f"Distinct high-rating viewers across both: {pair.union_count:,}")
    print(f"Jaccard similarity: {pair.similarity:.3f}")


def _ask_movie_id(prompt: str) -> int:
    try:
        return int(input(prompt).strip())
    except ValueError:
        raise ValueError("Enter a whole-number movie ID. Use Search to find an ID.") from None


def _session(catalog: Catalog) -> None:
    print(f"Movie Explorer | {len(catalog.movies):,} MovieLens titles")
    while True:
        print("\n1. Search by title\n2. Find similar movies\n3. Compare two movies\n4. Quit")
        try:
            choice = input("Choose an option: ").strip().casefold()
            if choice in {"4", "q", "quit"}:
                return
            if choice == "1":
                _show_search(catalog, input("Enter part of a title: "))
            elif choice == "2":
                _show_recommendations(catalog, _ask_movie_id("Movie ID: "))
            elif choice == "3":
                first = _ask_movie_id("First movie ID: ")
                second = _ask_movie_id("Second movie ID: ")
                _show_comparison(catalog, first, second)
            else:
                print("Choose 1, 2, 3, or 4.")
        except ValueError as exc:
            print(exc, file=sys.stderr)
        except (EOFError, KeyboardInterrupt):
            print()
            return


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m movie_explorer",
                                     description="Explore movies by shared MovieLens audiences.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, metavar="ZIP",
                        help="path to the official MovieLens 1M ZIP (default: data/ml-1m.zip)")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("menu", help="open the interactive menu (default)")
    search = commands.add_parser("search", help="find movies by part of their title")
    search.add_argument("title")
    search.add_argument("--limit", type=int, default=20)
    recommend = commands.add_parser("recommend", help="rank films with overlapping high-rating audiences")
    recommend.add_argument("movie_id", type=int)
    recommend.add_argument("--min-shared", type=int, default=MIN_SHARED)
    recommend.add_argument("--limit", type=int, default=MAX_RECOMMENDATIONS)
    compare = commands.add_parser("compare", help="show audience overlap for two movie IDs")
    compare.add_argument("first_id", type=int)
    compare.add_argument("second_id", type=int)
    args = parser.parse_args(argv)
    try:
        catalog = load_catalog(args.data)
        if args.command == "search":
            _show_search(catalog, args.title, args.limit)
        elif args.command == "recommend":
            _show_recommendations(catalog, args.movie_id, args.min_shared, args.limit)
        elif args.command == "compare":
            _show_comparison(catalog, args.first_id, args.second_id)
        else:
            _session(catalog)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
