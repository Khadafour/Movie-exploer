# AI development log

## 2026-10-15

- Decision and work retained. The student selected movie recommendations. The outline used sets of high-rating viewers, Jaccard similarity, and a comparison between exhaustive scanning and an inverted index. MovieLens latest-small was the initial candidate.

## 2026-10-27

- Decision and work retained. Compared real overlap in latest-small and 1M, chose 1M for the first version, and compared overlap thresholds 3, 5, and 10. Retained 5 as a practical starting threshold. Testing showed that collecting candidates and recomputing intersections was slower for some popular queries. The revised algorithm accumulates intersection counts directly while visiting the index.
- Evaluation. The feasibility work checked full-dataset overlap, coverage, and timings. A separate exploratory per-user chronological holdout compared Jaccard with a popularity baseline. The scripts and results are in the `feasibility` folder next to this project.

## 2026-12-01

- Request. Revalidate the design, then generate a first project version after confirmation.
- Decision and work retained. Reran the feasibility checks on the official archive. Adapted the validated loader, set comparison, and counting index into a catalog module. Added an English command line menu and three direct commands. The implementation separates user interactions, the data loader, and a repeatable benchmark.
- Verification. Exercised the app with the official dataset and synthetic test fixtures, reran the full-catalog agreement audit, and recorded coverage and local timings in `SPEC.md`. The shared audience count and Jaccard score are shown together to make results easier to interpret.

## 2026-12-04

- Request. Audit the final deliverables, add a reproducible MovieLens 1M download step, and verify the project in a clean copy.
- What was kept or changed. The existing ranking algorithm, CLI, and dataset loader were kept. The README now includes the full setup sequence, and a standard-library command fetches and checks the original archive rather than redistributing it in Git.
- Verification. In a fresh clone of GitHub commit 9b75bca with these changes applied, installed the test dependencies, downloaded the official archive, reverified it on a second run, passed 12 pytest tests, and ran the interactive menu and all three commands. The system curl fallback handled a local certificate-store mismatch while keeping HTTPS certificate verification enabled.
