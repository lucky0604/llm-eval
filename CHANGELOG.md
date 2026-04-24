# CHANGELOG

All notable changes to this project will be documented in this file.

## [0.1.0.0] - 2026-04-24

### Added
- Added a full basic evaluation workflow so users can create projects, create datasets, upload dataset versions, and launch a basic run without configuring a judge model.
- Added a standalone Projects page and dataset management UI for creating datasets and uploading prompt files directly in the app.
- Added frontend and backend test bootstrapping, including pytest for backend access-control and tenant logic, vitest for frontend navigation and basic-run result rendering, and a GitHub Actions test workflow.
- Added a root-level sample prompt dataset file for quick upload testing.

### Changed
- Split evaluation execution into explicit basic and scored modes, with mode-aware run records and results rendering.
- Clarified admin and evaluation UI copy so judge models are only presented as required for scored evaluations, not Basic Run.
- Updated endpoint configuration guidance so OpenAI-compatible base URLs are entered at the `/v1` layer instead of the full `/chat/completions` path.
- Updated local setup documentation to use PostgreSQL and MinIO directly for development.

### Fixed
- Fixed tenant inheritance so projects, datasets, eval configs, and basic evaluation runs use real project-backed tenant IDs instead of an invalid zero UUID fallback.
- Fixed permission boundaries across project, dataset, eval config, and evaluation APIs so unauthorized users cannot read, list, cancel, or modify other projects' resources.
- Fixed basic run target requests for company gateways that require a custom `User-Agent` header.
- Fixed multiple backend regressions in the dual-mode evaluation flow, including dataset/project ownership checks, import issues, and migration UUID nullability handling.
