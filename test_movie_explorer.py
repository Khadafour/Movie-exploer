"""Contract tests using a small MovieLens ZIP and known audience sets."""

from zipfile import ZipFile

import pytest

from movie_explorer.__main__ import main
from movie_explorer.catalog import Catalog, Movie
from movie_explorer.dataset import DatasetError, load_catalog


MOVIES = "1::Adventure (1995)::Action\n2::Adventure Again (1999)::Action|Comedy\n3::Café (1998)::Drama\n4::Unrated (1998)::Drama\n"


def write_archive(path, movies, ratings):
    with ZipFile(path, "w") as zip_file:
        zip_file.writestr("ml-1m/movies.dat", movies.encode("latin-1"))
        zip_file.writestr("ml-1m/ratings.dat", ratings.encode("ascii"))
    return path


@pytest.fixture
def movie_zip(tmp_path):
    rows = []
    for user in range(1, 6):
        rows.extend([f"{user}::1::4::1", f"{user}::2::5::1"])
    # User 5 also rated movie 3, but only the first four users rated it highly.
    rows.extend(f"{user}::3::{5 if user < 5 else 3}::1" for user in range(1, 6))
    rows.append("6::2::4::1")
    return write_archive(tmp_path / "movies.zip", MOVIES, "\n".join(rows))


def test_real_file_format_and_inclusive_rating_cutoff(movie_zip):
    catalog = load_catalog(movie_zip)
    assert catalog.get_movie(2).genres == ("Action", "Comedy")
    assert catalog.search("  CAFÉ  ")[0].movie_id == 3
    assert catalog.get_movie(3).rating_count == 5
    first, second = catalog.compare(1, 3), catalog.compare(3, 1)
    assert first.first_count == 5
    assert first.second_count == 4
    assert first.shared_count == second.shared_count == 4
    assert first.union_count == 5
    assert first.similarity == second.similarity == pytest.approx(4 / 5)


def test_search_collation_and_limit(movie_zip):
    catalog = load_catalog(movie_zip)
    assert {movie.movie_id for movie in catalog.search("adventure")} == {1, 2}
    # Full folded titles sort lexically. The result is stable when limited.
    assert [movie.movie_id for movie in catalog.search("ADVENTURE", limit=1)] == [1]
    assert catalog.search("unknown title") == []


def test_default_recommendation_has_correct_score_and_support(movie_zip):
    catalog = load_catalog(movie_zip)
    rows = catalog.recommend(1)
    assert [row.movie.movie_id for row in rows] == [2]
    assert rows[0].shared_count == 5
    assert rows[0].similarity == pytest.approx(5 / 6)
    assert [row.movie.movie_id for row in catalog.recommend(1, min_shared=4)] == [2, 3]


def test_low_support_and_zero_union(movie_zip):
    catalog = load_catalog(movie_zip)
    assert catalog.recommend(3) == []
    assert catalog.recommend(4) == []
    empty = catalog.compare(4, 4)
    assert (empty.shared_count, empty.union_count, empty.similarity) == (0, 0, 0.0)


def test_hard_limit_and_unknown_movies_are_rejected(movie_zip):
    catalog = load_catalog(movie_zip)
    with pytest.raises(ValueError, match="Unknown movie ID 999"):
        catalog.recommend(999)
    with pytest.raises(ValueError, match="between 1 and 10"):
        catalog.recommend(1, limit=11)
    with pytest.raises(ValueError, match="at least 1"):
        catalog.recommend(1, min_shared=0)


def test_exact_overlap_and_tie_break_both_algorithms():
    audiences = {10: {1, 2, 3, 4, 5, 6}, 8: {1, 2, 3, 7, 8, 9},
                 9: {1, 2}, 7: {1, 2}, 1: {12}}
    movies = {mid: Movie(mid, str(mid), ("Drama",), len(users)) for mid, users in audiences.items()}
    catalog = Catalog(movies, audiences)
    for exhaustive in (False, True):
        assert catalog.shared_counts(10, exhaustive=exhaustive) == {8: 3, 9: 2, 7: 2}
        rows = catalog.recommend(10, min_shared=2, limit=3, exhaustive=exhaustive)
        assert [row.movie.movie_id for row in rows] == [8, 7, 9]
        assert [row.similarity for row in rows] == pytest.approx([1 / 3] * 3)
        assert catalog.recommend(10, min_shared=2, limit=2, exhaustive=exhaustive) == rows[:2]


@pytest.mark.parametrize(("ratings", "message"), [
    ("1::999::5::1", "unknown movie ID"),
    ("1::1::6::1", "invalid user, rating, or timestamp"),
    ("1::1::5::1\n1::1::4::2", "duplicate user/movie rating"),
])
def test_reject_invalid_zip_records(tmp_path, ratings, message):
    path = write_archive(tmp_path / "invalid.zip", MOVIES, ratings)
    with pytest.raises(DatasetError, match=message):
        load_catalog(path)


def test_cli_commands_surface_ids_and_overlap(movie_zip, capsys):
    prefix = ["--data", str(movie_zip)]
    assert main(prefix + ["search", "Again"]) == 0
    assert "2 | Adventure Again (1999)" in capsys.readouterr().out
    assert main(prefix + ["recommend", "1"]) == 0
    output = capsys.readouterr().out
    assert "2 | Adventure Again (1999) | 0.833 | 5" in output
    assert "Found 1 of 10 requested" in output
    assert main(prefix + ["compare", "1", "2"]) == 0
    output = capsys.readouterr().out
    assert "Shared high-rating viewers: 5" in output
    assert "Jaccard similarity: 0.833" in output


def test_menu_recovers_then_quits(movie_zip, capsys, monkeypatch):
    inputs = iter(["2", "not-an-id", "1", "Adventure", "2", "4", "4"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(inputs))
    assert main(["--data", str(movie_zip)]) == 0
    output = capsys.readouterr()
    assert "Enter a whole-number movie ID" in output.err
    assert "2 | Adventure Again (1999)" in output.out
    assert "Insufficient overlap" in output.out


def test_cli_missing_dataset_reports_recovery(tmp_path, capsys):
    assert main(["--data", str(tmp_path / "missing.zip"), "search", "Adventure"]) == 1
    error = capsys.readouterr().err
    assert "Dataset not found" in error
    assert "grouplens.org" in error
