# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

ProCa_Air is an ML project to forecast next-day (D+1) PM2.5 ("MP2.5") concentrations at SINCA monitoring stations in Santiago's Región Metropolitana (RM), Chile. Reference papers are kept in `Literatura_Base/` (gitignored). All code, comments, identifiers, docstrings, console output and commit messages are in Spanish. Keep writing them in Spanish.

The repo currently holds a data acquisition stage (`Extractores/`) and a cleaning/merge notebook (`Análisis/Tratamiento_Datos.ipynb`). No model code exists yet. `.gitignore` already reserves `models/`, `data/interim/`, `data/processed/`, and versioned `data/forecasts/` and `data/scoreboard/` for later stages.

### Goal: an open, community-maintained project

The forecasts are meant to use open models that anyone can use and improve, starting with Santiago. Contributors are people who can code but who don't necessarily use AI tools. They must be able to clone the repo, understand the workflow and change it on their own. Every change should serve that goal:

- **Analysis, data treatment and exploration go in Jupyter notebooks, not in scripts or modules.** The notebook is also the visual report of the workflow. A reader should be able to follow it from top to bottom like a document: what is done, why, and what came out. Only network downloads live in `Extractores/` as scripts.
- **The notebook must be well segmented.** Use numbered markdown section headings (acquisition, cleaning, exploration, …). Each code cell should do one step and be preceded by a markdown cell that explains the reasoning: decisions, thresholds, caveats such as data leakage or time zones. Keep `#` comments for line-level details only. Show the result of each step with a printed summary, a table or a plot.
- **Code is written for a human reader.** Use plain pandas and matplotlib, with explicit, readable steps and Spanish names. Avoid clever abstractions, deep helper layers and dependencies that aren't needed. Small helper functions defined in the notebook are fine.
- **Reproducible from a fresh clone.** Running the extractors and then *Restart & Run All* must reproduce the notebook. Cells must not rely on hidden state or on running order, so don't mutate a variable that an earlier cell created; assign a new name instead. Notebook outputs are committed because they are the report, so run the notebook top to bottom before committing it.
- **Modelling follows `PLAN_DE_TRABAJO.md`** (in Spanish, for contributors). It covers the stages, the numbered notebooks `01_…` to `06_…` in `Análisis/`, the validation scheme and the success criteria. Decisions already taken:
  - **Target:** the maximum 24 h moving average of PM2.5 on D+1 (MM24), per station. The city value is the maximum across stations and is compared with the official GEC declaration.
  - **Information cut-off:** 19:00 local time on day D. GEC declarations are not used as predictors.
  - **Shared code:** whatever must be identical in training and forecasting (data reading, feature building, evaluation) goes in a small plain-Python module `proca_air/` that the notebooks import. Everything else stays in the notebooks.
  - **Test data:** 2026 is the final test year. Don't use it for model selection.
  - **Operations are out of scope for now:** daily published forecasts, `data/forecasts/` and `data/scoreboard/`. Don't pre-build them.
- Keep the stage-status table in `PLAN_DE_TRABAJO.md` up to date when a stage advances.

## Environment and commands

- A Python 3.14 virtualenv lives in `venv/` (gitignored). Dependencies are listed in `requirements.txt` (Python ≥ 3.11), with lower and upper version bounds rather than exact pins. When you add a dependency, add it there too. There is no test suite and no linter config.
- `README.md` (in Spanish) is the guide for human contributors: setup, how to run things, key data decisions and contribution rules. Keep it in sync when commands, stations, data sources or conventions change.
- The SINCA and Open-Meteo extractors use only the standard library. The declarations extractor needs `requests`, `beautifulsoup4` and `pdfplumber`.
- Run the extractors from the repo root. Each one resolves its output paths relative to its own file, so the working directory doesn't matter.

```bash
venv/bin/python Extractores/Extraer_Datos_SINCA.py [--dias-revision N] [--completo]
venv/bin/python Extractores/Extraer_Datos_Open_Meteo.py [--estacion Parque_OHiggins ...] [--dias-revision N] [--presupuesto N] [--completo]
venv/bin/python Extractores/Extraer_Declaraciones_Calidad.py [--anios 2023 2024] [--solo-parsear] [--hilos N]
```

- The notebook is run interactively (nbconvert is not installed). It finds the repo root by walking up from the cwd to the first folder that contains `.git`.

## Data pipeline (big picture)

`Datos/` is gitignored and is regenerated entirely by the extractors. There are three sources:

| Source | Script | Output | Format |
|---|---|---|---|
| SINCA hourly measurements (pollutants + met) | `Extraer_Datos_SINCA.py` | `Datos/Datos_SINCA/<Estacion>.csv` | `;` separator, `,` decimal, latin-1, trailing `;` on every line, date as `FECHA (YYMMDD)` + `HORA (HHMM)` |
| Open-Meteo D+1 weather forecast | `Extraer_Datos_Open_Meteo.py` | `Datos/Open_Meteo/Previous_Runs/<Estacion>.csv` | `,` separator, `.` decimal, `fecha_hora_utc` in UTC, columns end in `_previous_day1` |
| Daily air-quality declarations (GEC, PDFs) | `Extraer_Declaraciones_Calidad.py` | `Datos/declaraciones_calidad_aire_rm.csv` (PDF cache in `Datos/pdfs_gec/<año>/`) | utf-8-sig, one row per forecast day, region-wide |

Things that only make sense when you read several files together:

- **Station names are the join key.** SINCA file stems come from `nombre_archivo()` (ASCII, underscores, no parentheses, e.g. `Parque_OHiggins`). The `ESTACIONES` dict in the Open-Meteo extractor hardcodes coordinates under exactly the same names. The notebook pairs the two folders by file name and skips any station that has no Open-Meteo file.
- **Common start date of 2024-01-01.** Open-Meteo Previous Runs data begins then. The SINCA extractor (`INICIO_MP25`) skips stations whose PM2.5 series ended before that date or that don't measure PM2.5 at all. If you change one cutoff, change the other.
- **Time zones.** SINCA records in fixed Chilean standard time (UTC-4) all year, with no DST. The notebook shifts Open-Meteo from UTC by −4 h (`DESFASE_SINCA_UTC`) before joining. SINCA's `YYMMDD` must be parsed as a date for sorting because the series go back to 1997. See `clave_orden`.
- **Only operationally available information.** Open-Meteo uses the Previous Runs API `*_previous_day1` columns (the forecast issued the previous day) on purpose. Don't switch to the Historical Forecast or Archive APIs: they leak short-lead or reanalysis data. The extractor docstring lists the variables that were checked and found unavailable (pressure levels, boundary layer height, CAMS PM2.5).
- **Declarations are indexed by emission date** (`fecha_pronostico − 1 day`), because the printed emission date is unreliable. They are published around 20:00, so hourly features from earlier on the same day must not use them. They only exist during the critical-episode season (roughly May–August), so the join is a left join and other months get NaN.
- **Incremental updates with a revision window.** Both API extractors re-download the last `DIAS_REVISION` days (60 for SINCA, 7 for Open-Meteo) and merge by timestamp, because SINCA moves records from "no validados" to "preliminares" to "validados" over time. Files are written to a `.tmp` file first and then swapped in.
- **Be polite to the servers.** SINCA makes one call at a time with `PAUSA` = 5 s between calls. Open-Meteo estimates the fractional "call weight" of each request, sleeps accordingly, and enforces a daily budget tracked in `Datos/Open_Meteo/uso_api.json`, so you can re-run it on a later day to resume. Open-Meteo data is CC BY 4.0, non-commercial.
- **Declaration PDFs come in three layouts** (A 2015–2017, B 2018–2021, C 2022+), detected by `detectar_formato()`. Format C is parsed by page coordinates. `--solo-parsear` re-parses from the local PDF cache without using the network.

## Notebook conventions (`Análisis/Tratamiento_Datos.ipynb`)

- The cell that loads the data builds `dfs: {estación: DataFrame}`: SINCA inner-joined with Open-Meteo (so only hours present in both are kept), then left-joined with the declarations. Column prefixes tell the sources apart: `om_` for Open-Meteo, `gec_` for declarations, no prefix for SINCA. A PM2.5 column without a prefix (`Registros validados`) is the target.
- The cleaning cell drops the preliminary and non-validated columns, sets non-numeric and out-of-range values to NaN (`rangos_validos`), drops empty columns, and drops rows with no SINCA data. `gec_` columns are text and are left out of numeric coercion and out of the "has SINCA data" check.
- Known gap against the goal above: the cleaning cell currently modifies `dfs` in place, so it isn't idempotent. Most of the explanations are also `#` comments inside code cells rather than markdown cells.
