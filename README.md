# Movie Explorer

Movie Explorer is a Python command line app that uses historical MovieLens ratings to find movies with overlapping audiences. Pick a movie, explore up to ten related titles, and see how many people gave both titles at least four stars.

## Set up and run

Use Python 3.10 or later. From a fresh clone, run these commands from the
repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m movie_explorer.download_data
python -m pytest -q
python -m movie_explorer
```

On Windows PowerShell, activate the environment with
`.venv\Scripts\Activate.ps1` instead of the `source` command.

Review the [GroupLens dataset and license](https://grouplens.org/datasets/movielens/1m/)
before downloading. The download command saves the official ZIP at
`data/ml-1m.zip` and verifies that the required entries can be read. On a
network error, download it from GroupLens and place it at that path without
unzipping it. You can also pass `--data /path/to/ml-1m.zip` before the command
name. The ZIP is not redistributed in the repository. The CLI and downloader
need no third-party Python packages. If Python cannot
verify the HTTPS certificate, the downloader can use the operating system's
`curl` when available, without disabling certificate checks. pytest is a
development dependency.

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
