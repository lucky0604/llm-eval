# Dual-Mode Evaluation Workflow Implementation Plan

> For Sisyphus: implement in batches, verify each batch before moving on. Do not collapse `basic` and `scored` flows into one ambiguous path.

**Goal:** Let admins and regular users create their own projects, prepare datasets, run a basic evaluation without a judge model, and optionally run a scored evaluation with a judge model and eval config.

**Architecture:** Split evaluation into two explicit paths. `basic` runs use `project + target model + dataset version` and produce sample outputs plus run status. `scored` runs keep the current `eval config + judge model + dataset version` flow and continue producing metrics. Keep `EvalConfig` as a scored-mode concept only.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic, React 18, TypeScript, Vite, Tailwind, Radix Dialog.

---

## Batch 1: Project creation becomes self-serve

### Task 1: Allow any logged-in user to create projects

**Files:**
- Modify: `backend/app/api/projects.py`
- Read for reference: `backend/app/models/project.py`
- Read for reference: `backend/app/models/user.py`

**Implementation:**
- Change `create_project` to depend on `get_current_user` instead of `require_platform_admin`.
- Stop requiring frontend-provided `tenant_id` for project creation.
- Resolve project tenant from the current user:
  - if `user.tenant_id` exists, use it
  - otherwise use the same platform-default tenant fallback strategy used elsewhere in the repo
- After creating the project, automatically insert a `ProjectMember` row for the creator with role `project_admin`.
- Keep `list_projects` behavior: admins see all, normal users see projects where they are members.

**Verification:**
- Run backend import check:
  - `cd backend && source .venv/bin/activate && python -c "from app.main import app; print('ok')"`
- Run a direct creation smoke test for both admin and member users.

### Task 2: Align frontend project client with new backend contract

**Files:**
- Modify: `frontend/src/api/client.ts`

**Implementation:**
- Change `projects.create` input type from `{ tenant_id, name, key, description }` to `{ name, key, description }`.
- Add concrete response typing for `projects.create` and `projects.list`.

**Verification:**
- `cd frontend && npx tsc --noEmit`

### Task 3: Add standalone Projects page

**Files:**
- Create: `frontend/src/pages/ProjectsPage.tsx`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/components/Layout.tsx`

**Implementation:**
- Add a new page with:
  - project list table
  - `New Project` button
  - create dialog with `name`, `key`, `description`
  - empty state explaining projects are required for datasets and evaluation configs
- Add `/projects` route.
- Add `Projects` nav item for both admins and members.

**Verification:**
- `cd frontend && npx tsc --noEmit`
- `cd frontend && npx vite build`
- Manual browser check: create a project and see it immediately in the list.

---

## Batch 2: Dataset creation and upload become usable

### Task 4: Add dataset creation UI

**Files:**
- Modify: `frontend/src/pages/DatasetsPage.tsx`
- Read for reference: `backend/app/api/datasets.py`

**Implementation:**
- Add `New Dataset` button.
- Add create dialog with:
  - `project_id`
  - `name`
  - `schema_type` (`prompt` or `rag`)
- Load projects from `/api/projects` for the project dropdown.
- If no projects exist, show a clear CTA to go to `/projects` first.

**Verification:**
- Create dataset through UI.
- Confirm it appears in the list.

### Task 5: Add dataset version upload UI

**Files:**
- Modify: `frontend/src/pages/DatasetsPage.tsx`
- Reuse: `frontend/src/api/client.ts` dataset methods

**Implementation:**
- Add upload control per dataset row.
- Accept `.jsonl` and `.csv`.
- After upload, show:
  - version label
  - row count
  - validation errors
  - latest version marker
- Add a preview affordance if useful, using `datasets.previewVersion`.

**Verification:**
- Upload one valid file.
- Confirm version appears and latest version updates.

---

## Batch 3: Data model supports basic runs

### Task 6: Make evaluation runs compatible with judge-less execution

**Files:**
- Modify: `backend/app/models/evaluation.py`
- Create: `backend/alembic/versions/<timestamp>_add_basic_run_mode.py`

**Implementation:**
- Add `mode` field to `EvaluationRun` with values `basic` and `scored`.
- Make `judge_model_id` nullable on `EvaluationRun`.
- Make `config_id` nullable on `EvaluationRun` if needed for basic runs.
- Keep `EvaluationConfig` unchanged, it remains scored-mode only.
- Migration rules:
  - existing rows get `mode='scored'`
  - existing non-null constraints are relaxed only where basic runs need them

**Verification:**
- `cd backend && source .venv/bin/activate && alembic upgrade head`
- Confirm imports still work.

### Task 7: Ensure sample results support basic mode

**Files:**
- Modify if needed: `backend/app/models/evaluation.py`

**Implementation:**
- Confirm `SampleResult.metric_scores` can safely be empty for basic mode.
- Keep `judge_reasons` nullable.
- If the current code assumes non-empty metric maps, normalize basic mode to store `{}`.

**Verification:**
- Create one sample result manually in a smoke test with empty metric scores.

---

## Batch 4: Backend basic evaluation path

### Task 8: Add basic evaluation request schema and route

**Files:**
- Modify: `backend/app/api/evaluations.py`

**Implementation:**
- Add `BasicEvaluationCreate` with:
  - `project_id`
  - `target_id`
  - `dataset_version_id`
- Add `POST /api/evaluations/basic`.
- Validate:
  - project exists and user can access it
  - dataset version exists
  - target model is active
- Do not require:
  - eval config
  - judge model
- Create `EvaluationRun` with `mode='basic'`.

**Verification:**
- Direct Python smoke test that creates a basic run and commits successfully.

### Task 9: Split execution into basic and scored branches

**Files:**
- Modify: `backend/app/api/evaluations.py`
- Modify: `backend/app/eval/runner.py`

**Implementation:**
- Keep current scored path intact.
- Add `run_basic_evaluation(...)` that:
  - downloads dataset version content
  - iterates rows
  - calls target model only
  - writes `SampleResult` with `actual_output`, `error`, and empty metric scores
  - updates `total_samples`, `succeeded_samples`, `failed_samples`
- In `_execute_evaluation`, branch on `run.mode`:
  - `basic` -> basic runner
  - `scored` -> existing runner

**Verification:**
- Run one direct basic-run smoke test.
- Re-run one scored-run smoke test to ensure no regression.

### Task 10: Keep scored evaluation path explicit

**Files:**
- Modify lightly: `backend/app/api/evaluations.py`

**Implementation:**
- Mark legacy `/api/evaluations` runs as `mode='scored'`.
- Preserve all existing scored-mode checks:
  - config exists
  - dataset version exists
  - target active
  - judge active

**Verification:**
- Existing scored creation smoke test still passes.

---

## Batch 5: Frontend supports dual launch modes

### Task 11: Extend evaluation client for basic runs

**Files:**
- Modify: `frontend/src/api/client.ts`

**Implementation:**
- Add `evaluations.createBasic(projectId, targetId, datasetVersionId)`.
- Add response typing for evaluation runs.

**Verification:**
- `cd frontend && npx tsc --noEmit`

### Task 12: Add mode switch to Evaluations page

**Files:**
- Modify: `frontend/src/pages/EvaluationsPage.tsx`

**Implementation:**
- In the launch dialog, add a mode toggle:
  - `Basic Run`
  - `Scored Evaluation`
- Basic form fields:
  - `project`
  - `target model`
  - `dataset`
  - `dataset version`
- Scored form fields:
  - `evaluation config`
  - `dataset`
  - `dataset version`
- Submit to the correct endpoint based on mode.
- Empty state logic:
  - basic checks only projects, target models, datasets, dataset versions
  - scored checks configs and judges too

**Verification:**
- UI can switch modes.
- Basic launch button enables without judge/config.
- Scored launch button still requires config and dataset version.

---

## Batch 6: Results page handles both run types

### Task 13: Make results page basic-mode aware

**Files:**
- Modify: `frontend/src/pages/ResultsPage.tsx`
- Modify if needed: `frontend/src/api/client.ts`

**Implementation:**
- Show mode-aware result layout:
  - basic mode: status, counts, samples, raw outputs, errors
  - scored mode: existing metrics + judge reasoning + samples
- Do not treat missing metrics as an error for basic mode.

**Verification:**
- Open a basic run result page and confirm it renders without metrics.
- Open a scored run result page and confirm metrics still render.

### Task 14: Ensure backend metrics endpoint tolerates basic runs

**Files:**
- Modify if needed: `backend/app/api/evaluations.py`

**Implementation:**
- `GET /api/evaluations/{id}/metrics` should return `{}` for basic runs, not 500.

**Verification:**
- Direct API call for a basic run returns `{}`.

---

## Batch 7: Reposition Eval Configs as scored-mode only

### Task 15: Update Eval Config page copy and flow

**Files:**
- Modify: `frontend/src/pages/EvalConfigsPage.tsx`

**Implementation:**
- Make the page copy explicit:
  - this page is for scored evaluation setup
  - if you only want to test a model quickly, use Basic Run from Evaluations
- Keep `judge_model_id` required here.
- Keep `project_id` required here.

**Verification:**
- A new user reading the page understands it is not required for basic runs.

---

## Batch 8: Empty states and guidance

### Task 16: Add path-specific empty states across workflow pages

**Files:**
- Modify: `frontend/src/pages/ProjectsPage.tsx`
- Modify: `frontend/src/pages/DatasetsPage.tsx`
- Modify: `frontend/src/pages/EvalConfigsPage.tsx`
- Modify: `frontend/src/pages/EvaluationsPage.tsx`
- Modify if needed: `frontend/src/pages/AdminPage.tsx`

**Implementation:**
- Projects empty state: explain why projects exist.
- Datasets empty state: explain datasets require a project first.
- Eval Configs empty state: explain scored mode requires judge + target + project.
- Evaluations empty state: explain the difference between basic and scored modes.
- Admin guidance: no active judges only blocks scored flow, not basic flow.

**Verification:**
- Walk through the app with no resources in DB and confirm every empty screen gives a useful next step.

---

## Batch 9: Final verification and regression sweep

### Task 17: Validate complete basic flow

**Files:**
- No code changes expected

**Checklist:**
- Create project
- Create target model
- Create dataset
- Upload dataset version
- Launch basic run
- Open results page and inspect outputs

### Task 18: Validate complete scored flow

**Files:**
- No code changes expected

**Checklist:**
- Create judge model
- Create eval config
- Launch scored run
- Open results page and inspect metrics

### Task 19: Run engineering checks

**Files:**
- No code changes expected

**Run:**
- `cd frontend && npx tsc --noEmit`
- `cd frontend && npx vite build`
- `cd backend && source .venv/bin/activate && python -c "from app.main import app; print('ok')"`
- `cd backend && source .venv/bin/activate && alembic upgrade head`

### Task 20: Regression review

**Checklist:**
- Admin model/judge/user CRUD still works
- Evaluations list still polls and cancels correctly
- Results page still handles old scored runs
- Dataset upload errors still surface cleanly

---

## Recommended execution order

1. Batch 1: Projects
2. Batch 2: Datasets
3. Batch 3: Evaluation model + migration
4. Batch 4: Backend basic route + runner split
5. Batch 5: Evaluations dual-mode UI
6. Batch 6: Results dual-mode support
7. Batch 7: Eval Config repositioning
8. Batch 8: Empty states
9. Batch 9: Verification sweep

## Non-negotiable design decisions

- Do not make `EvalConfig` serve both modes.
- Do not keep `judge model` as a blocker for basic runs.
- Do not require frontend callers to send `tenant_id` when creating projects.
- Do not merge basic and scored submission logic into one unclear frontend form without an explicit mode switch.
