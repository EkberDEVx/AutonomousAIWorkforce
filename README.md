# Autonomous AI Workforce

A local-first, modular desktop operating platform for coordinating specialized AI agents, tools, providers, and execution environments.

## Repository layout

- `apps/desktop/renderer` - React desktop interface
- `apps/desktop/electron` - Electron host (Phase 1)
- `backend` - FastAPI orchestration backend
- `packages/shared-types` - shared contracts
- `tests` - integration and security tests
- `docs/architecture` - architecture decisions and diagrams
- `infrastructure` - Docker and cloud configuration
- `.github/workflows` - CI

## Phase 0 quick start

### Backend

```powershell
& 'C:\Program Files\Python312\python.exe' -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
& .\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; health is at `/health`.

### Frontend

```powershell
cd apps\desktop\renderer
npm install
npm run dev
```
