## Testing

- Backend tests: `cd backend && source .venv/bin/activate && pytest -q`
- Frontend tests: `cd frontend && npm test`
- Reference: `TESTING.md`

Expectations:
- 100% coverage is the goal
- New functions should get tests
- Bug fixes should get regression tests
- Conditionals should have both paths tested
- Do not commit code that breaks existing tests
