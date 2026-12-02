# Movie Explorer

Movie Explorer is a Python command line app that uses historical MovieLens ratings to find movies with overlapping audiences. Pick a movie, explore up to ten related titles, and see how many people gave both titles at least four stars.

## Run locally

Use Python 3.10 or later. From this project folder, run the following command to open the interactive menu.

```sh
python3 -m movie_explorer
```

The app expects the GroupLens archive at `data/ml-1m.zip`. On a fresh checkout, create the `data` folder and save the official ZIP there. Keep it zipped. You can also pass `--data /path/to/ml-1m.zip` before the command name. The app uses only Python's standard library. [MovieLens 1M download and terms](https://grouplens.org/datasets/movielens/1m/)

## Try the three commands

```sh
python3 -m movie_explorer search "Toy Story"
python3 -m movie_explorer recommend 1
python3 -m movie_explorer compare 1 3114
```

Search returns movie IDs, titles, genres, and rating counts. Use an ID from Search to get recommendations or compare a pair. The first match for *Toy Story* is *Toy Story 2*. In MovieLens 1M, 871 users rated both titles at least four stars, giving the pair a Jaccard score of about 0.418.

Recommendations default to a minimum of five shared high-rating viewers and return up to ten movies. Use `recommend 1 --min-shared 3 --limit 5` to explore another setting. When overlap is scarce, the app reports how many candidates qualify.

## Tests and benchmark

```sh
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
python3 -m movie_explorer.benchmark --audit-all
```

The tests use temporary fixtures, so they can run without MovieLens. The benchmark uses the real archive to compare the inverted index with exhaustive search. `--audit-all` adds an exact overlap comparison for every title. See [the project contract and benchmark results](SPEC.md) and [the development AI log](AI_LOG.md).
