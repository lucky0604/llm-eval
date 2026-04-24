# TESTING

100% coverage is the goal. Tests let you move fast, refactor safely, and keep vibe coding from turning into yolo coding.

## Backend

- Framework: `pytest`
- Run: `cd backend && source .venv/bin/activate && pytest -q`
- Test directory: `backend/tests/`

### What belongs here

- Permission and authorization checks
- Tenant and project ownership logic
- API helper behavior with clear pass/fail outcomes
- Regression tests for bugs fixed in backend flows

## Frontend

- Framework: `vitest` + `@testing-library/react`
- Run: `cd frontend && npm test`
- Test files: colocated as `*.test.tsx`

### What belongs here

- Shared layout and routing behavior
- Page rendering for important states
- User-visible empty states, mode switches, and result displays
- Regression tests for previously broken UI interactions

## Test Layers

- Unit tests: pure helpers, guards, formatting, small component behavior
- Integration tests: API flow and resource access boundaries
- Smoke tests: end-to-end scripts for critical backend/frontend workflows
- E2E tests: not bootstrapped yet, add when browser-level regression coverage becomes necessary

## Conventions

- New bug fix → add a regression test
- New branch/conditional → test both paths
- New user-visible UI state → add a render/assertion test
- Keep tests small, deterministic, and focused on behavior
