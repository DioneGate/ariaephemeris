# RM-002 — Progress and evidence

[Epic and increments](README.md) · [Prompt register (stories)](prompts/README.md)

## Baseline — 2026-11-28

Repository: DioneGate/ariaephemeris. Inspected `main` at
[`0cbb394`](https://github.com/DioneGate/ariaephemeris/commit/0cbb394) (24 November 2026).
Package version 0.1.0. Recheck `main` before generating any story.

**Evidence class:** source and documentation inspection, plus one ad-hoc local test run
(described below). No real-kernel qualification, benchmark, service or deployment was run
for this baseline.

### Reusable foundations (from source and historical RM-001 records)

- Sun, Moon, Mercury, Venus and the Mars–Pluto system barycentres (default `reference`
  profile); an opt-in `planet-centres-v1` physical-centre profile using six external satellite
  SPKs (about 2.18 GB). See the [README](../../../README.md) and RM-001/002–003.
- Apparent and geometric positions; geocentric, heliocentric and topocentric origins; signed
  rates; batches; bounded ingress, aspect and station searches.
- Angles (ASC/MC) and Equal/Whole Sign cusps in `src/ariaephemeris/astrology/__init__.py`.
- Civil time with pinned tzdata 2026.6, an opt-in historical pre-1972 approximation, managed
  offline EOP, and bounded birth-time sampling (RM-001/011–013, merged).
- Historical qualification 0.1.0 (10 October 2026): DE442s, 1900–2100 TT, apparent direction
  maximum 4.794e-06″ against the matched reference. Warm ten-body chart median 77.4 ms;
  10-body × 10,000-epoch batch **67.63 s**. See [validation](../../validation/README.md).
- DE442s source coverage is 1849-12-26 to 2150-01-22 TDB (`resources/de442s.json`). It is
  qualified only for 1900–2100.

### Verified gaps for R1.0 (source inspection)

- There is no implementation of the mean or true lunar nodes, Lilith, Vertex, Part of Fortune,
  sect, angle rates, Placidus or other house systems, sidereal modes, or minor bodies. A grep
  of `src/` finds none of them.
- The bundled leap table expires on **28 June 2027**. After that date, strict UTC fails by
  design ([time policies](../../time-policies.md)).
- There is no service process. The CLI and library are the only entry points.
- The application integration is not started. Per the RM-001 capability matrix, the app has two
  independent SE consumers (chart and range) and a silent true-node → mean-node fallback.
- RM-001 decisions D02–D14 are Open. D01 was resolved as physical centres; RM-002 E05 proposes
  revisiting it for R1.0.

### Ad-hoc check (not a baseline pass)

On 2026-11-28, with **unpinned** Python 3.13.18 and packages installed outside
`requirements/development.lock`, `pytest -m 'not kernel'` gave 173 passed and 1 failed
(`tests/unit/test_math.py::test_independent_limited_deflection_equation_matches_standard`).
In addition, `tests/unit/test_planet_centres_qualification.py` could not be collected because
`spiceypy` was missing. This run does not meet the supported environment (Python 3.12, pinned
lock). Treat the failure as unverified until it is reproduced on the pinned environment in
RM-002-P1.

## Delivery log

| Date | Increment/story | Change and branch/PR/merge evidence | Validation | Deployment |
| --- | --- | --- | --- | --- |
| 2026-11-28 | RM-002 registration | Epic, increments, decisions and agile vocabulary recorded on branch `claude/youthful-fermat-k1vlpy` (planning documentation only) | Documentation only; no code changed | None |
| 2026-11-30 | RM-002 decisions | Owner resolved E03 (birth dates), E05 (barycentres for R1.0; physical centres to backlog) and E10 (service, now with interactive and batch lanes). Added increment P2b (Chiron) and a concrete E09 proposal. Verified that `jplephem==2.24` evaluates only SPK types 2/3, so Chiron needs a type-21 reader. | Documentation only; source inspection | None |
| 2026-11-30 | RM-002 decisions | Owner resolved E01 including Chiron (P2b in R1.0 scope). Clarified in E09 that data expiry degrades to the labelled modelled tier rather than failing. | Documentation only | None |
| 2026-11-30 | RM-002 decisions | Owner resolved E09: `best-available-v1` tiered time policy; twice-yearly refresh as an improvement, not a blocker. | Documentation only | None |
| 2026-11-30 | RM-002 decisions; RM-002/001 | Owner accepted all remaining suggestions: E02, E04, E06–E08 and E11–E20 resolved. All 20 decisions are now resolved. Generated story [RM-002/001](prompts/001-reproducible-green-baseline.md) (Ready, not started). | Documentation only | None |
| 2026-12-01 | RM-002/001 | Baseline replay delivered on `docs/rm-002-001-green-baseline` as [PR #21](https://github.com/DioneGate/ariaephemeris/pull/21); owner merged it into `main` at `efad436`. See the baseline section below. | Release-grade baseline passed: 237 tests (3 optional centre skips), seven qualification gates, opposition check, build and package smoke | None |
| 2026-12-01 | RM-002/001 → Done; RM-002/002 | Recorded the verified merge (RM-002/001 **Done**). Generated story [RM-002/002 lunar nodes and mean Lilith](prompts/002-lunar-nodes-and-mean-lilith.md) (Ready, not started). RM-002-P1 stays In progress: the application call inventory and the workflow consolidation remain. | Documentation only | None |
| 2026-12-14 | Backlog (competitive gap analysis) | Owner approved: P3 widened to eight house systems (E21), a browser runtime deferred with a revisit trigger (E22), and a no-birth-data-storage criterion added to P6 (E23). Long-range coverage and further house systems added to the post-1.0 backlog. | Documentation only | None |
| 2026-12-14 | RM-002/003 | Owner approved a public data-archive release for the pinned EOP file. This Claude session could not create it (GitHub HTTP 403: release creation not permitted for this session type). Generated story [RM-002/003](prompts/003-durable-eop-archive-and-ci.md) (Ready, for Codex): create or verify the release, restore from it in `eop012.yml` and `qualification.yml`, and run the civil-time launch tests in CI, where they are currently skipped. | Documentation only | None |

A roadmap-registration entry is planning administration, not increment delivery.

## Next action

RM-002/001 is Done (merged in PR #21 at `efad436`). The next bounded task is
[RM-002/002 lunar nodes and mean Lilith](prompts/002-lunar-nodes-and-mean-lilith.md), which is
Ready. RM-002-P1 remains In progress until the read-only application call inventory and the
workflow consolidation are delivered; neither blocks RM-002/002. Recording this plan does not
authorise implementation, application-repository changes, merge, publication or deployment.

## R1.0 baseline replay — RM-002/001, 1 December 2026

Engine baseline: [`45703f3`](https://github.com/DioneGate/ariaephemeris/commit/45703f3bef549086fe57a2707a26162a2cb8aa22),
including merged PR #20. The roadmap commits were carried forward from
`8322e5b` onto `docs/rm-002-001-green-baseline`. No engine source, qualification
gates, workflows or tests changed.

Linux x86_64, Python 3.12.14, `requirements/development.lock` SHA-256
`4e36222076a84b636ece16f2761500c2011265a4487ca53c6f030d3c7f491b98`;
`pip freeze --all` SHA-256
`d821a848fe9638e2ef040442537d025696ee4b0e684f37292bb913e7c23e076e`.
Pinned runtime: NumPy 2.5.3, PyERFA 2.0.1.5, jplephem 2.24, tzdata 2026.6.
Reference stack: Skyfield 1.55, SpiceyPy 8.2.0, SciPy 1.18.1.

| Command | Result |
| --- | --- |
| `python -m pip install -r requirements/development.lock` and `python -m pip install --no-deps -e .` | Passed |
| `ruff check .`, `ruff format --check .`, `mypy`, `python tools/audit.py` | Passed |
| `pytest -q -m 'not kernel'` | 179 passed, 61 deselected |
| `ariaephemeris install-data .artifacts/rm002-001 --source .artifacts/de442s.bsp` | Passed, DE442s SHA-256 `54d97562a5b094d298b1b8eafa5a2e17e3e010ce85e1a366d07f003ad159323c` |
| `ARIA_KERNEL=.artifacts/rm002-001/de442s.bsp ARIA_CIVIL_EOP=.artifacts/eop/finals2000A.all pytest -q -rs` | 237 passed, 3 optional centre tests skipped |
| `python tools/datasets/qualify_oppositions.py --kernel .artifacts/rm002-001/de442s.bsp --output .artifacts/rm002-001/oppositions.json` | Passed, 37 oppositions across 1900/2000/2099, maximum difference 0.04112 s |
| `python -m build` and `ARIA_KERNEL=.artifacts/rm002-001/de442s.bsp python tools/package_smoke.py` | Passed, clean wheel and sdist installs, licence payload and CLI smoke checks |

The three skips were one six-centre integration case without `ARIA_CENTRES_DIR`
and two single-centre cases without `ARIA_CENTRE_BODY` / `ARIA_CENTRE_KERNEL`.
E05 excludes these kernels from the R1.0 barycentre baseline.

The earlier unpinned deflection failure is non-reproducible on the supported
environment. The independent equation's maximum component residual was
`6.11e-15` against the existing `1e-13` tolerance. The historical run did not
record enough package detail to isolate the cause of that historical result.
The pinned run also collected the previously unavailable SpiceyPy tests.

The full suite used the original pinned Bulletin A snapshot for the civil launch
tests, SHA-256 `9f01acb5a8b50465913ad423212d409f309e4a7b9401197a52fe258304417fb0`.
The supplementary opposition report SHA-256 was
`068a3a6f1e0a7f0102f4b4be9b20e55b424444450c4e194c5c41f018bc20f1fb`.

The full primary qualification command was
`python tools/datasets/qualify.py --kernel .artifacts/rm002-001/de442s.bsp --output .artifacts/rm002-001/qualification.json`.
All seven gates passed across 4,712 epochs per body and 643 events in 36
declared windows. Maximum matched apparent direction difference was
4.794e-06 arcsec and maximum event timing difference was 0.04148 s. The
generated report contains each body's maxima. Report SHA-256:
`c4fec5872a92eb59445e5e9d8263ab8c5e95e9ec4fc2408106d385e364b6ef32`. These are measured sample comparisons.

RM-002/001 is In review. P1 remains In progress.

**Merge record (1 December 2026):** the owner merged PR #21 into `main` as merge commit
`efad436` (branch commit `4052777`). No engine source changed in the merge. RM-002/001 is now
Done. RM-002-P1 remains In progress.

## RM-002/002 lunar nodes and mean Lilith — 1 December 2026

Implementation commit `0ce665f` (README example formatting follow-up `fd37123`), on top of
the PR #22 roadmap commits over `main` at `efad436`. Linux x86_64, Python 3.12.3 (uv-managed
virtual environment), `requirements/development.lock` SHA-256
`4e36222076a84b636ece16f2761500c2011265a4487ca53c6f030d3c7f491b98`; NumPy 2.5.3,
PyERFA 2.0.1.5, jplephem 2.24. DE442s installed by `ariaephemeris install-data`, SHA-256
`54d97562a5b094d298b1b8eafa5a2e17e3e010ce85e1a366d07f003ad159323c`.

**Delivered:** five points (`north_node_mean`, `south_node_mean`, `north_node_true`,
`south_node_true`, `black_moon_lilith_mean`) in `src/ariaephemeris/points/`. They are available
through positions, batches, charts (signs and houses) and the CLI. The change also adds v2
request and result schemas, 224 frozen JPL Horizons lunar osculating-element cases in
`data/fixtures/horizons/lunar-nodes/` (acquired 1 December 2026 by
`tools/datasets/acquire_lunar_node_fixtures.py`, fixture SHA-256
`d6b4e991bf68c72164063f554bd1d96075fc6a2cac3fe2affe0d9496aea4670d`), and
`tools/datasets/qualify_points.py`. Birth-time analysis explicitly rejects points.

All commands below ran on commit `0ce665f`:

| Command | Result |
| --- | --- |
| `ruff check .`, `mypy`, `python tools/audit.py` | Passed |
| `ruff format --check .` | One file (a README code example) needed formatting; fixed in `fd37123` and re-checked: passed |
| `pytest -q -m 'not kernel'` | 187 passed, 75 deselected |
| `ARIA_KERNEL=.artifacts/de442s.bsp ARIA_CIVIL_EOP=<pinned Bulletin A snapshot> pytest -q -rs` | 259 passed, 3 optional centre tests skipped |
| `python tools/datasets/qualify.py --kernel .artifacts/de442s.bsp --output …/qualification.json` | Passed, all seven gates (9 min 36 s); report SHA-256 `b7df970a3a6ca8cae7b619cf3a01b0a89fc5c551107bce907e6a3dd360ec0843` |
| `python tools/datasets/qualify_oppositions.py --kernel .artifacts/de442s.bsp --output …/oppositions.json` | Passed; report SHA-256 `068a3a6f1e0a7f0102f4b4be9b20e55b424444450c4e194c5c41f018bc20f1fb`, identical to the RM-002/001 baseline |
| `python tools/datasets/qualify_points.py --kernel .artifacts/de442s.bsp --output …/points.json` | Passed, all eight point gates; report SHA-256 `55a0ac10a3cfba28bb8d202d9b677200f5655c8d74e74888bf8a62a351b50f9d`, committed as [`docs/validation/lunar-points-002.json`](../../validation/lunar-points-002.json) |
| `python -m build` and `ARIA_KERNEL=.artifacts/de442s.bsp python tools/package_smoke.py` | Passed |

Point gates (measured maximum / limit): mean points versus the IERS 2010 text 3.07e-10° / 1e-9°;
mean rates versus the analytic derivative 9.9e-8 / 1e-6 °/day; south versus north + 180°
5.7e-14° / 1e-12°; scalar versus batch 0 / 1e-12°; true node versus an independent jplephem
implementation 2.0e-11° / 1e-9°; true-node rate 4.0e-7 / 1e-4 °/day; mean rates in other frames
9.4e-8 / 1e-6 °/day; true node versus Horizons in Horizons' J2000 ecliptic 0.00026″ / 1″
(0.00018″ at the 24 station cases). Not gated: Meeus differences of up to 0.13″ (node) and
0.36″ (apogee); the unconverted engine `ecliptic_j2000` versus Horizons difference of 0.47″ is
the IAU 2006 versus IAU76 ecliptic convention.

The first point-qualification run failed the south-node gate (5.7e-11°) because south rates
were differentiated separately. South nodes are now derived exactly from their north node.
The gate was not relaxed.

**Earth-orientation data note:** `ariaephemeris install-eop` can no longer reproduce the pinned
snapshot from its live USNO URL (`DATA_INTEGRITY_ERROR`, size mismatch), as designed. The
exact original (SHA-256 `9f01acb5a8b50465913ad423212d409f309e4a7b9401197a52fe258304417fb0`) was
restored from the CI artefact `eop-original-v1` and installed with `--source`. That artefact has
finite retention, so the original needs a durable archive.

RM-002/002 is In review in [PR #23](https://github.com/DioneGate/ariaephemeris/pull/23).

**CI note (5 December 2026):** the two automatic `eop012.yml` runs on PR #23 failed before any
test ran. Both pinned-data caches had expired, the artefact-restore step runs only on manual
dispatch, and `install-eop` correctly refused the changed live USNO file. A manual dispatch on
the PR head `fb66082` with `source_artifact_run_id=44876605458` (run
[47496229647](https://github.com/DioneGate/ariaephemeris/actions/runs/47496229647)) restored the
exact pinned original and passed: 24 tests, and `qualify_eop.py` passed. The same run uploaded a
fresh `eop-original-v1` artefact, which expires on 5 March 2027. All other PR #23 checks passed,
including the real-kernel qualification.

**Merge record (5 December 2026):** the owner merged PR #23 into `main` as `a46c3e2`.
RM-002/002 is Done. RM-002-P2 remains In progress until RM-002/004 (angle rates, DSC/IC, Vertex,
sect, Part of Fortune) is delivered. RM-002-P2 remains Planned;
RM-002/003 (angles, Vertex, sect, Fortune) has not been generated.

## RM-002/004 chart angles, Vertex, sect and Part of Fortune — 14 December 2026

Implemented by Claude at the owner's request. Implementation commit `69574fb` on
`claude/youthful-fermat-k1vlpy`, on top of `main` at `4f7d059` plus the PR #25 story commit.
Python 3.12.3, `requirements/development.lock` SHA-256 `4e36222076a8…7c491b98`, DE442s SHA-256
`54d97562…323c`, pinned EOP snapshot SHA-256 `9f01acb5…7fb0` (restored from CI artefact).

**Delivered:**
- **Chart points:** `asc`, `mc`, `dsc`, `ic`, `vertex`, `antivertex`, `part_of_fortune` and
  `part_of_fortune_day`, through `chart()`, the CLI and the extended v2 chart schemas.
- **Sect** recorded in the chart metadata.
- **New code:** `astrology.vertex` and `astrology.solar_altitude`.
- **Tools and tests:** `tools/datasets/qualify_chart_points.py`, 11 unit tests and 12
  integration tests.

All commands below ran on commit `69574fb`:

| Command | Result |
| --- | --- |
| `ruff check .`, `ruff format --check .`, `mypy`, `python tools/audit.py` | Passed |
| `pytest -q -m 'not kernel'` | 198 passed |
| `ARIA_KERNEL=… ARIA_CIVIL_EOP=… pytest -q -rs` | 282 passed, 3 optional physical-centre skips |
| `tools/datasets/qualify.py` | Passed, all seven gates (9 min 52 s); report SHA-256 `93eddffa075f17dd9b7b60d557f62df2ee3ebb8e1598f8bf8d9fc4db5e4972fc` |
| `tools/datasets/qualify_oppositions.py` | Passed; report `068a3a6f…` (unchanged from the baseline) |
| `tools/datasets/qualify_points.py` | Passed; report `55a0ac10…` (unchanged from RM-002/002) |
| `tools/datasets/qualify_chart_points.py` | Passed, all seven chart-point gates; report `3563c709…`, committed as [`docs/validation/chart-points-004.json`](../../validation/chart-points-004.json) |
| `python -m build`, `tools/package_smoke.py` | Passed |

Chart-point gates (measured maximum against limit):
- ASC and MC against the textbook closed forms: 2.3e-13° / 1e-9°.
- Vertex against the co-latitude identity: 1.4e-13° / 1e-9°.
- Angle rates against an independent 0.0864 s central difference: 5.7e-5 / 1e-3 °/day.
- Antipodes: 5.7e-14° / 1e-12°.
- Fortune against its formula: 1.1e-13° / 1e-12°.
- Sun altitude against Skyfield: 0.0025° / 0.01°.
- Sect mismatches outside ±0.01°: 0.

**Findings during implementation:**
- The first reference used the textbook Ascendant formula without its sign, and so returned
  the Descendant. That formula also selects the setting point beyond the polar circles. The
  reference now selects the rising point explicitly; this was a reference correction, not an
  engine change.
- The engine's first angle-rate step (0.001 day) failed the rate gate by 0.0017 °/day at −66°
  latitude, where the Ascendant exceeded 12,500 °/day. The step was refined to 0.00001 day;
  the gate was not relaxed.

RM-002/004 is In review in [PR #26](https://github.com/DioneGate/ariaephemeris/pull/26).
