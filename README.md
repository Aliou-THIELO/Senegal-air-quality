# senegal-air-quality

[![CI](https://github.com/Aliou-THIELO/Senegal-air-quality/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Aliou-THIELO/Senegal-air-quality/actions/workflows/ci.yml)

> *Résumé : collecte, contrôle qualité et prévision (1, 3 et 6 h) du PM2.5 à partir de
> 7 capteurs bas coût OpenAQ au Sénégal. La collecte est terminée (v0.1) : elle est
> validée, testée et peut être relancée sans créer de doublon. La prévision est la
> prochaine étape.*

Collection, quality control and short-term forecasting (1 h, 3 h, 6 h) of PM2.5 from
low-cost OpenAQ stations in Senegal.

**Status:** ingestion and quality control are done (v0.1). Forecasting comes next.

## What works today

```mermaid
flowchart LR
    A[OpenAQ API] --> B[Client: pages, retries]
    B --> C{Schema validation}
    C -->|valid| D[(measures.parquet)]
    C -->|invalid + reason| E[(rejects.parquet)]
    D --> F[Quality rules and report]
```

- **Safe reruns:** one row per station and hour. Running twice creates no duplicate.
- **Incremental:** each station restarts 48 hours before its last stored hour, to catch
  values published late.
- **Nothing is dropped silently:** invalid rows are stored with the reason.
- **Raw values are never modified:** cleaned and filled values are in separate columns.
- **Silent sensors are reported:** a `STALE` line is printed after 24 hours without a
  valid measure.

## Run it

You need Docker and an [OpenAQ API key](https://docs.openaq.org/using-the-api/api-key).

```bash
cp .env.example .env      # then put your key in .env
docker compose run --rm ingest
```

Data is written to `data/`, which is git-ignored. Exit code: 0 success, 1 at least one
station failed, 2 missing API key.

## Results of the first real run

History from November 2025 to 23 December 2026, 7 stations:

- 63,942 rows received, 63,427 valid, 515 rejected (all null values)
- No duplicate, and the same number of rows after an immediate second run

Quality report on the stored data (last hour: 2026-12-23 13:00 UTC):

| Station | Hours | Measured | Exact zeros | Above 500 | Filled | Usable |
|---|---:|---:|---:|---:|---:|---:|
| Hôpital de la paix de Ziguinchor | 9,793 | 9,580 | 8 | 6 | 39 | 98.1 % |
| Thiès, Lycée Malick sy | 8,932 | 8,766 | 280 | 0 | 150 | 96.7 % |
| Lycée Ahoune Sane de Bignona | 8,428 | 8,278 | 463 | 2 | 240 | 95.6 % |
| Université Amadou Mahtar Mbow (UAM) | 9,577 | 9,040 | 51 | 28 | 61 | 94.2 % |
| Hôpital Youssou Mbarguane de Rufisque | 8,931 | 8,889 | 717 | 0 | 47 | 92.0 % |
| Cem Boucotte Sud de Ziguinchor | 9,793 | 9,342 | 638 | 4 | 71 | 89.6 % |
| Lycée Djignabo de Ziguinchor | 9,793 | 9,537 | 2,540 | 0 | 31 | 71.8 % |

*Hours* counts from the first to the last valid measure of each station. *Usable* is the
share of these hours with a value after cleaning and filling.

What the data shows:

- **Lycée Djignabo** returned only exact zeros in June and July 2026, while Hôpital de la
  paix, less than 1 km away, had one zero over the same two months. This points to a
  sensor fault.
- **Bignona** has sent no PM2.5 since 27 October 2026, although its other sensors still
  report. Its usable share stops at that date.

## Quality rules

- Values above 500 µg/m³ are masked.
- Exact zeros are treated as missing (suspected sensor faults).
- Gaps of at most 3 hours are filled from past values only, never by interpolation, so
  that no future information leaks into the forecast.

## Development

```bash
python -m venv .venv
source .venv/Scripts/activate   # Git Bash on Windows
python -m pip install -e ".[dev]"
python -m ruff check .
python -m pytest -q
```

CI runs ruff and the tests on every push and pull request. The tests use a fake API: they
need neither network nor key.

## Limits

- Low-cost sensors, not validated against reference instruments.
- Outside Lycée Djignabo, exact zeros are concentrated in July and August. Some may be
  real low values of the rainy season, so masking them could bias this period upward. Not
  checked yet.
- 4 of the 7 stations are in the south (3 in Ziguinchor within 1.5 km of each other).
  Central Dakar is not covered.
- About one year of data: one dry season and one rainy season.
- The ingestion is started by hand: daily scheduling is not in place yet.

## Roadmap

- [x] Milestone 0: repository, tooling, CI
- [x] Milestone 1: validated, rerunnable ingestion and quality report (`v0.1`)
- [ ] Minimal end-to-end version: scikit-learn model against baselines, simple API (FastAPI)
- [ ] Daily scheduling, orchestration and transformations (Airflow, dbt)
- [ ] Model tracking and monitoring (MLflow, drift detection)
- [ ] BI dashboard (Power BI)
- [ ] AWS deployment (scheduled run, S3)

The evaluation will use a strict temporal split, causal features only, and two baselines
(persistence and hour-of-day profile). No forecast result is published before it is
produced by this repository's code.

## Data source

Hourly PM2.5 from [OpenAQ](https://openaq.org), AirGradient sensors. The API reports a
CC BY 4.0 licence for the 7 stations. No data is redistributed in this repository.

The work done before this repository is described in
[docs/exploration.md](docs/exploration.md).
