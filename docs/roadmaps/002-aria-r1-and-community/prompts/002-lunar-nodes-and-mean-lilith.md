# RM-002/002 — Lunar nodes and mean Lilith

| Field | Value |
| --- | --- |
| Roadmap / increment | [RM-002](../README.md) / RM-002-P2 (chart points) |
| Type | Story · evidence tier **Pilot-grade** to merge; release-grade in RM-002-P9 |
| Generated/reviewed | 2026-12-01 |
| Baseline | `main` at `efad436` (PR #21 merged), engine source unchanged since `45703f3`; recheck before starting |
| Authority | Owner requested the story. Implementation, merge and any workflow dispatch need explicit owner authorisation in the implementing session |
| Dependencies | RM-002/001 Done (green baseline); decisions E01, E04, E07, E12, E14 resolved |

The prompt register owns delivery status. Revalidate current `main` before coding, preserve
newer changes, and follow [AGENTS.md](../../../../AGENTS.md) and the session's authority. This is
the first of two RM-002-P2 stories. Angle rates, DSC/IC outputs, Vertex, sect and Part of Fortune
follow in a separate story (RM-002/003), generated when requested.

## Story

> **As** an astrologer using Aria Galaxy, **I want** the mean and true lunar nodes, both south
> nodes and mean Black Moon Lilith in my chart, with their speeds, **so that** the chart shows the
> points I see today, calculated by Aria Ephemeris and labelled with exactly how they are defined.

## Objective and expected behaviour

Add five calculated **points** to the engine: `north_node_mean`, `south_node_mean`,
`north_node_true`, `south_node_true` and `black_moon_lilith_mean`. These IDs match the Aria Galaxy
canonical registry (RM-001 capability matrix). Each point returns its tropical ecliptic longitude
and latitude, its signed longitude rate in degrees per TT day, its motion, and a definition version.
Points are available through the Python API, the CLI and versioned JSON schemas, for single
instants and batches, and inside charts. Requests that omit points behave exactly as before.

## Verified current state

- `src/ariaephemeris/models.py` defines `BODY_IDS` (Sun, Moon, Mercury, Venus, Earth, the Mars–Pluto
  system barycentres) and `BodyPosition`, which carries a NAIF `target_id`, distance and an
  ICRS vector. None of the five points exists anywhere in `src/` (inspected at `efad436`).
- `src/ariaephemeris/engine.py` `_positions` produces geocentric/topocentric apparent or
  geometric positions with five-point rates. `chart()` combines positions with angles, cusps,
  house membership, signs and basic aspects.
- Frames ([conventions](../../../conventions.md)): the default output frame is
  `true_ecliptic_of_date` (pnm06a, then true obliquity). `mean_ecliptic_of_date` uses ecm06(TT),
  and `ecliptic_j2000` uses ecm06 at J2000.
- `schemas/position-request-v1.json`, `positions-result-v1.json` and `chart-request-v1.json` set
  `additionalProperties: false`. A new request field therefore needs new schema versions.
- The pinned PyERFA 2.0.1.5 provides the IERS Conventions 2003 fundamental arguments
  `erfa.faom03` (Ω, mean longitude of the Moon's ascending node), `erfa.fal03` (l, Moon's mean
  anomaly) and `erfa.faf03` (F = L − Ω), from Simon et al. (1994).
- The R1.0 baseline (RM-002/001, [progress](../progress.md)) passed on the pinned environment:
  237 tests, all seven qualification gates.

## Scope and exclusions

In scope: the five points; their Python, CLI and JSON exposure; chart integration (sign and house
membership); documentation; tests and pilot-grade qualification.

Out of scope: angle rates, DSC/IC outputs, Vertex, sect and Part of Fortune (RM-002/003);
osculating ("true") Lilith and interpolated apogees; aspects involving points (the application
owns aspect policy, so the engine's basic `aspects` stays planets-only); event searches for points;
birth-time sampling of points; physical planet-centre profiles; application changes.

## Requirements

### Definitions (record each as a versioned definition string in every result)

1. **`north_node_mean`, definition `mean-node-iers2003-v1`.** Ω = `erfa.faom03(t)`, with `t` in
   Julian centuries of TDB since J2000.0. Ω is measured on the **mean ecliptic from the mean
   equinox of date**. Build the unit vector at longitude Ω and latitude 0 in the mean ecliptic of
   date, then express it in the requested output frame using the engine's existing frame
   rotations. Do **not** add nutation by hand. The latitude is whatever the transformation
   gives: near zero, and never forced to 0 in frames other than `mean_ecliptic_of_date`.
2. **`black_moon_lilith_mean`, definition `mean-apogee-iers2003-v1`.** The mean longitude of the
   lunar perigee is ϖ = L − l = (F + Ω) − l, all from the ERFA functions above. Mean apogee = ϖ + 180°,
   on the mean ecliptic of date, transformed like the mean node.
3. **`north_node_true`, definition `true-node-osculating-geocentric-v1`.** The ascending node of
   the instantaneous geocentric orbit of the Moon. Take the **geometric** geocentric Moon state
   (Moon minus Earth, DE442s, TDB, ICRS) at the requested instant; no light-time, deflection or
   aberration. Compute **h** = **r** × **v** and rotate **h** into the requested ecliptic frame. The
   node direction is **n** = **ẑ** × **h** (the frame's ecliptic pole crossed with **h**), and its
   longitude is atan2(nᵧ, nₓ). The latitude is 0 by definition in that frame. Only the direction of
   **h** matters, so no gravitational parameter is involved.
4. **South nodes, definitions `south-node-mean-v1` and `south-node-true-v1`.** The corresponding
   north node + 180°, with latitude negated and the same rate.
5. **Origin.** Nodes and Lilith are geocentric by definition. For topocentric requests and charts,
   return the geocentric values and record `point_origin: "geocentric"` in the metadata. Never apply
   parallax silently. Heliocentric requests for points fail with `INVALID_REQUEST`.
6. **Position mode.** Points ignore apparent/geometric selection. Record `position_mode:
   "definition"` per point, so they are never mistaken for apparent bodies.
7. **Rates.** For the mean points, use the analytic derivative of the IERS polynomials (degrees per
   TT day), or a central difference of the same functions with a documented step whose truncation
   error is shown to be below 1e-9 °/day. For the true node, use a central difference of the full
   function (including frame rotation) with a documented step and error estimate. Classify
   `motion` with the request's `stationary_band_deg_day`, as for bodies. The mean node and mean
   apogee are never stationary; the true node can be.
8. **Circular handling.** Longitudes are in [0, 360). Finite differences unwrap across 0°/360°.

### API and contracts

- Add `points: tuple[str, ...] = ()` to `PositionRequest`. An empty tuple keeps today's behaviour
  and output byte-for-byte (apart from fields that already vary, such as timing).
- Add a `PointPosition` result type: `point`, `definition`, `longitude_deg`, `latitude_deg`,
  `longitude_rate_deg_day`, `motion`, `frame`, `point_origin`, `position_mode`. It has no NAIF
  target ID, distance or ICRS vector. Do not fabricate them.
- `PositionsResult` and `ChartResult` gain a `points` tuple (default empty). Charts add each point
  to `signs` and `houses` using the existing functions. Angle-dependent behaviour is unchanged.
- **Schemas:** add `position-request-v2`, `positions-result-v2`, `chart-request-v2` and
  `chart-result-v2`. They are identical to v1 plus `points`. Keep v1 files and v1 validation
  unchanged. The CLI selects v2 only when a request contains `points`.
- **Unknown points:** an unknown point ID fails the whole request with `INVALID_REQUEST`, naming
  the ID. There is no partial result.
- **Time and coverage:** use the same time resolution, strictness, quality metadata and
  1900–2100 TT coverage checks as bodies. The true node needs DE442s coverage. The mean points
  must be rejected outside the qualified interval too: they must not quietly extrapolate.
- **Approximate or unknown birth time (E04):** points depend on time but not on location, so they
  are returned like planets, with the same time-quality metadata. Their house membership follows
  the existing precise-chart guards.
- **Batches:** `positions_batch` returns points for every epoch. Scalar and batch results must agree.

## Compatibility and operations

Additive only. v1 schemas, default requests and existing numerical results are unchanged.
There is no new runtime dependency and no new dataset. Cache identity (for the later service)
must include the point definition versions. Update `docs/conventions.md` (definitions, frames,
origin, rates), `docs/algorithms/README.md` (provenance: IERS Conventions 2003/2010 and Simon et
al. 1994 for the mean elements; the vector derivation for the osculating node), the README
capability list and the CHANGELOG.

## Acceptance criteria

- [ ] **Given** a request without `points`, **when** any existing operation runs, **then** the
      output is unchanged, v1 validation passes, and the full existing suite passes.
- [ ] **Given** each of the five point IDs, **when** positions, batch and chart requests run,
      **then** the results carry the definition, frame, origin and position mode above, and scalar
      and batch results agree to 1e-12°.
- [ ] Each south node is its north node + 180° (mod 360) with equal rate, to 1e-12°.
- [ ] **Mean points:** a second implementation of the published IERS 2010 polynomials (equations
      5.43, written from the Conventions text, not from ERFA) agrees with the engine to ≤ 1e-9° in
      `mean_ecliptic_of_date` over 1900–2100. Differences against the independent Meeus
      (*Astronomical Algorithms*, 2nd ed.) mean-node and mean-perigee formulas are **reported**,
      not gated, because they come from a different lunar theory.
- [ ] **True node:** agrees with independent JPL Horizons osculating elements (Moon about Earth,
      `OM`, ecliptic and mean equinox of J2000) in the `ecliptic_j2000` frame to ≤ 1 arcsecond at
      no fewer than 200 frozen epochs over 1900–2100, including at least 20 epochs near true-node
      stations. Horizons fixtures are acquired once, checksummed and frozen, following the existing
      WP5.1 pattern (`tools/datasets/acquire_horizons_fixtures.py`). Record the DE441/DE442 source
      difference as a known model difference. Compare under Horizons' documented reference-plane
      convention (its J2000 ecliptic and obliquity), not the engine's IAU 2006 `ecliptic_j2000`.
      At the Moon's inclination of about 5°, an obliquity difference of about 0.04″ alone moves
      the node by roughly 0.5″. Convention differences must not be reported as numerical defects.
- [ ] Rates agree with an independent central difference to ≤ 1e-6 °/day (mean points) and
      ≤ 1e-4 °/day (true node), with no sign mismatch outside the stationary band.
- [ ] Unknown points, heliocentric origin, out-of-range dates and missing kernel coverage fail
      with structured errors. Points never return 0° placeholders.
- [ ] Docs, CHANGELOG and the new schemas are updated. The non-kernel and real-kernel suites,
      the primary qualification and the opposition check pass unchanged.

## Validation

On the pinned Python 3.12 environment:

```bash
ruff check .
ruff format --check .
mypy
python tools/audit.py
pytest -m 'not kernel'
ARIA_KERNEL=.artifacts/de442s.bsp pytest
python tools/datasets/qualify.py --kernel .artifacts/de442s.bsp --output .artifacts/qualification.json
python tools/datasets/qualify_oppositions.py --kernel .artifacts/de442s.bsp --output .artifacts/oppositions.json
python -m build
python tools/package_smoke.py
```

Add a dedicated point-qualification script (for example `tools/datasets/qualify_points.py`) that
produces a JSON report with source hashes, epoch policy, per-point maxima and the Meeus
diagnostics. Record its command and report SHA-256. Sample agreement is not a continuous error
bound. A Horizons comparison measures agreement with JPL's implementation, not absolute physical
accuracy.

## Delivery record

Branch `feature/rm-002-002-lunar-points` (or the session's assigned branch). Update the
[prompt register](README.md) and [progress](../progress.md) with commands, results, report
hashes and the PR. Stay **In review** until merge is verified; **Done** after acceptance and merge.
This story alone does not complete RM-002-P2.
