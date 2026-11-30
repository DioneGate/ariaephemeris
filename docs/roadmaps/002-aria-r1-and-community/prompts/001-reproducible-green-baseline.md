# RM-002/001 — Reproducible green baseline

| Field | Value |
| --- | --- |
| Roadmap / increment | [RM-002](../README.md) / RM-002-P1 (Sprint 0) |
| Type | Story · evidence tier **Release-grade** (this establishes the baseline later stories are compared against) |
| Generated/reviewed | 2026-11-30 |
| Baseline | `main` at `0cbb394` (24 November 2026); recheck before starting |
| Authority | Owner requested the story. Implementation, merge and workflow dispatch each need explicit owner authorisation in the implementing session |
| Dependencies | Decisions E01–E20 resolved (2026-11-30). No code dependency |

The prompt register owns delivery status. Revalidate current `main` before coding, preserve
newer changes, and follow [AGENTS.md](../../../../AGENTS.md) and the session's authority.

## Story

> **As** the Aria Ephemeris maintainer, **I want** the existing engine proven green on the
> pinned, supported environment with real JPL data, **so that** every R1.0 story (points,
> Chiron, Placidus, time policy, performance) is measured against a known-good, reproducible
> baseline instead of historical October 2026 reports.

## Objective and expected behaviour

Produce one dated, reproducible evidence record for current `main`, on Python 3.12 with
`requirements/development.lock`. It covers the fast checks, the full test suite with the real
DE442s kernel, the primary qualification, the supplementary opposition check, the build and
the clean-install smoke test. Explain or fix the one fast-test failure seen in an unpinned
environment.

## Verified current state

- The supported environment is Python 3.12 with `requirements/development.lock`
  (`pyproject.toml` pins `numpy==2.5.3`, `pyerfa==2.0.1.5`, `jplephem==2.24`, `tzdata==2026.6`).
- `.github/workflows/ci.yml` runs fast CI on push and pull request (`ubuntu-latest`, Python 3.12).
- `.github/workflows/qualification.yml` provides real-kernel qualification. It runs on
  `workflow_dispatch` and on pull requests touching `src/`, `data/`, `tools/datasets/`,
  `requirements/` or `pyproject.toml`. It installs DE442s through `ariaephemeris install-data`
  (SHA-256 `54d97562…323c`, from `naif.jpl.nasa.gov`), runs `pytest` with `ARIA_KERNEL`,
  `tools/datasets/qualify.py` and `tools/datasets/qualify_oppositions.py`, and uploads both JSON
  reports.
- The latest recorded release qualification is the historical 0.1.0 report of 10 October 2026
  ([validation](../../../validation/README.md)). Later merged work (RM-001/011–013) recorded its
  own runs in RM-001 progress.
- Ad-hoc run on 2026-11-28 (unpinned Python 3.13.18; **not** a baseline): 173 passed, 1 failed
  (`tests/unit/test_math.py::test_independent_limited_deflection_equation_matches_standard`).
  `tests/unit/test_planet_centres_qualification.py` was not collected because `spiceypy` was
  missing. See the [RM-002 progress baseline](../progress.md).

## Scope and exclusions

In scope:

- Running the existing checks unchanged on the pinned environment, locally and/or through the
  existing workflows.
- Diagnosing the `test_math.py` failure. If it reproduces on the pinned environment and is a
  genuine defect, fix it in a separate, minimal `fix/` change with its own evidence. If it is
  caused only by the unsupported environment, record that.
- Recording results in RM-002 progress.

Out of scope: new features, numerical convention changes, workflow consolidation (a later
P1 story), the read-only application re-inventory (a later P1 story), the optional
physical-centre kernels (moved to the backlog by E05), performance work, publication and
deployment.

## Requirements

- Use exactly Python 3.12 and `requirements/development.lock`. Install the package with
  `--no-deps -e .`. Record `python --version` and `pip freeze` hashes or versions.
- Install DE442s only through `ariaephemeris install-data` (or `--source` with the same
  SHA-256). Record the verified SHA-256. Never commit the kernel or the generated reports.
- Treat a missing kernel, a skipped kernel test or an absent reference as **not run**,
  never as a pass.
- Tests that need the six optional physical-centre kernels may be skipped. List each skip and
  its reason; they are not part of the R1.0 barycentre scope (E05).
- Do not change tolerances, gates or tests to obtain a pass.

## Compatibility and operations

No API, schema, dataset or numerical change is expected. Any fix for the `test_math.py` finding
must preserve the documented deflection convention and pass the full qualification again.

## Acceptance criteria

- [ ] **Given** the pinned environment, **when** `ruff check .`, `ruff format --check .`, `mypy`,
      `python tools/audit.py` and `pytest -m 'not kernel'` run, **then** each result is recorded,
      with every failure either fixed or explained.
- [ ] **Given** a checksum-verified DE442s, **when** `ARIA_KERNEL=.artifacts/de442s.bsp pytest`,
      `qualify.py` and `qualify_oppositions.py` run, **then** all gates pass, and the reports
      record the kernel SHA-256, the versions and the per-body maxima.
- [ ] `python -m build` and `python tools/package_smoke.py` pass in a clean environment.
- [ ] The `test_math.py` finding is classified as an environment-only issue or a defect, with evidence.
- [ ] The RM-002 progress log contains the actual commands, results, skips, environment and
      commit, labelled as the R1.0 baseline.

## Validation

Run, on the pinned environment:

```bash
python -m pip install -r requirements/development.lock
python -m pip install --no-deps -e .
ruff check .
ruff format --check .
mypy
python tools/audit.py
pytest -m 'not kernel'
ariaephemeris install-data .artifacts
ARIA_KERNEL=.artifacts/de442s.bsp pytest
python tools/datasets/qualify.py --kernel .artifacts/de442s.bsp --output .artifacts/qualification.json
python tools/datasets/qualify_oppositions.py --kernel .artifacts/de442s.bsp --output .artifacts/oppositions.json
python -m build
python tools/package_smoke.py
```

If the local session cannot reach `naif.jpl.nasa.gov`, the owner may authorise a
`workflow_dispatch` of **Real kernel qualification** on the target commit. In that case, record
the run URL, the commit and the downloaded report artefacts. Sample agreement is not a
continuous error bound or a physical-accuracy guarantee.

## Delivery record

Branch: a `fix/` or `docs/` branch as appropriate (or the session's assigned branch). Update the
[prompt register](README.md) and [progress](../progress.md) with the commands, results and
PR. The story stays **In review** until the merge is verified, then becomes **Done**.
Completing this story alone does not complete RM-002-P1.
