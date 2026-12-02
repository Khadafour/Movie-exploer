"""Movie metadata, audience comparisons, and recommendation ranking."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import AbstractSet, Mapping

HIGH_RATING = 4
MIN_SHARED = 5
MAX_RECOMMENDATIONS = 10


@dataclass(frozen=True)
class Movie:
    """A catalog entry keyed by its positive MovieLens ID."""

    movie_id: int
    title: str
    genres: tuple[str, ...]
    rating_count: int


@dataclass(frozen=True)
class Recommendation:
    movie: Movie
    shared_count: int
    similarity: float


@dataclass(frozen=True)
class AudienceComparison:
    first: Movie
    second: Movie
    first_count: int
    second_count: int
    shared_count: int

    @property
    def union_count(self) -> int:
        return self.first_count + self.second_count - self.shared_count

    @property
    def similarity(self) -> float:
        return self.shared_count / self.union_count if self.union_count else 0.0


class Catalog:
    """Store a fixed catalog and its high-rating audience relation.

    The loader supplies exactly one audience set per movie, including movies
    without ratings. Audiences contain distinct user IDs for ratings >= 4.
    The user-to-movies index is the transpose of the movie-to-users mapping.
    """

    def __init__(self, movies: Mapping[int, Movie], audiences: Mapping[int, AbstractSet[int]]):
        if movies.keys() != audiences.keys():
            raise ValueError("Every catalog movie must have an audience set.")
        self._movies = dict(movies)
        self._audiences = {mid: frozenset(users) for mid, users in audiences.items()}
        self._titles = sorted(
            ((movie.title.casefold(), movie) for movie in movies.values()),
            key=lambda item: (item[0], item[1].movie_id),
        )
        user_movies: dict[int, set[int]] = defaultdict(set)
        for movie_id, users in self._audiences.items():
            for user_id in users:
                user_movies[user_id].add(movie_id)
        self._user_movies = dict(user_movies)

    @property
    def movies(self) -> tuple[Movie, ...]:
        return tuple(self._movies.values())

    def get_movie(self, movie_id: int) -> Movie:
        try:
            return self._movies[movie_id]
        except KeyError:
            raise ValueError(f"Unknown movie ID {movie_id}. Use Search to find an ID.") from None

    def search(self, query: str, limit: int = 20) -> list[Movie]:
        query = query.strip().casefold()
        if not query:
            raise ValueError("Enter at least one character of a movie title.")
        if limit < 1:
            raise ValueError("Search limit must be at least 1.")
        matches = []
        for title, movie in self._titles:
            if query in title:
                matches.append(movie)
                if len(matches) == limit:
                    break
        return matches

    def compare(self, first_id: int, second_id: int) -> AudienceComparison:
        first = self.get_movie(first_id)
        second = self.get_movie(second_id)
        first_users = self._audiences[first_id]
        second_users = self._audiences[second_id]
        return AudienceComparison(
            first, second, len(first_users), len(second_users), len(first_users & second_users)
        )

    def shared_counts(self, movie_id: int, *, exhaustive: bool = False) -> dict[int, int]:
        """Return all positive overlap counts, excluding the selected movie."""
        self.get_movie(movie_id)
        audience = self._audiences[movie_id]
        if not audience:
            return {}
        if exhaustive:
            counts = {}
            for other_id, other_audience in self._audiences.items():
                if other_id != movie_id:
                    shared = len(audience & other_audience)
                    if shared:
                        counts[other_id] = shared
            return counts

        counts = Counter()
        for user_id in audience:
            counts.update(self._user_movies[user_id])
        counts.pop(movie_id, None)
        return dict(counts)

    def recommend(self, movie_id: int, *, min_shared: int = MIN_SHARED,
                  limit: int = MAX_RECOMMENDATIONS, exhaustive: bool = False) -> list[Recommendation]:
        """Rank eligible neighbors by Jaccard, support, and ascending movie ID."""
        if min_shared < 1:
            raise ValueError("The minimum shared audience must be at least 1.")
        if not 1 <= limit <= MAX_RECOMMENDATIONS:
            raise ValueError(f"Recommendation limit must be between 1 and {MAX_RECOMMENDATIONS}.")
        overlaps = self.shared_counts(movie_id, exhaustive=exhaustive)
        seed_size = len(self._audiences[movie_id])
        ranked = []
        for other_id, shared in overlaps.items():
            if shared >= min_shared:
                union = seed_size + len(self._audiences[other_id]) - shared
                ranked.append(Recommendation(self._movies[other_id], shared, shared / union))
        ranked.sort(key=lambda row: (-row.similarity, -row.shared_count, row.movie.movie_id))
        return ranked[:limit]
