# RM-002/004 — Chart angles with rates, Vertex, sect and Part of Fortune

| Field | Value |
| --- | --- |
| Roadmap / increment | [RM-002](../README.md) / RM-002-P2 (chart points, second and last story) |
| Type | Story · evidence tier **Pilot-grade** to merge; release-grade in RM-002-P9 |
| Generated/reviewed | 2026-12-14 |
| Baseline | `main` at `4f7d059` (PR #24 merged); recheck before starting |
| Authority | Owner asked Claude to implement this story (14 Dec 2026). Merge needs owner authorisation |
| Dependencies | RM-002/002 Done (points framework, v2 schemas); decisions E01, E04, E07, E08, E12 |

The prompt register owns delivery status. Follow [AGENTS.md](../../../../AGENTS.md).

## Story

> **As** an astrologer using Aria Galaxy, **I want** my chart's ASC, MC, DSC and IC with their
> speeds, plus the Vertex, the chart's sect and the Part of Fortune, **so that** every default
> chart point except Chiron comes from Aria Ephemeris, each labelled with its exact definition.

## Verified current state

- `src/ariaephemeris/astrology/__init__.py` `angles()` returns ASC, MC, DSC and IC (DSC and IC
  are antipodes) in the true ecliptic of date. It uses GST06A plus east longitude, geodetic
  latitude and true obliquity, requires a specified time and UT1, and raises `HOUSE_UNDEFINED`
  at the poles and in degenerate cases. There are no angle rates, Vertex, sect or Fortune.
- RM-002/002 added `PositionRequest.points`, `PointPosition`, `src/ariaephemeris/points/` and
  the v2 schemas. Lunar points are geocentric and available in positions, batches and charts.
- Numerical check (14 Dec 2026): a vector Vertex (the western intersection of the prime vertical
  with the ecliptic) agrees with the Ascendant formula evaluated at the same-sign co-latitude
  and the sidereal angle plus 180° to 2.3e-13° over 2,000 random cases. These are two
  independent derivations.

## Scope and exclusions

In scope: eight chart-only points (`asc`, `mc`, `dsc`, `ic`, `vertex`, `antivertex`,
`part_of_fortune`, `part_of_fortune_day`) with signed rates; sect; extensions to the v2 schemas;
docs; tests; and a qualification script.

Out of scope: batch or time-series charts; house systems (RM-002-P3); aspects to points (the
application owns aspect policy); other Arabic parts; refraction-based or visible sunrise sect.

## Requirements

### Definitions (versioned in every result)

| Point | Definition ID | Definition |
| --- | --- | --- |
| `asc`, `dsc`, `mc`, `ic` | `angle-horizon-ecliptic-v1` | The existing `angles()` values, unchanged |
| `vertex` | `vertex-prime-vertical-west-v1` | The intersection of the prime vertical (the great circle through the zenith and the east and west points, whose pole is the north point of the horizon) with the ecliptic, on the western side. In true equatorial axes, with zenith z = (cosφ cosθ, cosφ sinθ, sinφ), north point n = (−sinφ cosθ, −sinφ sinθ, cosφ), east point e = (−sinθ, cosθ, 0) and ecliptic pole k = (0, −sinε, cosε): d = n × k, negated if d·e > 0; λ = atan2(d_y cosε + d_z sinε, d_x). |
| `antivertex` | `antivertex-v1` | Vertex + 180° |
| `part_of_fortune` | `fortune-sect-v1` | Day: ASC + Moon − Sun. Night: ASC + Sun − Moon. Sect as defined below |
| `part_of_fortune_day` | `fortune-day-formula-v1` | ASC + Moon − Sun, regardless of sect (the application's "always-day" option) |

**Sect, `sect-solar-altitude-v1`:** the altitude of the chart's Sun direction (its apparent or
geometric mode, as requested, using the true equator of date) above the observer's
astronomical horizon. There is no refraction, parallax or semidiameter: h = asin(sinφ sinδ +
cosφ cosδ cos(θ − α)). The chart is **day** if h > 0 and **night** otherwise. Record the sect,
h and the definition in the chart metadata.

**Rates.**
- **Angles, Vertex and Antivertex:** a five-point centred difference shifting UT1 with TT
  (`earth_rotation=True`), with **h = 0.00001 day (0.864 s)**. The body pipeline's 0.001-day
  step was first tried and failed the rate gate: near the polar circles the Ascendant can exceed
  10,000 °/day, where that step's truncation error reached 0.0017 °/day. With the finer step,
  truncation is about 1e-7 °/day there and rounding about 1e-8. DSC, IC and Antivertex share
  the exact rate of their primary angle.
- **Fortune:** the exact linear combination of the ASC rate and the Sun and Moon rates, within
  the current sect. Record that Fortune jumps at sect changes, where the rate is not defined.
- Classify `motion` as for other points.

**Frame and origin.** Chart points exist only in `true_ecliptic_of_date`. Any other frame
returns `UNSUPPORTED_FRAME`. `point_origin` is `"observer"`; `position_mode` is `"definition"`.

### Contracts

- Chart points are accepted only by `chart()`. In `positions` or batches they fail with
  `INVALID_REQUEST`, naming `chart()`.
- They appear in `ChartResult.positions.points`, after any lunar points. Their signs and house
  membership are added to the chart.
- If the chart does not request the Sun and Moon, Fortune computes them internally with the
  chart's settings. They are not added to the bodies list.
- Requests without chart points are unchanged.
- v2 schemas: extend `chart-request-v2`'s point list and `positions-result-v2`/`chart-result-v2`
  (point IDs, definitions, `point_origin` ∈ {geocentric, observer}). `position-request-v2` is
  unchanged.
- **Failures:**
  - A time that is not specified (E04) fails with `TIME_DATA_UNAVAILABLE`.
  - Poles, a degenerate horizon or Vertex intersection, or an ecliptic passing through the
    zenith so that the Vertex side is undefined: `HOUSE_UNDEFINED`, with a reason.
  - The whole chart fails. There are no 0° placeholders.

## Acceptance criteria

- [ ] **Given** a chart without chart points, **then** its output is unchanged and v1-valid.
- [ ] **Given** all eight chart points, **then** each carries its definition, frame, origin and
      rate; `dsc`/`ic`/`antivertex` are exact antipodes with equal rates; and the result
      validates against `chart-result-v2`.
- [ ] **Vertex** matches the independent co-latitude identity to ≤ 1e-9° over a latitude grid
      (±66.5°) and 1900–2100 times.
- [ ] **Angle and Vertex rates** agree with an independent two-point central difference to
      ≤ 1e-3 °/day (relative to rates of hundreds of degrees per day).
- [ ] **Fortune** equals its formula from the chart's own ASC, Sun and Moon to ≤ 1e-12°, and its
      rate equals the stated combination.
- [ ] **Sect** agrees with an independent Skyfield altitude (airless, apparent Sun) away from
      |h| < 0.01°, and h agrees to ≤ 0.01°.
- [ ] Failure cases return their documented codes. The existing suites, the primary
      qualification, the opposition check and the RM-002/002 point qualification still pass.

## Validation

The standard checks (ruff, format, mypy, audit, fast and real-kernel pytest, `qualify.py`,
`qualify_oppositions.py`, `qualify_points.py`, build, package smoke), plus a new
`tools/datasets/qualify_chart_points.py` whose report is committed under `docs/validation/`.
These are sample comparisons, not continuous bounds or absolute physical accuracy. The angles
depend on the supplied UT1/ΔT and on civil-time accuracy.

## Delivery record

Update the [prompt register](README.md) and [progress](../progress.md). Stay **In review** until
merge is verified. This story completes RM-002-P2's scope when merged.
