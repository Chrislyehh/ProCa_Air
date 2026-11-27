# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

ProCa_Air is an ML project to forecast next-day (D+1) PM2.5 ("MP2.5") concentrations at SINCA monitoring stations in Santiago's Región Metropolitana (RM), Chile. Reference papers are kept in `Literatura_Base/` (gitignored). All code, comments, identifiers, docstrings, console output and commit messages are in Spanish. Keep writing them in Spanish.

The repo holds the data acquisition scripts (`Extractores/`), the data-treatment notebook (`Análisis/01_Tratamiento_Datos.ipynb`, Stage 1 of the plan) and the shared module `proca_air/` (currently only `datos.py` with the readers). No model code exists yet. `.gitignore` already reserves `models/`, `data/interim/`, `data/processed/`, and versioned `data/forecasts/` and `data/scoreboard/` for later stages.

### Goal: an open, community-maintained project

The forecasts are meant to use open models that anyone can use and improve, starting with Santiago. Contributors are people who can code but who don't necessarily use AI tools. They must be able to clone the repo, understand the workflow and change it on their own. Every change should serve that goal:

- **Analysis, data treatment and exploration go in Jupyter notebooks, not in scripts or modules.** The exception is the experiment cycle (stages 3–5, below): it runs from config files and `proca_air/` functions, and notebooks report on it. The notebook is also the visual report of the workflow. A reader should be able to follow it from top to bottom like a document: what is done, why, and what came out. Only network downloads live in `Extractores/` as scripts.
- **The notebook must be well segmented.** Use numbered markdown section headings (acquisition, cleaning, exploration, …). Each code cell should do one step and be preceded by a markdown cell that explains the reasoning: decisions, thresholds, caveats such as data leakage or time zones. Keep `#` comments for line-level details only. Show the result of each step with a printed summary, a table or a plot.
- **Code is written for a human reader.** Use plain pandas and matplotlib, with explicit, readable steps and Spanish names. Avoid clever abstractions, deep helper layers and dependencies that aren't needed. Small helper functions defined in the notebook are fine.
- **Reproducible from a fresh clone.** Running the extractors and then *Restart & Run All* must reproduce the notebook. Cells must not rely on hidden state or on running order, so don't mutate a variable that an earlier cell created; assign a new name instead. Notebook outputs are committed because they are the report, so run the notebook top to bottom before committing it.
- **Modelling follows `PLAN_DE_TRABAJO.md`** (in Spanish, for contributors). It covers the stages, the notebooks in `Análisis/`, the validation scheme and the success criteria.
  - **Linear part:** stages 0–2 (definition, data treatment, exploration). Stage 2 ends in `Experimentos/propuestas.md`, a prioritised queue of experiment proposals.
  - **Cycle framework, built once by humans before the first cycle:** `proca_air/evaluacion.py` (target computation, leave-one-year-out CV splits using **only years before 2026**, metrics, `evaluar()`), the baseline models, the experiment format and the registry. Nothing inside the cycle may change it without human approval.
  - **Experiment cycle 3 → 4 → 5, repeated:**
    - **Stage 3 (data preparation):** features as named functions in `proca_air/variables.py`, each passing a cut-off check. Produces a per-experiment dataset in `Datos/Procesados/experimentos/<id>.parquet`.
    - **Stage 4 (training):** `proca_air/modelos.py`. Produces CV predictions.
    - **Stage 5 (validation and review):** fixed criteria, then a row in the versioned `Resultados/registro_experimentos.csv` with a decision, and `05_Resultados_Experimentos.ipynb` as the report.
  - **Experiment format:** each experiment is `Experimentos/<id>.toml`, read with stdlib `tomllib`. It holds data and model sections.
  - **Planned agents:** each cycle stage may later be run by a separate agent (preparer, trainer, validator) with write access limited to its own area. Each cycle iteration lands as a branch or PR for human review. The agents are not built yet; see "Reglas del ciclo" in the plan.
  - **Final evaluation:** stage 6 evaluates the best registered model on 2026 exactly once. Stage 7 is documentation.

  Decisions already taken:
  - **Target:** the maximum 24 h moving average of PM2.5 on D+1 (MM24), per station. The city value is the maximum across stations and is compared with the official GEC declaration.
  - **Information cut-off:** 19:00 local time on day D. The GEC declaration for D+1 is never a predictor: it is published after the cut-off and it is the benchmark. Whether the declaration issued the day before (valid for D) may be a predictor is an open Stage 3 decision.
  - **Shared code:** whatever must be identical in training and forecasting (data reading, feature building, evaluation, training) goes in a small plain-Python module `proca_air/` that the notebooks import. Exploration and reports stay in the notebooks.
  - **Test data:** 2026 is the final test year. It stays outside the cycle, so never use it for model selection or in stage 5 validation. The cycle code must exclude it explicitly.
  - **Operations are out of scope for now:** daily published forecasts, `data/forecasts/` and `data/scoreboard/`. Don't pre-build them.
- **Where the project stands:** read the stage-status table in `PLAN_DE_TRABAJO.md` first. Keep it, and the one in `README.md`, up to date when a stage advances.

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

- Notebooks are run interactively (nbconvert/nbclient are not installed). To execute one headless, drive a kernel with `jupyter_client` (installed) and write the outputs back into the `.ipynb`. The committed `.ipynb` is the source of truth: there is no generator script, so edit the notebook itself. A markdown-only edit doesn't need a re-run; a code edit does. Each notebook finds the repo root by walking up from the cwd to the first folder that contains `.git`, and adds it to `sys.path` so it can `import proca_air`.
- Committed notebook outputs must not contain absolute local paths. Print paths relative to the repo root.

## Data pipeline (big picture)

`Datos/` is gitignored and is regenerated entirely by the extractors. There are three sources:

| Source | Script | Output | Format |
|---|---|---|---|
| SINCA hourly measurements (pollutants + met) | `Extraer_Datos_SINCA.py` | `Datos/Datos_SINCA/<Estacion>.csv` | `;` separator, `,` decimal, latin-1, trailing `;` on every line, date as `FECHA (YYMMDD)` + `HORA (HHMM)` |
| Open-Meteo D+1 weather forecast | `Extraer_Datos_Open_Meteo.py` | `Datos/Open_Meteo/Previous_Runs/<Estacion>.csv` | `,` separator, `.` decimal, `fecha_hora_utc` in UTC, columns end in `_previous_day1` |
| Daily air-quality declarations (GEC, PDFs) | `Extraer_Declaraciones_Calidad.py` | `Datos/declaraciones_calidad_aire_rm.csv` (PDF cache in `Datos/pdfs_gec/<año>/`) | utf-8-sig, one row per forecast day, region-wide |

Things that only make sense when you read several files together:

- **Station names are the join key.** SINCA file stems come from `nombre_archivo()` (ASCII, underscores, no parentheses, e.g. `Parque_OHiggins`). The `ESTACIONES` dict in the Open-Meteo extractor hardcodes coordinates under exactly the same names. The notebook pairs the two folders by file name. Stations without an Open-Meteo file (the 4 closed ones) keep empty `om_*` columns.
- **No common period: keep all history.** This was a user decision, so that model families can differ.
  - The SINCA extractor downloads every RM station that ever measured PM2.5: 14, including the closed Cerrillos I, Cerrillos, Independencia and Quilicura I. It downloads their full history (PM10 since 1997; PM2.5 since 2000 or May 2008). PM2.5 from 2008 was never validated, so the validated target exists only from 2000 or 2009, depending on the station.
  - Open-Meteo Previous Runs only exists from 2024-01-19 and only for the 10 active stations.
  - Declarations cover the 2015–2026 seasons.
  - The treatment notebook does not cut to 2024. Each model picks its own period in Stage 3. Models with Open-Meteo train from 2024; SINCA-plus-declarations models can use the full history.
  - Relocated stations are chained into one series per zone in notebook 01 §5.5 (`UNIONES`), named after the active station: `Cerrillos_II` = Cerrillos I → Cerrillos → Cerrillos II, and `Quilicura` = Quilicura I → Quilicura.
    - Variable by variable, the new station takes over from max(SINCA's "inicio de operación reportada", its first record of that variable). The reported starts are hard-coded from the SINCA station pages: Cerrillos 2017-05-26, Cerrillos II 2022-04-29, Quilicura 2016-02-06.
    - Variables the new station never measures keep the old station's data.
    - `origen_mp25` records which station supplied each hour's PM2.5.
    - The output has 11 series: the 10 active stations plus Independencia.
- **Time zones.** SINCA records in fixed Chilean standard time (UTC-4) all year, with no DST. SINCA hour labels mark the *start* of the hour: `0000` is 00:00–01:00, and day D is labels `0000`–`2300`. This was verified against SINCA's official daily mean (`PM25.diario.diario`), which also requires ≥ 18 valid hours. At the 19:00 cut-off, the last usable label is `1800`. The notebook shifts Open-Meteo from UTC by −4 h (`DESFASE_SINCA_UTC`) before joining. SINCA's `YYMMDD` must be parsed as a date for sorting because the series go back to 1997. See `clave_orden`.
- **Only operationally available information.** Open-Meteo uses the Previous Runs API `*_previous_day1` columns (the forecast issued the previous day) on purpose. Don't switch to the Historical Forecast or Archive APIs: they leak short-lead or reanalysis data. The extractor docstring lists the variables that were checked and found unavailable (pressure levels, boundary layer height, CAMS PM2.5).
- **Declarations are not joined to the hourly table.** They are one regional value per day, so they live in their own daily table (`declaraciones.csv`), indexed by `fecha_pronostico`. `leer_declaraciones` rebuilds `fecha_emision` as `fecha_pronostico − 1 day`, because the printed emission date is unreliable. They are published around 20:00, after the 19:00 cut-off. They only exist during the critical-episode season (roughly May–August); any future join must be a left join, with NaN in other months.
- **Incremental updates with a revision window.** Both API extractors re-download the last `DIAS_REVISION` days (60 for SINCA, 7 for Open-Meteo) and merge by timestamp, because SINCA moves records from "no validados" to "preliminares" to "validados" over time. Files are written to a `.tmp` file first and then swapped in.
- **SINCA validation lag and history.**
  - PM2.5 and PM10 go from "no validado" to "preliminar" in 1–2 days and get validated in batches about 3 months later. Gases can take more than 10 months.
  - For pollutants, the SINCA extractor also re-downloads from the first still-unvalidated hour since `INICIO_REVISION` (2024-01-01).
  - SINCA overwrites values when it validates them. Since 2026-11-27, the extractor keeps the last published value of **each** state in the station file (see `combinar_contaminante`) instead of clearing earlier states. As a result, one hour can hold its non-validated, preliminary and validated versions, and these are compared in notebook 01 §5.3.
  - The extra column `Contaminantes anulados` lists the pollutants SINCA removed for that hour. Their old values are kept, but they count as missing.
  - There is one file per station and no separate history or backup copies. That was an explicit user decision, to avoid redundant data.
  - The current state of an hour is the most advanced non-empty column, unless the hour is annulled.
- **Be polite to the servers.** SINCA makes one call at a time with `PAUSA` = 5 s between calls. Open-Meteo estimates the fractional "call weight" of each request, sleeps accordingly, and enforces a daily budget tracked in `Datos/Open_Meteo/uso_api.json`, so you can re-run it on a later day to resume. Open-Meteo data is CC BY 4.0, non-commercial.
- **Declaration PDFs come in three layouts** (A 2015–2017, B 2018–2021, C 2022+), detected by `detectar_formato()`. Format C is parsed by page coordinates. `--solo-parsear` re-parses from the local PDF cache without using the network.

## Notebooks and processed data

- Notebooks in `Análisis/` are numbered (`01_…` to `06_…`, see `PLAN_DE_TRABAJO.md`) and run in order. Each one reads what the previous one saved in `Datos/Procesados/` (gitignored).
- `01_Tratamiento_Datos.ipynb` writes two files:
  - `Datos/Procesados/horario.parquet` (Parquet, via `pyarrow`, because it has millions of rows): a long table with columns `estacion`, `fecha_hora` (UTC-4, start-of-hour label) and a complete hourly grid. Each station runs from its first to its last SINCA hour, with no rows dropped. It has SINCA columns renamed to `mp25` (the target pollutant), `mp10`, `no`, `no2`, `nox`, `o3`, `co`, `so2`, `temperatura`, `humedad_relativa`, `velocidad_viento`, `direccion_viento`, plus the Open-Meteo `om_*` columns, left-joined (empty before 2024-01-19).
    - Each pollutant holds the **best available** value (validated, else preliminary, else non-validated), plus a `<name>_estado` column.
    - Predictors use any state, because at forecast time only non-validated data exists.
    - The **target must use only `mp25_estado == 'validado'`**.
  - `Datos/Procesados/declaraciones.csv`: indexed by `fecha_pronostico`. The declaration for D+1 is published after the cut-off and is the benchmark, so it is never a predictor for that same forecast. Using the one issued the day before (valid for D) as a predictor is an open Stage 3 decision.
- Its section 10 is the authoritative list of data decisions and open issues. When a later stage resolves an open issue, update that list (and the plan).
- Open issues carried to Stage 3:
  - The afternoon/evening hours of D+1 in `previous_day1` may come from model runs published after the 19:00 cut-off.
  - Open-Meteo accumulated variables (precipitation, radiation, sunshine) refer to the preceding hour.
  - Whether the declaration issued the day before (valid for D) is used as a predictor (notebook 01 §7).
  - Training mostly sees validated values, but forecasting will use non-validated ones. Quantify the gap from the stored state versions as they accumulate (notebook 01 §5.3).
