# RM-002/003 — Durable Earth-orientation archive and CI restore

| Field | Value |
| --- | --- |
| Roadmap / increment | [RM-002](../README.md) / RM-002-P1 (Sprint 0, CI tidy-up) |
| Type | Story · evidence tier **Pilot-grade** (CI and data operations; no numerical change) |
| Generated/reviewed | 2026-12-14 |
| Baseline | `main` at `a46c3e2`, or later; recheck before starting |
| Authority | Owner approved a **public** GitHub data-archive release for the pinned EOP file (14 Dec 2026). Implementation and merge need the usual authorisation; the release step is authorised as specified below |
| Dependencies | RM-002/002 Done; decision E16 (data provenance) |

The prompt register owns delivery status. Follow [AGENTS.md](../../../../AGENTS.md).

## Story

> **As** the maintainer, **I want** CI to restore the exact pinned Earth-orientation file from a
> permanent archive, **so that** every PR touching the engine runs the Earth-orientation and
> civil-time checks green without the live USNO file, and nothing depends on expiring CI
> artefacts or caches.

## Verified current state (14 December 2026)

- `src/ariaephemeris/resources/eop-v1.json` pins dataset `iers-usno-finals2000a-20261120-v1`
  (`finals2000A.all`, SHA-256 `9f01acb5a8b50465913ad423212d409f309e4a7b9401197a52fe258304417fb0`,
  3,779,176 bytes). `ariaephemeris install-eop` with no `--source` downloads the live USNO file,
  which has changed since it was pinned. It now fails correctly with `DATA_INTEGRITY_ERROR`
  ("EOP download exceeds pinned size").
- `.github/workflows/eop012.yml` restores from a GitHub cache, or from the artefact
  `eop-original-v1` **only on manual dispatch** (`source_artifact_run_id`). On PR #23 both caches
  had expired, so the automatic runs failed. A manual run with the artefact passed
  ([47496229647](https://github.com/DioneGate/ariaephemeris/actions/runs/47496229647)).
- The only copies of the original are CI artefacts. The newest (`eop-original-v1`, ID
  `15923026786` in run 47496229647) expires on **5 March 2027**.
- `.github/workflows/qualification.yml` never sets `ARIA_CIVIL_EOP`, so
  `tests/integration/test_civil_launch_coverage.py` is **skipped in CI**. It has only been
  exercised in local runs (RM-002/001, RM-002/002).
- This Claude session cannot create releases (GitHub returned HTTP 403 for this session type).

## Scope and exclusions

In scope: the data-archive release; restoring from it in `eop012.yml` and
`qualification.yml`; running the civil-time launch tests in CI; documentation.

Out of scope: changing the pinned dataset or its manifest; any EOP refresh to a newer snapshot
(that is the E09 operations work in RM-002-P4); engine or numerical changes; other workflow
consolidation.

## Requirements

### 1. Data-archive release (authorised, public)

Create it if it does not exist yet; if the owner has already created it, verify it.

- **Tag:** `data-eop-iers-usno-finals2000a-20261120-v1`, on `main`.
- **Title:** `Data archive: IERS/USNO finals2000A Earth orientation, 2026-11-20 (v1)`.
- Mark it as a **pre-release**, never "latest". It is a data archive, not a software release.
- **Assets:** `iers-usno-finals2000a-20261120-v1.all` (byte-identical to the pinned original) and
  `SHA256SUMS`.
- **Obtain the file** by downloading artefact `eop-original-v1` from run `47496229647`. Verify
  SHA-256 `9f01acb5…7fb0` and the size 3,779,176 bytes **before** uploading. Never upload a fresh
  USNO download.
- **Release body:** the provenance table (file, SHA-256, size, upstream URL, format URL, acquired
  2026-11-20, series), the install command, and the acknowledgement "Data provided by the IERS
  Rapid Service/Prediction Centre at the U.S. Naval Observatory. No endorsement by USNO or IERS
  is implied."

### 2. CI restore

- Add a reusable step, for example a composite action or a small script under
  `tools/datasets/`, that:
  1. downloads the release asset using the workflow token (`contents: read`);
  2. verifies the SHA-256 against `src/ariaephemeris/resources/eop-v1.json`, **not** against a
     value hard-coded in the workflow;
  3. runs `ariaephemeris install-eop .artifacts/eop --source <file>`.
  Any mismatch or a missing asset fails the job with a clear message. The step **never** falls
  back to the live USNO URL.
- `eop012.yml` uses this step on every trigger. Keep the cache as an optimisation only. Remove
  the artefact-dispatch input, or keep it only as an explicitly secondary option.
- `qualification.yml` uses the same step and sets `ARIA_CIVIL_EOP` for the full `pytest` run, so
  the civil-time launch tests run in CI.

### 3. Documentation

- `docs/managed-eop.md`: the archive location, the restore command, the rule that installs
  always come from the pinned archive, and how a future snapshot gets its own new release.
- `docs/roadmaps/002-aria-r1-and-community/progress.md`: evidence, including the release URL and
  the asset digests.

## Compatibility and operations

No runtime or API change. CI no longer depends on USNO availability or on artefact retention.
A future EOP refresh creates a new dataset ID, a new manifest and a new release. Existing
releases are never edited or replaced.

## Acceptance criteria

- [ ] **Given** the release exists, **when** its asset is downloaded, **then** its SHA-256 is
      `9f01acb5…7fb0`, its size is 3,779,176 bytes, and the release is a pre-release that is
      not marked latest.
- [ ] **Given** a cold cache, **when** a `pull_request` run of `eop012.yml` executes, **then** it
      restores from the release and passes, and the log shows no request to `maia.usno.navy.mil`.
- [ ] **Given** a deliberately wrong expected digest (a test or a dry run), **when** the restore
      step runs, **then** it fails and does not fall back.
- [ ] `qualification.yml` runs `tests/integration/test_civil_launch_coverage.py` with
      `ARIA_CIVIL_EOP` set, and it **passes, not skips**. Record the job log line.
- [ ] Docs are updated. All existing CI checks are green on the PR.

## Validation

Locally: `ruff check .`, `ruff format --check .`, `mypy`, `python tools/audit.py`,
`pytest -m 'not kernel'`. Running a workflow linter (for example `actionlint`), if available,
is optional. The PR's own CI runs are the main evidence, because this PR edits both workflows
and so triggers them. Record the run URLs, the cold-cache evidence and the
civil-launch test result.

## Delivery record

Branch `fix/rm-002-003-eop-archive` (or the session's assigned branch). Update the
[prompt register](README.md) and [progress](../progress.md). Stay **In review** until merge is
verified. This story contributes to RM-002-P1's CI tidy-up; it does not complete P1.
