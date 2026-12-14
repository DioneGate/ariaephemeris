# Changelog

## Unreleased

- Added chart points (RM-002/004): ASC, MC, DSC and IC with signed rates, Vertex and Antivertex, sect (solar altitude), and the Part of Fortune (sect-aware and day-formula variants), through `chart()`, the CLI and the extended v2 chart schemas.
- Added calculated lunar points (RM-002/002): mean and true (osculating) lunar nodes, both south nodes and mean Black Moon Lilith (mean apogee), with signed rates, motion and versioned definitions, through the Python API, batches, charts (signs and houses) and the CLI.
- Added v2 JSON schemas (`position-request-v2`, `positions-result-v2`, `chart-request-v2`, `chart-result-v2`) with the optional `points` field. The v1 schemas and outputs without points are unchanged.
- Added frozen JPL Horizons lunar osculating-element fixtures, their acquisition tool and `tools/datasets/qualify_points.py`.

## 0.1.0 — 2026-10-10

- Implemented verified DE442 source evaluation, time/frame adapters, planetary calculations, batch API and JSON CLI.
- Added chart angles, equal/whole-sign houses, configurable aspects and bounded ingress/aspect/station searches.
- Added independent CSPICE/Skyfield qualification, regression checks, pinned dependencies, packaging checks and benchmarks.
- Adopted standard Apache-2.0 for new implementation with DioneGate copyright and Marek attribution. Preserved prior MIT grants/notices.
- Kept compact packs, minor bodies, sidereal and additional house systems explicitly planned.
