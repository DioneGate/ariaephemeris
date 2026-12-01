# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 DioneGate
"""Pilot-grade qualification of RM-002/002 lunar points.

Gates (fail -> non-zero exit):

* mean points: engine versus a second implementation of the IERS Conventions
  2010 eq. 5.43 polynomials written from the published text (not ERFA), in
  mean_ecliptic_of_date, <= 1e-9 degrees; rates versus the analytic polynomial
  derivative <= 1e-6 degrees/day;
* south nodes are north + 180 degrees with equal rate (<= 1e-12 degrees);
* scalar and batch results agree (<= 1e-12 degrees);
* true node: engine versus an independent implementation that reads the SPK
  with jplephem directly (<= 1e-9 degrees), rates versus an independent
  central difference (<= 1e-4 degrees/day; mean points <= 1e-6), and that
  implementation versus frozen JPL Horizons osculating OM in Horizons' own
  ecliptic (ICRF X-axis, IAU76 obliquity 84381.448 arcsec) <= 1 arcsec.

Meeus (Astronomical Algorithms, 2nd ed.) mean node and mean perigee are a
different lunar theory: differences are reported, never gated. Finite samples
are not continuous error bounds; Horizons agreement is agreement with JPL's
implementation (DE441), not absolute physical accuracy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import erfa
import jplephem
import numpy as np
from jplephem.spk import SPK

import ariaephemeris
from ariaephemeris import Ephemeris, PositionRequest, TimeInput
from ariaephemeris.points import POINT_DEFINITIONS

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "data/fixtures/horizons/lunar-nodes/lunar-node-reference-v1.json"
LO, HI = 2415020.5, 2488434.5  # 1900-01-01 .. 2101-01-01 TT (exclusive)
ARCSEC = 1 / 3600
HORIZONS_OBLIQUITY_ARCSEC = 84381.448
GATES = {
    "mean_vs_iers2010_deg": 1e-9,
    "mean_rate_vs_analytic_deg_day": 1e-6,
    "south_offset_deg": 1e-12,
    "scalar_vs_batch_deg": 1e-12,
    "true_node_vs_independent_deg": 1e-9,
    "true_rate_vs_central_difference_deg_day": 1e-4,
    "mean_rate_vs_central_difference_deg_day": 1e-6,
    "true_node_vs_horizons_arcsec": 1.0,
}

# IERS Conventions (2010), eq. 5.43: degrees at J2000 plus arcsec polynomial in t
# (Julian centuries of TDB). Written from the Conventions text, independently of ERFA.
IERS_L = (134.96340251, (1717915923.2178, 31.8792, 0.051635, -0.00024470))
IERS_F = (93.27209062, (1739527262.8478, -12.7512, -0.001037, 0.00000417))
IERS_OM = (125.04455501, (-6962890.5431, 7.4722, 0.007702, -0.00005939))


def iers(arg: tuple[float, tuple[float, ...]], t: Any) -> Any:
    c0, (c1, c2, c3, c4) = arg
    return c0 + (c1 * t + c2 * t**2 + c3 * t**3 + c4 * t**4) * ARCSEC


def iers_rate_deg_day(arg: tuple[float, tuple[float, ...]], t: Any) -> Any:
    _, (c1, c2, c3, c4) = arg
    return (c1 + 2 * c2 * t + 3 * c3 * t**2 + 4 * c4 * t**3) * ARCSEC / 36525.0


def meeus_node(t: Any) -> Any:
    return 125.0445479 - 1934.1362891 * t + 0.0020754 * t**2 + t**3 / 467441 - t**4 / 60616000


def meeus_perigee(t: Any) -> Any:
    return 83.3532465 + 4069.0137287 * t - 0.0103200 * t**2 - t**3 / 80053 + t**4 / 18999000


def wrap(x: Any) -> Any:
    return (np.asarray(x) + 180.0) % 360.0 - 180.0


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tdb_from_tt(tt1: float, tt2: float) -> tuple[float, float]:
    a, b = erfa.tttdb(tt1, tt2, erfa.dtdb(tt1, tt2, 0, 0, 0, 0))
    return float(a), float(b)


class IndependentMoon:
    """Geocentric Moon state straight from the SPK, without the engine's Kernel class."""

    def __init__(self, kernel: Path) -> None:
        self.spk = SPK.open(str(kernel))
        self.pairs = {(s.center, s.target): s for s in self.spk.segments}

    def close(self) -> None:
        self.spk.close()

    def state(self, tdb1: float, tdb2: float) -> tuple[Any, Any]:
        moon = self.pairs[(3, 301)].compute_and_differentiate(tdb1, tdb2)
        earth = self.pairs[(3, 399)].compute_and_differentiate(tdb1, tdb2)
        return moon[0] - earth[0], moon[1] - earth[1]


def rx(eps: float) -> Any:
    c, s = math.cos(eps), math.sin(eps)
    return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])


def node_lon(h_icrs: Any, rot: Any) -> float:
    hf = rot @ h_icrs
    return math.degrees(math.atan2(hf[0], -hf[1])) % 360


def independent_true_node(moon: IndependentMoon, tdb: tuple[float, float], frame: str) -> float:
    r, v = moon.state(*tdb)
    h = np.cross(r, v)
    if frame == "horizons_ecliptic_j2000":
        rot = rx(math.radians(HORIZONS_OBLIQUITY_ARCSEC * ARCSEC))
    elif frame == "ecliptic_j2000":
        rot = erfa.ecm06(2451545.0, 0.0)
    else:
        raise ValueError(frame)
    return node_lon(h, rot)


def epochs(count: int, seed: int) -> list[float]:
    grid = list(np.linspace(LO + 0.5, HI - 1.0, count))
    rng = np.random.default_rng(seed)
    grid += list(rng.uniform(LO + 0.5, HI - 1.0, count // 2))
    return sorted(float(x) for x in grid)


def request(jd: float, points: tuple[str, ...], frame: str, scale: str = "TT") -> PositionRequest:
    return PositionRequest(
        TimeInput(jd=(jd, 0.0), scale=scale), bodies=(), points=points, frame=frame
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kernel", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--epochs", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261201)
    args = ap.parse_args()

    fixture = json.loads(FIXTURE.read_text())
    for src in fixture["sources"]:
        raw = (FIXTURE.parent / src["file"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != src["sha256"]:
            raise SystemExit(f"Fixture checksum mismatch: {src['file']}")

    points = tuple(POINT_DEFINITIONS)
    jds = epochs(args.epochs, args.seed)
    tt_times = [{"jd": [j, 0.0], "scale": "TT"} for j in jds]
    m: dict[str, float] = {k: 0.0 for k in GATES}
    diag: dict[str, float] = {"meeus_node_arcsec": 0.0, "meeus_apogee_arcsec": 0.0}
    per_point: dict[str, dict[str, float]] = {}
    moon = IndependentMoon(args.kernel)
    try:
        with Ephemeris(args.kernel) as engine:
            # A/B. Mean points in their own frame versus IERS 2010 text and Meeus.
            med = engine.positions_batch(request(jds[0], points, "mean_ecliptic_of_date"), tt_times)
            for jd, res in zip(jds, med, strict=True):
                tdb = tdb_from_tt(jd, 0.0)
                t = ((tdb[0] - 2451545.0) + tdb[1]) / 36525.0
                p = {x.point: x for x in res.points}
                om = iers(IERS_OM, t)
                apogee = iers(IERS_F, t) + om - iers(IERS_L, t) + 180.0
                om_rate = iers_rate_deg_day(IERS_OM, t)
                ap_rate = iers_rate_deg_day(IERS_F, t) + om_rate - iers_rate_deg_day(IERS_L, t)
                for name, ref, rref in (
                    ("north_node_mean", om, om_rate),
                    ("black_moon_lilith_mean", apogee, ap_rate),
                ):
                    d = abs(float(wrap(p[name].longitude_deg - ref)))
                    dr = abs(p[name].longitude_rate_deg_day - rref)
                    m["mean_vs_iers2010_deg"] = max(m["mean_vs_iers2010_deg"], d)
                    m["mean_rate_vs_analytic_deg_day"] = max(m["mean_rate_vs_analytic_deg_day"], dr)
                    s = per_point.setdefault(name, {})
                    s["max_vs_iers2010_deg"] = max(s.get("max_vs_iers2010_deg", 0.0), d)
                    s["max_rate_vs_analytic_deg_day"] = max(
                        s.get("max_rate_vs_analytic_deg_day", 0.0), dr
                    )
                diag["meeus_node_arcsec"] = max(
                    diag["meeus_node_arcsec"],
                    abs(float(wrap(p["north_node_mean"].longitude_deg - meeus_node(t)))) * 3600,
                )
                diag["meeus_apogee_arcsec"] = max(
                    diag["meeus_apogee_arcsec"],
                    abs(
                        float(
                            wrap(p["black_moon_lilith_mean"].longitude_deg - meeus_perigee(t) - 180)
                        )
                    )
                    * 3600,
                )
            # C/D. South offsets and scalar/batch agreement in every ecliptic frame.
            for frame in ("true_ecliptic_of_date", "mean_ecliptic_of_date", "ecliptic_j2000"):
                batch = engine.positions_batch(request(jds[0], points, frame), tt_times[::20])
                for jd, res in zip(jds[::20], batch, strict=True):
                    p = {x.point: x for x in res.points}
                    for kind in ("mean", "true"):
                        n, s_ = p[f"north_node_{kind}"], p[f"south_node_{kind}"]
                        m["south_offset_deg"] = max(
                            m["south_offset_deg"],
                            abs(float(wrap(s_.longitude_deg - n.longitude_deg - 180))),
                            abs(s_.longitude_rate_deg_day - n.longitude_rate_deg_day),
                        )
                    single = engine.positions(request(jd, points, frame)).points
                    for a, b in zip(single, res.points, strict=True):
                        m["scalar_vs_batch_deg"] = max(
                            m["scalar_vs_batch_deg"],
                            abs(float(wrap(a.longitude_deg - b.longitude_deg))),
                            abs(a.longitude_rate_deg_day - b.longitude_rate_deg_day),
                        )
            # E/F. True node against the independent SPK implementation; rates by
            # an independent two-point central difference (h = 0.01 day).
            h = 0.01
            ej = engine.positions_batch(request(jds[0], points, "ecliptic_j2000"), tt_times)
            for jd, res in zip(jds, ej, strict=True):
                p = {x.point: x for x in res.points}
                tdb = tdb_from_tt(jd, 0.0)
                ind = independent_true_node(moon, tdb, "ecliptic_j2000")
                d = abs(float(wrap(p["north_node_true"].longitude_deg - ind)))
                m["true_node_vs_independent_deg"] = max(m["true_node_vs_independent_deg"], d)
                lo = independent_true_node(moon, (tdb[0], tdb[1] - h), "ecliptic_j2000")
                hi = independent_true_node(moon, (tdb[0], tdb[1] + h), "ecliptic_j2000")
                rate = float(wrap(hi - lo)) / (2 * h)
                dr = abs(p["north_node_true"].longitude_rate_deg_day - rate)
                m["true_rate_vs_central_difference_deg_day"] = max(
                    m["true_rate_vs_central_difference_deg_day"], dr
                )
            for frame in ("true_ecliptic_of_date", "ecliptic_j2000"):
                base = engine.positions_batch(
                    request(jds[0], ("north_node_mean", "black_moon_lilith_mean"), frame),
                    tt_times[::10],
                )
                for sign, store in ((-1, "lo"), (1, "hi")):
                    shifted = engine.positions_batch(
                        request(jds[0], ("north_node_mean", "black_moon_lilith_mean"), frame),
                        [{"jd": [j, sign * h], "scale": "TT"} for j in jds[::10]],
                    )
                    if store == "lo":
                        lo_rows = shifted
                    else:
                        hi_rows = shifted
                for b0, lo_r, hi_r in zip(base, lo_rows, hi_rows, strict=True):
                    for k in range(2):
                        cd = float(
                            wrap(hi_r.points[k].longitude_deg - lo_r.points[k].longitude_deg)
                        )
                        cd /= 2 * h
                        m["mean_rate_vs_central_difference_deg_day"] = max(
                            m["mean_rate_vs_central_difference_deg_day"],
                            abs(b0.points[k].longitude_rate_deg_day - cd),
                        )
            # G. Horizons osculating OM in Horizons' own ecliptic convention.
            horizons_rows = []
            convention_diag = 0.0
            for case in fixture["cases"]:
                ref = case["reference"]
                jd = ref["jd_tdb"]
                eng = engine.positions(request(jd, ("north_node_true",), "ecliptic_j2000", "TDB"))
                ind_engine_frame = independent_true_node(moon, (jd, 0.0), "ecliptic_j2000")
                tie = abs(float(wrap(eng.points[0].longitude_deg - ind_engine_frame)))
                m["true_node_vs_independent_deg"] = max(m["true_node_vs_independent_deg"], tie)
                ind = independent_true_node(moon, (jd, 0.0), "horizons_ecliptic_j2000")
                d = abs(float(wrap(ind - ref["om_deg"]))) * 3600
                m["true_node_vs_horizons_arcsec"] = max(m["true_node_vs_horizons_arcsec"], d)
                convention_diag = max(
                    convention_diag,
                    abs(float(wrap(eng.points[0].longitude_deg - ref["om_deg"]))) * 3600,
                )
                horizons_rows.append({"id": case["id"], "kind": case["kind"], "abs_arcsec": d})
    finally:
        moon.close()

    passed = {k: m[k] <= GATES[k] for k in GATES}
    report: dict[str, Any] = {
        "report": "rm-002-002-lunar-points-qualification-v1",
        "status": "passed" if all(passed.values()) else "failed",
        "gates": {k: {"limit": GATES[k], "measured_max": m[k], "passed": passed[k]} for k in GATES},
        "per_point": per_point,
        "diagnostics_not_gated": {
            **diag,
            "engine_ecliptic_j2000_vs_horizons_unconverted_arcsec": convention_diag,
            "note": (
                "Meeus uses a different lunar theory. The unconverted engine-versus-Horizons "
                "figure shows the IAU 2006 versus IAU76 ecliptic convention difference; "
                "it is not a numerical defect."
            ),
        },
        "epoch_policy": {
            "count": len(jds),
            "grid": args.epochs,
            "seeded_random": args.epochs // 2,
            "seed": args.seed,
            "interval_tt_jd": [LO, HI],
        },
        "horizons": {
            "fixture": str(FIXTURE.relative_to(ROOT)),
            "fixture_sha256": sha256_file(FIXTURE),
            "cases": len(horizons_rows),
            "station_cases": sum(1 for r in horizons_rows if r["kind"] == "station"),
            "max_station_abs_arcsec": max(
                (r["abs_arcsec"] for r in horizons_rows if r["kind"] == "station"), default=None
            ),
        },
        "kernel_sha256": sha256_file(args.kernel),
        "versions": {
            "ariaephemeris": ariaephemeris.__version__,
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "pyerfa": erfa.__version__,
            "jplephem": jplephem.__version__,
        },
        "definitions": POINT_DEFINITIONS,
        "scope": (
            "Measured sample comparisons only; not a continuous error bound or absolute "
            "physical accuracy."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": report["status"], "gates": report["gates"]}, indent=2))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
