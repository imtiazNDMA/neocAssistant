# Agent Guidelines for neocGPT

## Build/Lint/Test Commands

### Backend (Python/FastAPI)
- **Install dependencies**: `uv sync`
- **Run development server**: `cd backend && uv run uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload`
- **Lint**: `uv run ruff check .`
- **Format**: `uv run black .`
- **Type check**: `uv run mypy .`
- **Run all tests**: `uv run pytest`
- **Run single test**: `uv run pytest backend/test_backend.py::test_function_name -v`

### Frontend (React/Vite)
- **Install dependencies**: `cd frontend && npm install`
- **Run development server**: `cd frontend && npm run dev`
- **Build**: `cd frontend && npm run build`
- **Lint**: `cd frontend && npm run lint`

## Code Style Guidelines

### Python
- **Imports**: Standard library first, then third-party, then local imports. Use absolute imports.
- **Type hints**: Required for function parameters and return types.
- **Docstrings**: Use triple quotes with brief description for all public functions/classes.
- **Naming**: snake_case for variables/functions, PascalCase for classes, UPPER_CASE for constants.
- **Error handling**: Use try/except with specific exceptions, log errors with loguru.
- **Async**: Use async/await for I/O operations, asyncio.to_thread for blocking calls.

### JavaScript/React
- **Imports**: Group React imports first, then third-party libraries, then local imports.
- **Components**: Functional components with hooks, PascalCase naming.
- **JSX**: Single quotes for strings, multi-line props on separate lines.
- **Styling**: Tailwind CSS classes, responsive design patterns.
- **State**: useState/useEffect hooks, descriptive state variable names.

### General
- **Comments**: No inline comments unless complex logic. Use descriptive variable/function names.
- **Error handling**: Comprehensive try/catch with user-friendly error messages.
- **Logging**: Use loguru for backend logging, console for frontend debugging.
- **Security**: Never log sensitive data, validate inputs, use HTTPS in production.</content>
<parameter name="filePath">G:/AI Projects/projects/neocLLM/neocGPT/AGENTS.md