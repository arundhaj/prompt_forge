# Prompt Forge

Prompt Forge helps you write better prompts for large language models. Draft a
prompt, let an AI agent refine it, and keep your prompts organised in a
searchable library.

![App Screenshot](./docs/prompt-forge-screenshot.png)

![App Screenshot Dark](./docs/prompt-forge-screenshot-dark.png)

## Features

- **Workbench**: describe what a prompt should do, then refine it with an AI agent
  (Google ADK + Gemini).
- **Library**: browse, search and filter saved prompts by task type.
- **Settings**: switch between light and dark themes.

## Tech stack

| Part      | Technology                                                        |
| --------- | ----------------------------------------------------------------- |
| Backend   | Python 3.14, FastAPI, Google ADK (Gemini), managed with `uv`       |
| Database  | PostgreSQL, SQLAlchemy 2 (async, psycopg 3), Alembic migrations    |
| Frontend  | React, TypeScript, MUI (Material UI), Vite                         |

## Repository layout

```
prompt_forge/
├── api/    # FastAPI backend (controllers → services → llm)
├── web/    # React + MUI frontend
└── docs/   # API, database and UI design notes (HTML)
```

## Getting started

### Prerequisites

- Python 3.14 and [uv](https://docs.astral.sh/uv/)
- Node.js and npm
- PostgreSQL, with an empty `promptforge` database
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/)

### Backend

```bash
cd api
cp .env.example .env        # set GOOGLE_API_KEY and DATABASE_URL
uv sync                     # install dependencies
uv run alembic upgrade head # create the database schema
uv run api                  # serve on http://127.0.0.1:8000
```

Without `GOOGLE_API_KEY` the app still starts, but prompt refinement returns 503.

### Frontend

```bash
cd web
npm install
npm run dev                 # Vite dev server; /api is proxied to the backend
```

## API overview

| Method | Path              | Purpose                                  |
| ------ | ----------------- | ---------------------------------------- |
| GET    | `/hello`          | Health check                             |
| GET    | `/options`        | Option lists, defaults and input limits  |
| GET    | `/prompts`        | List and search prompts                  |
| POST   | `/prompts`        | Create a prompt                          |
| GET    | `/prompts/{id}`   | Get one prompt                           |
| PATCH  | `/prompts/{id}`   | Update a prompt's title and strategies   |
| DELETE | `/prompts/{id}`   | Delete a prompt                          |
| POST   | `/prompts/{id}/refine` | Refine a prompt and save a new version |

Interactive API docs are served at `http://127.0.0.1:8000/docs` while the
backend is running.

## Tests

```bash
cd api
uv run pytest
```

Tests don't call the real model and don't need an API key or a database.
