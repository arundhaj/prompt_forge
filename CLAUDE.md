# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository layout

The project is at an early scaffold stage:

- `api/` — Python backend package (`api`), managed with **uv**. Note that `api/` has its **own git repository** (`api/.git`); the top-level `prompt_forge/` directory is not a git repo. Run git commands from inside `api/`.
- `web/` — reserved for a frontend; currently empty.

## API (`api/`)

- Python `>=3.14` (pinned in `api/.python-version`), src layout: code lives in `api/src/api/`.
- Build backend: `uv_build`. Dependencies: `fastapi` and `google-adk` (Google Agent Development Kit), intended for building LLM agents behind a FastAPI service. Neither is wired up yet.
- Entry point: the `api` console script maps to `api:main` in `api/src/api/__init__.py`.

Commands (run from `api/`):

```bash
uv sync                 # install/update deps into api/.venv
uv run api              # run the console-script entry point
uv add <package>        # add a dependency (updates pyproject.toml + uv.lock)
```

No test runner, linter, or formatter is configured yet. If you add one (e.g. pytest, ruff), add it as a dev dependency with `uv add --dev` and record its commands here.

## Subagents

Project subagents live in `.claude/agents/` and run on Sonnet: `backend-developer` (FastAPI, `api/`), `frontend-developer` (React + MUI, `web/`) and `database-developer` (schema, migrations, queries). Each one works only in its own area. They can't call each other, so each ends its report with **Open questions** and **Consult** sections. Act on those: get answers from the user, and send cross-area reviews or follow-up work (such as an API contract change that affects the frontend) to the right agent.
