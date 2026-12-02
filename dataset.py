"""Load an official MovieLens 1M ZIP into a catalog."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Iterable
from zipfile import BadZipFile, ZipFile

from .catalog import Catalog, HIGH_RATING, Movie

DEFAULT_DATA = Path(__file__).resolve().parents[1] / "data" / "ml-1m.zip"
SOURCE_URL = "https://grouplens.org/datasets/movielens/1m/"


class DatasetError(ValueError):
    """The ZIP is unavailable or its movie and rating records are invalid."""


def load_catalog(path: Path) -> Catalog:
    """Read `movies.dat` and `ratings.dat` directly from the GroupLens ZIP."""
    try:
        with ZipFile(path) as archive:
            with io.TextIOWrapper(archive.open("ml-1m/movies.dat"), encoding="latin-1") as rows:
                metadata = _read_movies(rows)
            with io.TextIOWrapper(archive.open("ml-1m/ratings.dat"), encoding="ascii") as rows:
                counts, audiences = _read_ratings(rows, metadata)
    except FileNotFoundError as exc:
        raise DatasetError(f"Dataset not found at {path}. Download MovieLens 1M from {SOURCE_URL}") from exc
    except KeyError as exc:
        raise DatasetError(f"{path} must contain ml-1m/movies.dat and ml-1m/ratings.dat.") from exc
    except (OSError, BadZipFile, UnicodeError, RuntimeError) as exc:
        raise DatasetError(f"Could not read the MovieLens 1M ZIP at {path}: {exc}") from exc

    movies = {
        mid: Movie(mid, title, genres, counts[mid])
        for mid, (title, genres) in metadata.items()
    }
    return Catalog(movies, audiences)


def _read_movies(rows: Iterable[str]) -> dict[int, tuple[str, tuple[str, ...]]]:
    movies: dict[int, tuple[str, tuple[str, ...]]] = {}
    for line_number, line in enumerate(rows, 1):
        try:
            raw_id, title, raw_genres = line.rstrip("\r\n").split("::")
            movie_id = int(raw_id)
        except ValueError as exc:
            raise DatasetError(f"movies.dat line {line_number}: invalid movie record.") from exc
        genres = tuple(raw_genres.split("|"))
        if movie_id < 1 or not title.strip() or any(not genre.strip() for genre in genres):
            raise DatasetError(f"movies.dat line {line_number}: invalid movie record.")
        if movie_id in movies:
            raise DatasetError(f"movies.dat line {line_number}: duplicate movie ID {movie_id}.")
        movies[movie_id] = (title, genres)
    if not movies:
        raise DatasetError("movies.dat is empty.")
    return movies


def _read_ratings(rows: Iterable[str], movie_ids: Iterable[int]) -> tuple[dict[int, int], dict[int, set[int]]]:
    counts = dict.fromkeys(movie_ids, 0)
    audiences: dict[int, set[int]] = {movie_id: set() for movie_id in counts}
    seen: set[tuple[int, int]] = set()
    for line_number, line in enumerate(rows, 1):
        try:
            user_id, movie_id, rating, timestamp = map(int, line.rstrip("\r\n").split("::"))
        except ValueError as exc:
            raise DatasetError(f"ratings.dat line {line_number}: invalid rating record.") from exc
        if movie_id not in counts:
            raise DatasetError(f"ratings.dat line {line_number}: unknown movie ID {movie_id}.")
        if user_id < 1 or not 1 <= rating <= 5 or timestamp < 0:
            raise DatasetError(f"ratings.dat line {line_number}: invalid user, rating, or timestamp.")
        pair = (user_id, movie_id)
        if pair in seen:
            raise DatasetError(f"ratings.dat line {line_number}: duplicate user/movie rating.")
        seen.add(pair)
        counts[movie_id] += 1
        if rating >= HIGH_RATING:
            audiences[movie_id].add(user_id)
    return counts, audiences
