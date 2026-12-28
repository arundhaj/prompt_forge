# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository layout

- `api/`: Python backend package (`api`), a FastAPI service managed with **uv**.
- `web/`: reserved for the frontend; currently empty.

The git repository root is this top-level `prompt_forge/` directory; `api/` is not a separate repository.

## API (`api/`)

Python `>=3.14` (pinned in `api/.python-version`), src layout under `api/src/api/`, built with `uv_build`.

Commands (run from `api/`):

```bash
uv sync                                     # install/update deps into api/.venv
uv run api                                  # start uvicorn on 127.0.0.1:8000 (api:main -> api.main:app)
uv run pytest                               # run all tests
uv run pytest tests/test_refine_prompt.py   # one file; add ::test_name for a single test
uv add <package>                            # add a dependency (use --dev for dev-only)
```

No linter or formatter is configured yet.

### Architecture

Requests flow **controller → service → llm**:

- `main.py`: `create_app()` registers each controller's `APIRouter`; `app` is the module-level instance.
- `controllers/`: one router per feature. Each defines its request/response Pydantic models, injects its service with `Depends(get_<x>_service)`, and maps domain exceptions to HTTP errors.
- `services/`: business logic, with no FastAPI imports.
- `llm/`: Google ADK code. `prompt_refiner.py` builds one `LlmAgent` (Gemini, given as a model-name string) and one `InMemoryRunner`, and reuses them. Each call uses a new session, which is deleted afterwards. Failures surface as `MissingApiKeyError` (mapped to HTTP 503) and `PromptRefinementError` (mapped to HTTP 502).
- There is no settings module. `main.py` calls `load_dotenv` on `api/.env`, then code reads `os.getenv` directly. ADK's Gemini client (google-genai) picks up `GOOGLE_API_KEY` from the environment by itself.

Endpoints: `GET /hello`; `POST /refine_prompt` (`{"text"}` → `{"refined_prompt"}`, 1–10,000 characters).

### Configuration

Copy `api/.env.example` to `api/.env` (git-ignored) and set `GOOGLE_API_KEY` (a Gemini API key from Google AI Studio, not Vertex AI). `GEMINI_MODEL` defaults to `gemini-3.5-flash`, which is ADK's own `LlmAgent.DEFAULT_MODEL`. Shell environment variables override the file. The app starts without a key; `/refine_prompt` then returns 503. `.env` is loaded at import and the refiner is `lru_cache`d, so restart the server after editing `.env`.

### Tests

Tests must not call the real model or need a key. Override dependencies with `app.dependency_overrides` (e.g. `get_prompt_refiner`), or monkeypatch `google.adk.models.google_llm.Gemini.generate_content_async` so the real ADK agent and runner still run. See `tests/test_refine_prompt.py`.

## Subagents

Project subagents live in `.claude/agents/` and run on Sonnet: `backend-developer` (FastAPI, `api/`), `frontend-developer` (React + MUI, `web/`) and `database-developer` (schema, migrations, queries). Each one works only in its own area. They can't call each other, so each ends its report with **Open questions** and **Consult** sections. Act on those: get answers from the user, and send cross-area reviews or follow-up work (such as an API contract change that affects the frontend) to the right agent.
