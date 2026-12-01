# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 DioneGate
"""Acquire independent JPL Horizons lunar osculating elements (RM-002/002).

Network access is an EXPLICIT acquisition operation, not a test/runtime
dependency. Requests are serialised and every original Horizons response is
archived with its SHA-256 and exact query. Aria nominates the station epochs
only (first true-node rate sign change after evenly spaced starts); the
reference node longitudes come exclusively from Horizons.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from ariaephemeris import Ephemeris, PositionRequest, TimeInput

sys.path.insert(0, str(Path(__file__).resolve().parent))
from acquire_horizons_fixtures import API, DOC, fetch, sha256  # noqa: E402

START = 2415021.5  # 1900-01-02 TDB
STOP = 2488433.5  # 2100-12-30 TDB
STRATIFIED = 200
STATIONS = 24
BATCH = 50
SCHEMA = "aria-lunar-node-reference-v1"


def stratified_epochs() -> list[float]:
    return [round(START + (STOP - START) * i / (STRATIFIED - 1), 7) for i in range(STRATIFIED)]


def _rate(engine: Ephemeris, jd: float) -> float:
    request = PositionRequest(
        TimeInput(jd=(jd, 0.0), scale="TDB"),
        bodies=(),
        points=("north_node_true",),
        frame="ecliptic_j2000",
    )
    return engine.positions(request).points[0].longitude_rate_deg_day


def station_epochs(kernel: Path) -> list[float]:
    """Aria-nominated epochs only: first rate sign change after each start."""
    out: list[float] = []
    with Ephemeris(kernel) as engine:
        for k in range(STATIONS):
            a = START + 30 + (STOP - START - 60) * k / (STATIONS - 1)
            ra = _rate(engine, a)
            for _ in range(200):
                b = a + 0.25
                rb = _rate(engine, b)
                if math.copysign(1, ra) != math.copysign(1, rb):
                    break
                a, ra = b, rb
            else:
                raise RuntimeError("No true-node station found within 50 days")
            for _ in range(40):
                m = 0.5 * (a + b)
                rm = _rate(engine, m)
                if math.copysign(1, rm) == math.copysign(1, ra):
                    a, ra = m, rm
                else:
                    b = m
            out.append(round(0.5 * (a + b), 7))
    if len(set(out)) != STATIONS:
        raise RuntimeError("Duplicate station nominations")
    return out


def query(epochs: list[float]) -> dict[str, str]:
    if not 1 <= len(epochs) <= BATCH:
        raise ValueError("One to fifty explicit epochs required per request")
    return {
        "format": "json",
        "COMMAND": "'301'",
        "OBJ_DATA": "NO",
        "MAKE_EPHEM": "YES",
        "EPHEM_TYPE": "ELEMENTS",
        "CENTER": "'500@399'",
        "REF_PLANE": "ECLIPTIC",
        "REF_SYSTEM": "ICRF",
        "TIME_TYPE": "TDB",
        "TLIST_TYPE": "JD",
        "TLIST": " ".join(f"'{x:.7f}'" for x in epochs),
        "CSV_FORMAT": "YES",
        "OUT_UNITS": "KM-S",
    }


def parse(raw: str, epochs: list[float]) -> list[dict[str, float]]:
    if raw.count("$$SOE") != 1 or raw.count("$$EOE") != 1:
        raise ValueError("No unique complete Horizons table")
    header = raw.split("$$SOE", 1)[0]
    for needed in (
        "Target body name: Moon (301)",
        "Center body name: Earth (399)",
        "GEOMETRIC osculating elements",
        "Reference frame : Ecliptic of J2000.0",
        "IAU76 obliquity of 84381.448 arcseconds wrt ICRF X-Y plane",
    ):
        if needed not in raw:
            raise ValueError(f"Unexpected Horizons convention; missing: {needed}")
    columns = [c.strip() for c in header.strip().splitlines()[-2].split(",")]
    i_jd, i_om, i_in = columns.index("JDTDB"), columns.index("OM"), columns.index("IN")
    rows = []
    for line in raw.split("$$SOE", 1)[1].split("$$EOE", 1)[0].splitlines():
        if not line.strip():
            continue
        cells = next(csv.reader([line]))
        jd, om, inc = (float(cells[i].strip()) for i in (i_jd, i_om, i_in))
        if not (0 <= om < 360 and 0 < inc < 90):
            raise ValueError("Out-of-range Horizons elements")
        rows.append({"jd_tdb": jd, "om_deg": om, "inclination_deg": inc})
    if len(rows) != len(epochs) or any(
        abs(r["jd_tdb"] - e) > 3e-6 for r, e in zip(rows, epochs, strict=True)
    ):
        raise ValueError("Horizons rows do not match the requested epochs")
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kernel", required=True, type=Path)
    ap.add_argument("--output-dir", required=True, type=Path)
    args = ap.parse_args()
    raw_dir = args.output_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    groups = {"stratified": stratified_epochs(), "station": station_epochs(args.kernel)}
    cases: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    for kind, epochs in groups.items():
        for n, start in enumerate(range(0, len(epochs), BATCH)):
            chunk = epochs[start : start + BATCH]
            params = query(chunk)
            payload, url = fetch(params)
            raw = payload["result"]
            name = f"raw/lunar-elements-{kind}-{n + 1:02d}.txt"
            (args.output_dir / name).write_text(raw, encoding="utf-8")
            rows = parse(raw, chunk)
            sources.append(
                {
                    "file": name,
                    "sha256": sha256(raw.encode("utf-8")),
                    "query": params,
                    "url": url,
                    "api_signature": payload.get("signature"),
                }
            )
            for r in rows:
                cases.append(
                    {
                        "id": f"ARIA-LN-{kind.upper()}-{len(cases) + 1:03d}",
                        "kind": kind,
                        "source_raw_file": name,
                        "reference": r,
                    }
                )
            time.sleep(1.0)
    document = {
        "schema": SCHEMA,
        "authority": "NASA/JPL Horizons independently executed public API",
        "api": API,
        "api_docs": DOC,
        "acquired_utc": datetime.now(timezone.utc).isoformat(),
        "target": "Moon (301) about Earth (399), geometric osculating elements",
        "reference_plane": "Horizons ecliptic of J2000.0: ICRF X-axis, IAU76 obliquity 84381.448 arcsec",
        "epoch_policy": {
            "stratified": f"{STRATIFIED} evenly spaced TDB epochs {START}..{STOP}",
            "station": f"{STATIONS} Aria-nominated true-node rate sign changes; dates only",
        },
        "case_count": len(cases),
        "cases": cases,
        "sources": sources,
        "epochs_sha256": sha256(json.dumps(groups, sort_keys=True).encode()),
        "engine_nomination_kernel_sha256": sha256(args.kernel.read_bytes()),
        "numpy_version": np.__version__,
    }
    out = args.output_dir / "lunar-node-reference-v1.json"
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(out), "cases": len(cases)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
