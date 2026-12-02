# Movie Explorer specification

## Purpose and interface

Movie Explorer finds movies with overlapping high-rating audiences in MovieLens 1M. The program takes a local MovieLens 1M ZIP and exposes three interactions through a command line menu or individual commands.

| Operation | Input | Output |
|---|---|---|
| Search | A nonblank title substring. Individual commands accept a positive result limit, default 20. | Up to that many movies with IDs, titles, genres, and rating counts. Search strips surrounding whitespace, matches case-insensitively with Unicode casefolding, and sorts by casefolded title then movie ID. Accents remain part of the match. |
| Recommend | A movie ID, a positive minimum overlap (default 5), and a result limit from 1 to 10 (default 10). | Up to the requested number of other movies. Each result includes its title, ID, Jaccard score, and exact shared high-rating viewer count. Ranking uses descending unrounded Jaccard, descending shared count, then ascending movie ID. Lists may be short or empty when evidence is scarce. |
| Compare | Two movie IDs. | Both individual audience sizes, the shared and distinct audience sizes, and the Jaccard score. This comparison applies to any known pair, including two copies of the same ID. It has no minimum overlap requirement. |

Here, an audience is the set of distinct users who gave a movie a rating of 4 or 5. For audiences A and B, Jaccard is `|A ∩ B| / |A ∪ B|`. The displayed score is rounded to three decimal places. When the union is empty, the comparison displays `0.000`. Recommendations exclude the selected title and always require positive overlap. A title without ratings remains searchable.

An unknown movie ID or invalid argument gives an error. Single commands exit with an error status when the data cannot load or the query is invalid. The interactive menu reports an invalid query and accepts another choice. A successful query with no results has exit status 0. The app uses historical ratings to describe audience similarity. Its quality evaluation concerns held-out ratings under a specified offline protocol.

## Data contract

Source is the publicly downloadable MovieLens 1M ZIP. The loader reads the following two entries directly. Use the GroupLens terms when sharing the project, and distribute instructions for obtaining the archive. [GroupLens MovieLens 1M](https://grouplens.org/datasets/movielens/1m/)

| Entry | Encoding and fields | Treatment |
|---|---|---|
| `ml-1m/movies.dat` | Latin-1. Three `::`-separated fields for movie ID, title, and genres. Genres use `\|`. | Preserve display titles, split genres, and key records by a unique positive movie ID. Empty titles, empty genres, duplicate IDs, and malformed rows cause an error. |
| `ml-1m/ratings.dat` | ASCII. Four `::`-separated integers for user ID, movie ID, rating, and timestamp. | Validate positive user IDs, known movie IDs, ratings from 1 through 5, and nonnegative timestamps. Reject duplicate user/movie pairs and malformed rows. Count every accepted rating. Add users to the audience only for ratings of at least 4. Timestamps do not influence ranking. |

`movies.dat` must contain at least one record. The catalog retains movies without rating rows. The application reads no demographic fields. `Movie` records are immutable. The `Catalog` preserves one audience per movie, with the index mapping each high-rating user to exactly the movies in whose audiences they appear.

## Algorithm decision

The production query looks up the seed movie's high-rating viewers. For each viewer, it visits the list of movies that viewer rated highly and increments each movie's count. Each high-rating viewer contributes exactly one increment to each movie they liked. The resulting count is the set intersection size, so audience sizes and counts are enough to compute the union and score. The baseline instead intersects the seed audience with each movie's audience. Both implementations use the same filtering and ranking.

Let `M` be the number of catalog movies, `U` the number of high-rating users, `H` the number of high rating records, and `A` the seed audience. Let `D(u)` be the number of films highly rated by a user, `C` the number of positive-overlap candidates, and `F` the number that qualify after filtering. Costs assume expected constant time dictionary and set lookup.

| Operation | Expected time |
|---|---|
| Ingest data and build the catalog and index | `O(R + H + M log M)` for `R` rating records and bounded title lengths. Sorting folded titles gives the `M log M` term. Building the inverted index from existing audience sets costs `O(H)`. |
| Search by title | At most `M` substring checks against pre-folded titles, stopping at the result limit. |
| Compare a pair | `O(min(|A|, |B|))` for the set intersection. |
| Recommend with the index | `O(Σ D(u) + C + F log F)` summed over viewers `u` in `A`. |
| Recommend with exhaustive scanning | `O(M + Σ min(|A|, |B|) + C + F log F)` summed over the other movie audiences `B`. An empty seed returns immediately in both methods. |

The reverse index uses `O(U + H)` extra space. Its advantage depends on how many movies the seed audience rated highly. The benchmark includes candidate generation, scoring, sorting, and returning the list. It excludes the one-time cost of loading the data and constructing the catalog.

**Falsification line.** For any known seed movie, if the ordered recommendations differ from those obtained by intersecting the seed audience with every other audience and applying the stated threshold and ranking, the recommendation contract is broken.

## Initial evidence

The MovieLens 1M run on December 1, 2026 verified all 3,883 movies against exhaustive overlap counts. All counts agreed. At minimum overlap 5, 3,048 catalog titles (78.50%) had at least five eligible neighbors. Among the 3,043 seed movies with at least 20 ratings, 2,927 (96.19%) met that target. Those groups restrict the seed movies only. Candidates can come from the entire catalog.

The benchmark sampled 30 seed movies per rating-count band with a fixed seed, ran each method five times per movie, and verified identical Top-10 lists before timing. These medians came from one local Python 3.12 run and will vary by machine.

| Seed rating count | Inverted index | Exhaustive scan |
|---|---:|---:|
| 1–19 | 0.017 ms | 0.208 ms |
| 20–99 | 0.263 ms | 1.011 ms |
| 100 or more | 1.778 ms | 5.258 ms |

Reproduce the evidence with `python3 -m movie_explorer.benchmark --audit-all`. The test suite also uses known audience sets and checks threshold boundaries, deterministic ties, data validity, and all three user interactions.
