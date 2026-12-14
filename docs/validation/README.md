# Release 0.1.0 validation

**Status: passed · 10 October 2026.** The [machine-readable report](qualification-0.1.0.json) records exact versions, source hash, seeded sample policy, per-body maxima, RMS/p95 errors and event windows. The [benchmark](benchmark-0.1.0.json) records the measured environment. These are empirical implementation-agreement results, not an absolute ephemeris uncertainty guarantee or a continuous error bound.

| Quantity | Measured maximum | Acceptance limit |
| --- | ---: | ---: |
| Same-kernel raw position | 0.0281328 m | 1 m |
| Same-kernel raw velocity | 2.99054e-05 mm/s | 1 mm/s |
| Matched apparent direction | 4.794e-06 arcsec | 1 arcsec |
| Matched longitude rate | 8.4152e-09 deg/day | 0.0001 deg/day |
| Chart ASC/MC | 0.000133431 arcsec | 1 arcsec |
| Tested event times | 0.0414804 seconds | 10 seconds |

All ten supported astrology targets are sampled at 4,712 epochs each, from 1900-01-01 through 2100-12-31 TT: 32-day grid, 2,048 seeded off-grid instants, source polynomial boundaries on both sides and operating endpoints. Raw states use independent CSPICE evaluation in J2000 at identical TDB epochs; differences include evaluator/time-representation rounding. Direction/rate references use independent Skyfield observer, light-time, aberration and frames. Rates use a different differentiation step. Chart geometry uses independent vector-plane intersections with Skyfield GST/obliquity in both hemispheres and latitudes up to ±70°, with the same explicitly supplied delta-T. Equal-house cusp error follows the ASC error; whole-sign boundaries follow the independently tested floor/interval definition. Degenerate charts are errors, not qualified cases.

**Deflection conventions matter.** Unmodified Skyfield uses a different near-alignment cutoff. Its maximum discrepancy in this sample is 19.6634 arcseconds, recorded separately. It also creates artificial derivative spikes at cutoff transitions. The accepted reference replaces only that convention with the independently implemented finite-source vector equation and the same documented limiter. It does not call ERFA ld or Aria positions. The ordinary unmodified Skyfield disagreements are not hidden or counted as accepted implementation error. Agreement with a shared numerical model is distinct from predicting visible light through an occulting body.

The report checks 39 whole-year body/type windows in 1900, 2000 and 2099, with 680 events and matching independently found counts. Cases cover Sun/Moon ingresses, Moon–Sun conjunctions/oppositions, Mercury–Sun 15° aspects and all supported planetary stations. Reference scans are eight times denser and refined with SciPy Brent; Aria uses bounded bisection and rate-extremum subdivisions. Some body/year windows have no stations. Synthetic regressions separately cover recrossings inside a scan interval, tangential contacts, endpoints, wrapping, cancellation, budgets and tiny scan steps.

Timing qualification applies only to well-conditioned events in matching declared windows. Other windows and tangencies return unqualified timing metadata. A finite sampling grid cannot prove that every possible interval contains no hidden roots. Absolute chart accuracy also depends on supplied UT1/polar motion and civil-time accuracy. Barycentres are qualified as barycentres, without a planet-centre substitution claim. Topocentric directions have independent sample tests, rather than the broad geocentric grid gate. Heliocentric/geometric and alternate-frame contracts have integration/mathematical checks, not the same broad apparent gate. Source-model uncertainty is not measured here; no compression is performed.

## Performance

CPU: AMD EPYC 9V74 80-Core Processor; Python 3.12.14 on Linux-6.18.44-x86_64-with-glibc2.39. This was a shared execution environment with qualification work active; repeat on the intended deployment host. New-engine first calculation took 0.102 s without purging the OS page cache. Ten-body warm median was 77.4 ms (maximum 121.0 ms). A chunked 10,000-epoch ten-body batch took **67.63 s**, and peak process RSS was 42.9 MiB.

The provisional 100 ms warm-median target was met; the 2-second batch target was **not met**. Repeated standards/correction evaluation and Python result construction need profiling/optimisation before high-throughput claims. Compact packs and their size/accuracy remain planned.

## Reproduce

Use Python 3.12 with `requirements/development.lock`, install editable with `--no-deps`, and install the checksum-verified dataset explicitly. Exact check commands are in the JSON report and README. Run the primary qualification and the supplementary opposition check, then:

```bash
python tools/datasets/release_report.py --primary .artifacts/release-qualification.json --oppositions .artifacts/oppositions.json
```

The combiner refuses failed/quick stages or mismatched kernel/versions. Missing kernels fail qualification. Ordinary integration skips never count as a pass. Wheel and sdist were installed in clean environments and all documented CLI examples executed; licence payloads and source-term hashes were checked. Fast CI and real-kernel CI are separate, and publication remains manual. Upstream legal notices are retained byte for byte; whitespace checks exclude those preserved inputs.

## WP5.4 — six-body tropical coordinate and signed-rate evidence (review only)

The opt-in `planet-centres-v1` physical-centre profile has been independently compared against [930 externally sourced JPL Horizons inertial apparent directions](../../data/fixtures/horizons/wp54-tropical/wp54-horizons-tropical-stencils-v1.json) (780 newly acquired, 150 from the original WP5.1 dataset). [The 186-case report](wp54-tropical-coordinate-comparison.json) contains tropical IAU 2006/2000A true-of-date longitude, latitude and **signed deg/TT-day rate** comparisons, including each planet's 25 historical dates, 3 station-neighbourhood and 3 ingress-neighbourhood samples. Sampled maxima: longitude **0.004433 arcsec** (Mars), latitude **0.004786 arcsec** (Jupiter), rate **6.228 × 10⁻⁸ deg/TT day** (Mars); no robust direct/retrograde or zodiac sign mismatch within this finite sample. [Interpretation and limitations](../roadmaps/001-engine-development/p1-wp54-tropical-coordinate-qualification.md) are retained.

The reference sky directions are independent Horizons outputs, but both sides share the **ERFA 2.0.1.5 IAU 2006/2000A** transformation dependency, and station/ingress stress epochs were **nominated by Aria**, not independently timed. The 0.05 arcsecond coordinate and 0.0001 deg/day rate limits are provisional diagnostic comparisons, **not approved physical uncertainty guarantees**. This evidence is from [draft PR #12](https://github.com/DioneGate/ariaephemeris/pull/12) and is **not merged or commercially qualified**. No event-root timing guarantee, full-period continuous bound or application deployment follows from these samples.

## WP5.5 — independently sourced planetary event timing (merged)

[RM-001/008 WP5.5](../roadmaps/001-engine-development/p1-wp55-independent-event-timing.md) compares **22** 2023–2025, Aria-nominated physical-centre stations, tropical zodiac ingresses, Mars–outer-body conjunctions and oppositions against independently interpolated NASA/JPL Horizons TT roots. [The 22-case numerical report](wp55-independent-event-roots.json) has maximum absolute timing differences **4.6136 s stations (Neptune), 0.04357 s ingresses, 0.03955 s conjunctions, 0.03919 s oppositions**, 22/22 matching Aria event returns; every reference root comes from original Horizons airless apparent ICRF direction samples rather than Aria predictions. [An extra 224 original JPL rays](../../data/fixtures/horizons/wp55-root-refinement/wp55-jpl-fine-root-brackets-v1.json) confirm **22/22 observed source sign changes within ±15 seconds** and each Aria event time inside that observed source interval. Source files and raw SHA checks remain immutable and live acquisition is not routine CI.

**Scientific limits:** This is an Aria-nominated finite selection, not independent blind event discovery/completeness. A sign change proves existence of a crossing under local continuity, not necessarily uniqueness. JPL model/source differences, finite interpolation and shared ERFA standards are disclosed; no absolute physical event timing uncertainty, 1900–2100 continuous guarantee or commercial release acceptance is inferred. [PR #13](https://github.com/DioneGate/ariaephemeris/pull/13) merged on 19 November 2026 at `b170f7443008f3b8e7b6fbcda656bdefa541e99f`; RM-001/008 is Done for the bounded timing comparison. No runtime algorithm, model default or Aria Galaxy code changed.

## RM-001/010 — model attribution and uncertainty

[Measured evidence](wp57-model-uncertainty.json) reconstructs 100 remaining-body
source discrepancies from 400 component states plus 100 independent direct-offset
vectors. Another 2,340 JPL rays refine all 36 independently discovered stations.
[Scientific interpretation](../roadmaps/001-engine-development/p1-wp57-model-uncertainty.md)
separates query-chain cancellation, true direct-offset differences, interpolation
continuity and unknown physical bounds. The initial local-cubic failure is retained
in [its diagnostic](wp57-initial-local-cubic-diagnostic.json). Final replay/merge
status belongs in roadmap progress; this is not commercial-release certification.


## RM-001/011 — explicit civil-time reliability

[Bounded validation record](civil-time-011.json) and [policy](../time-policies.md): 159 non-kernel tests and 179 full-suite tests passed (3 physical-source integration tests skipped without their six optional kernels). All 598 pinned timezone resources verify, historical chart/CLI paths match their explicit UT1 equivalents, and unknown/approximate inputs cannot produce precise angles/houses. Existing DE442s qualification and supplementary oppositions pass; these measure implementation agreement, not historical clock accuracy. Ruff, format, mypy, licence/source audit, build and clean wheel/sdist smoke passed. PR validation is recorded separately in the roadmap progress log.

## RM-001/012 — managed Earth orientation

[Measured independent report](managed-eop-012.json) and [source/operations policy](../managed-eop.md). All 20,052 original Bulletin A records agree exactly with the independent Skyfield parser. At 82 observed off-grid instants and 246 observer cases, DUT1/polar interpolation, matched-convention ASC/MC and observer-state diagnostics pass. The maximum sampled observer-position difference is about 0.260 mm; observer velocity differs by up to 1.276 mm/s, retaining the reference's small derivative-model differences. These are finite same-source implementation comparisons, not physical uncertainty or commercial acceptance limits. V1 ASC/MC geometry retains GST/geodetic coordinates without polar-motion correction; managed polar motion applies to topocentric observer states.

Hermetic tests use unchanged original IERS excerpts with explicit source hashes; fixture-only manifest overrides cannot enable an unpinned production source. The local complete suite passed 203 tests with 3 optional-source skips; 178 non-kernel tests passed. Existing no-EOP DE442s numerical qualification, supplementary oppositions, packaging and actual CI outcomes are recorded in roadmap progress. A full-source CI job preserves the exact original EOP table as an artefact and rechecks the independent report; routine source installation still verifies the immutable pin and fails on a changed live file.

## RM-002/002 — lunar nodes and mean Lilith

[Measured report](lunar-points-002.json) from `tools/datasets/qualify_points.py`, with DE442s SHA-256 `54d97562…323c`, 3,000 TT epochs over 1900–2100 (2,000 grid and 1,000 seeded random) and 224 frozen JPL Horizons cases (24 at Aria-nominated true-node stations). All eight pilot-grade gates passed:

| Check | Measured maximum | Gate |
| --- | ---: | ---: |
| Mean node / mean apogee versus IERS 2010 eq. 5.43 text | 3.07e-10° | 1e-9° |
| Mean-point rate versus analytic polynomial derivative | 9.9e-8 °/day | 1e-6 °/day |
| South node versus north + 180° (longitude and rate) | 5.7e-14° | 1e-12° |
| Scalar versus batch | 0 | 1e-12° |
| True node versus independent jplephem implementation | 2.0e-11° | 1e-9° |
| True-node rate versus independent central difference | 4.0e-7 °/day | 1e-4 °/day |
| Mean-point rate versus central difference (other frames) | 9.4e-8 °/day | 1e-6 °/day |
| True node versus Horizons osculating Ω (Horizons' J2000 ecliptic) | 0.00026″ | 1″ |

Not gated: Meeus (a different lunar theory) differs by up to 0.13″ for the mean node and 0.36″ for the mean apogee. Engine `ecliptic_j2000` values differ from Horizons by up to 0.47″ unconverted, which is the IAU 2006 versus IAU76 ecliptic convention, not a numerical defect. Horizons uses DE441. These are sample comparisons, not a continuous error bound or absolute physical accuracy; release-grade qualification of the points belongs to RM-002-P9.

## RM-002/004 — chart angles, Vertex, sect and Part of Fortune

[Measured report](chart-points-004.json) from `tools/datasets/qualify_chart_points.py`: 540 charts
(60 seeded TT epochs over 1900–2100 × 9 latitudes from −66° to +66°, with seeded longitudes and
Skyfield's per-epoch delta-T supplied to the engine). All seven pilot-grade gates passed:

| Check | Measured maximum | Gate |
| --- | ---: | ---: |
| ASC and MC versus textbook closed forms | 2.3e-13° | 1e-9° |
| Vertex versus the co-latitude identity | 1.4e-13° | 1e-9° |
| ASC, MC and Vertex rates versus an independent 0.0864 s central difference | 5.7e-5 °/day | 1e-3 °/day |
| DSC, IC and Antivertex as exact antipodes (longitude and rate) | 5.7e-14° | 1e-12° |
| Part of Fortune versus its formula from the chart's ASC, Sun and Moon | 1.1e-13° | 1e-12° |
| Sun altitude versus Skyfield (airless, topocentric) | 0.0025° | 0.01° |
| Sect disagreements outside ±0.01° | 0 | 0 |

Both sides of the angle checks share ERFA GST06A, OBL06 and NUT06A. These are sample
comparisons, not continuous bounds; chart-angle accuracy also depends on the supplied UT1/ΔT and
on civil-time accuracy. The first run failed the rate gate at 0.0017 °/day near −66° latitude,
where the Ascendant exceeded 12,500 °/day. The engine's angle step was refined from 0.001 to
0.00001 day; the gate was not relaxed.

