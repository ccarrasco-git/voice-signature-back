# AGENTS.md

## Project Overview

Backend orquestador de trámites for Registro Público del Poder Judicial Mendoza.
FastAPI application that coordinates requests across multiple microservices
(identidad, catastro, documentos, tramites). Supports mock mode for local development.

- **Python**: >=3.11 (`.python-version` specifies 3.14)
- **Package manager**: [uv](https://docs.astral.sh/uv/)
- **Framework**: FastAPI with Pydantic v2

## Build / Run / Test

```bash
# Install dependencies (creates/manages .venv automatically)
uv sync

# Run dev server (host 0.0.0.0, port from BACKEND_PORT env or 8000, with reload)
uv run python main.py

# Run directly with uvicorn
uv run uvicorn main:app --reload --port 8000

# Run all tests (pytest must be added first: uv add --dev pytest)
uv run pytest

# Run a single test file
uv run pytest tests/test_routes.py

# Run a single test function
uv run pytest tests/test_routes.py::test_crear_afectacion_vivienda

# Run with verbose output
uv run pytest -v

# Type-check (add mypy or pyright as dev dependency first)
uv run mypy app/
```

There are currently no tests or linting tools configured. To add them:

```bash
uv add --dev pytest pytest-asyncio httpx
uv add --dev ruff
```

## Project Structure

```
firmar-voz-back/
├── main.py                  # FastAPI app creation, CORS, startup
├── pyproject.toml           # Dependencies and project metadata
├── app/
│   ├── __init__.py
│   ├── config.py            # Environment-based configuration
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py        # API route definitions (APIRouter)
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py       # Pydantic models (request/response schemas)
│   └── services/
│       ├── __init__.py
│       ├── microservices.py # Per-service HTTP clients with mock support
│       └── orchestrator.py  # Orchestration logic for trámite workflows
└── .python-version
```

## Code Style

### Naming Conventions

- **Classes**: PascalCase — `MicroserviceClient`, `TramitePayload`, `OrquestadorTramite`
- **Functions/methods/variables**: snake_case — `validar_persona`, `payload_dict`, `archivos_hijos`
- **Constants/module-level config**: UPPER_SNAKE_CASE — `MICROSERVICIOS`, `MODO_MOCK`, `CORS_ORIGINS`
- **Modules/files**: snake_case (short, descriptive)
- **Pydantic model fields**: camelCase — `numeroTramite`, `estadoCivil`, `matriculaRpa` — matching JSON contract with the frontend

### Imports

Organize imports in this order, separated by blank lines:

1. Standard library (`import json`, `import os`, `import uuid`)
2. Third-party (`from fastapi import ...`, `import httpx`, `from pydantic import ...`)
3. Local app imports (`from app.config import ...`, `from app.models.schemas import ...`)

Use explicit imports (no wildcards). Import only what is used.

### Types

- Use Python 3.10+ union syntax: `str | None` (not `Optional[str]`)
- Use `Annotated` for FastAPI parameter metadata (see `routes.py`)
- Use `dict[str, UploadFile]` and `list[UploadFile]` — full generic syntax, no `Dict`/`List` from typing
- Pydantic v2 style: `model_dump()` (not `.dict()`), `BaseModel` with `Field()`
- For async clients, always use `httpx.AsyncClient` with explicit `timeout` parameter

### Error Handling

- Routes raise `HTTPException` with appropriate status codes and descriptive `detail` messages
- Service clients call `resp.raise_for_status()` on httpx responses
- The orchestrator lets exceptions bubble up to the route handler, which wraps them in `HTTPException(status_code=502, ...)`
- Always include the original error message in the detail string: `f"... {str(e)}"`
- Pydantic validation errors are caught as `ValueError` alongside `json.JSONDecodeError`

### Schemas / Models

- Request/response models go in `app/models/schemas.py`
- Every model extends `pydantic.BaseModel`
- Use `Field()` for validation metadata when needed (default is plain type annotation)
- All fields are required by default; use `= ""` or `= None` for optional fields
- Mirror frontend JSON conventions: field names in camelCase

### Services / Orchestration

- Each microservice gets a client class inheriting from `MicroserviceClient` in `app/services/microservices.py`
- Override `_mock_response()` for local/dev mode (activated via `MODO_MOCK` env var set to `"true"`)
- Orchestration logic lives in `app/services/orchestrator.py` — a single `OrquestadorTramite` class that sequences calls
- The orchestrator converts `TramitePayload` to dicts via `model_dump()` when calling downstream services
- File uploads are passed as `(name, (filename, file_object, content_type))` tuples to httpx

### Formatting

- This project does not yet have a formatter configured. When one is added, use:
  - Line length: 100
  - Indentation: 4 spaces (no tabs)
  - Trailing commas in multi-line constructs are encouraged

### Documentation

- Docstrings are currently not used. When adding them, use Google-style docstrings with Args/Returns sections
- Route descriptions go in the `@router.post(description=...)` decorator
- FastAPI docs are auto-generated and available at `/docs` and `/redoc`

## Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `MODO_MOCK` | `"true"` | Enable mock responses from downstream services |
| `BACKEND_PORT` | `8000` | Port for the FastAPI server |
| `IDENTIDAD_URL` | `http://localhost:8001` | Identidad microservice URL |
| `CATASTRO_URL` | `http://localhost:8002` | Catastro microservice URL |
| `DOCUMENTOS_URL` | `http://localhost:8003` | Documentos microservice URL |
| `TRAMITES_URL` | `http://localhost:8004` | Tramites microservice URL |

## Architecture Notes

- This is a **backend-for-frontend (BFF)** orchestrator: it receives form submissions from the SPA frontend, validates and coordinates across multiple microservices, and returns a unified response.
- Mock mode (`MODO_MOCK=true`) bypasses real microservice calls entirely — each client returns plausible fake data. This is the default for local development.
- All microservice communication is synchronous in sequence (no parallel calls), matching the dependency order: identity → catastro → documents → tramites.
