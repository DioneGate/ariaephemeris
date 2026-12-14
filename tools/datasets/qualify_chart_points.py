# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 DioneGate
"""Pilot-grade qualification of RM-002/004 chart points.

Gates (failure -> non-zero exit):

* ASC and MC versus the textbook closed forms ASC = atan2(cos T, -(sin e tan p +
  cos e sin T)) and MC = atan2(sin T, cos T cos e) (<= 1e-9 degrees);
* Vertex versus an independent closed form: that Ascendant formula evaluated at the
  same-sign co-latitude and sidereal angle T + 180 degrees (<= 1e-9 degrees);
* ASC/MC/Vertex rates versus an independent two-point central difference of the
  script's own formulas, h = 1e-6 day as a two-part offset (<= 1e-3 degrees/day);
* DSC/IC/Antivertex are exact antipodes with equal rates (<= 1e-12 degrees);
* Part of Fortune equals its sect formula from the chart's own ASC, Sun and Moon,
  and its rate equals the stated combination (<= 1e-12);
* sect agrees with an independent Skyfield airless topocentric solar altitude,
  outside |h| < 0.01 degrees, and the altitude agrees to <= 0.01 degrees
  (geocentric versus topocentric parallax is below 0.003 degrees).

Shared dependency, disclosed: both sides use ERFA GST06A, OBL06 and NUT06A for the
sidereal angle and the true obliquity. Skyfield supplies the Earth-rotation offset
for each epoch, and the engine is given the same delta-T, so conventions match.
These are sample comparisons, not continuous error bounds.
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
import numpy as np
import skyfield
from skyfield.api import load as sf_load
from skyfield.api import load_file, wgs84

import ariaephemeris
from ariaephemeris import Ephemeris, Observer, PositionRequest, TimeInput
from ariaephemeris.points import CHART_POINT_DEFINITIONS

LATITUDES = (-66.0, -50.0, -30.0, -10.0, 0.0, 10.0, 30.0, 50.0, 66.0)
GATES = {
    "asc_mc_vs_textbook_deg": 1e-9,
    "vertex_vs_colatitude_identity_deg": 1e-9,
    "angle_rates_vs_central_difference_deg_day": 1e-3,
    "antipodes_deg": 1e-12,
    "fortune_identity_deg": 1e-12,
    "sect_altitude_vs_skyfield_deg": 0.01,
    "sect_mismatches_outside_band": 0,
}


def wrap(x: float) -> float:
    return (x + 180.0) % 360.0 - 180.0


def local(
    jd_tt: float, dt_s: float, lat: float, lon: float, off: float = 0.0
) -> tuple[float, float, float]:
    # Two-part dates keep sub-millisecond precision, matching the engine's time handling.
    theta = float(erfa.gst06a(jd_tt, off - dt_s / 86400.0, jd_tt, off)) + math.radians(lon)
    eps = float(erfa.obl06(jd_tt, off) + erfa.nut06a(jd_tt, off)[1])
    return theta, eps, math.radians(lat)


def asc_textbook(theta: float, eps: float, phi: float) -> float:
    """Rising intersection of horizon and ecliptic.

    Standard closed form ASC = atan2(cos T, -(sin e tan p + cos e sin T)); because that
    form selects the setting point beyond the polar circles (as at co-latitudes), the
    rising point is chosen explicitly: the ecliptic point (cos L, sin L cos e,
    sin L sin e) must lie on the eastern side, i.e. have a positive dot product with
    the east point (-sin T, cos T, 0).
    """
    lam = math.atan2(
        math.cos(theta), -(math.sin(eps) * math.tan(phi) + math.cos(eps) * math.sin(theta))
    )
    east = -math.sin(theta) * math.cos(lam) + math.cos(theta) * math.sin(lam) * math.cos(eps)
    if east < 0:
        lam += math.pi
    return math.degrees(lam) % 360


def mc_textbook(theta: float, eps: float) -> float:
    return math.degrees(math.atan2(math.sin(theta), math.cos(theta) * math.cos(eps))) % 360


def vertex_identity(theta: float, eps: float, phi: float) -> float:
    colat = math.copysign(math.pi / 2 - abs(phi), phi if phi != 0 else 1.0)
    return asc_textbook(theta + math.pi, eps, colat)


def own(jd_tt: float, dt_s: float, lat: float, lon: float, off: float = 0.0) -> dict[str, float]:
    theta, eps, phi = local(jd_tt, dt_s, lat, lon, off)
    return {
        "asc": asc_textbook(theta, eps, phi),
        "mc": mc_textbook(theta, eps),
        "vertex": vertex_identity(theta, eps, phi),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kernel", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--times", type=int, default=60)
    ap.add_argument("--seed", type=int, default=20261214)
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    jds = sorted(float(x) for x in rng.uniform(2415021.0, 2488433.0, args.times))
    longitudes = rng.uniform(-180, 180, args.times)
    ts = sf_load.timescale()
    planets = load_file(str(args.kernel))
    earth, sun_sf = planets["earth"], planets["sun"]
    m = {k: 0.0 for k in GATES}
    band_cases = 0
    cases = 0
    points = tuple(CHART_POINT_DEFINITIONS)
    with Ephemeris(args.kernel) as engine:
        for jd, lon in zip(jds, longitudes, strict=True):
            t_sf = ts.tt_jd(jd)
            dt_s = float(t_sf.delta_t)
            for lat in LATITUDES:
                obs = Observer(lat, float(lon))
                c = engine.chart(
                    PositionRequest(
                        TimeInput(jd=(jd, 0.0), scale="TT", delta_t_seconds=dt_s),
                        bodies=("sun", "moon"),
                        points=points,
                    ),
                    obs,
                )
                cases += 1
                p = {x.point: x for x in c.positions.points}
                b = {x.body: x for x in c.positions.bodies}
                ref = own(jd, dt_s, lat, float(lon))
                m["asc_mc_vs_textbook_deg"] = max(
                    m["asc_mc_vs_textbook_deg"],
                    abs(wrap(p["asc"].longitude_deg - ref["asc"])),
                    abs(wrap(p["mc"].longitude_deg - ref["mc"])),
                )
                m["vertex_vs_colatitude_identity_deg"] = max(
                    m["vertex_vs_colatitude_identity_deg"],
                    abs(wrap(p["vertex"].longitude_deg - ref["vertex"])),
                )
                h = 1e-6  # 0.0864 s, as a two-part offset so the step stays exact
                lo = own(jd, dt_s, lat, float(lon), -h)
                hi = own(jd, dt_s, lat, float(lon), h)
                for key in ("asc", "mc", "vertex"):
                    cd = wrap(hi[key] - lo[key]) / (2 * h)
                    m["angle_rates_vs_central_difference_deg_day"] = max(
                        m["angle_rates_vs_central_difference_deg_day"],
                        abs(p[key].longitude_rate_deg_day - cd),
                    )
                for a, z in (("asc", "dsc"), ("mc", "ic"), ("vertex", "antivertex")):
                    m["antipodes_deg"] = max(
                        m["antipodes_deg"],
                        abs(wrap(p[z].longitude_deg - p[a].longitude_deg - 180)),
                        abs(p[z].longitude_rate_deg_day - p[a].longitude_rate_deg_day),
                    )
                day = c.metadata["sect"]["sect"] == "day"
                asc, sun, moon = p["asc"], b["sun"], b["moon"]
                sign = 1 if day else -1
                f_lon = asc.longitude_deg + sign * (moon.longitude_deg - sun.longitude_deg)
                f_rate = asc.longitude_rate_deg_day + sign * (
                    moon.longitude_rate_deg_day - sun.longitude_rate_deg_day
                )
                d_lon = asc.longitude_deg + moon.longitude_deg - sun.longitude_deg
                d_rate = (
                    asc.longitude_rate_deg_day
                    + moon.longitude_rate_deg_day
                    - sun.longitude_rate_deg_day
                )
                m["fortune_identity_deg"] = max(
                    m["fortune_identity_deg"],
                    abs(wrap(p["part_of_fortune"].longitude_deg - f_lon)),
                    abs(p["part_of_fortune"].longitude_rate_deg_day - f_rate),
                    abs(wrap(p["part_of_fortune_day"].longitude_deg - d_lon)),
                    abs(p["part_of_fortune_day"].longitude_rate_deg_day - d_rate),
                )
                topo = earth + wgs84.latlon(lat, float(lon))
                alt, _, _ = topo.at(t_sf).observe(sun_sf).apparent().altaz()
                h_sf = float(alt.degrees)
                h_engine = c.metadata["sect"]["sun_altitude_deg"]
                m["sect_altitude_vs_skyfield_deg"] = max(
                    m["sect_altitude_vs_skyfield_deg"], abs(h_engine - h_sf)
                )
                if abs(h_sf) < 0.01:
                    band_cases += 1
                elif (h_sf > 0) != day:
                    m["sect_mismatches_outside_band"] += 1
    passed = {k: m[k] <= GATES[k] for k in GATES}
    report: dict[str, Any] = {
        "report": "rm-002-004-chart-points-qualification-v1",
        "status": "passed" if all(passed.values()) else "failed",
        "gates": {k: {"limit": GATES[k], "measured_max": m[k], "passed": passed[k]} for k in GATES},
        "cases": cases,
        "sect_ambiguity_band_cases": band_cases,
        "epoch_policy": {
            "times": args.times,
            "seed": args.seed,
            "latitudes_deg": LATITUDES,
            "interval_tt_jd": [2415021.0, 2488433.0],
            "longitudes": "seeded uniform -180..180, one per time",
            "delta_t": "Skyfield timescale delta-T per epoch, supplied to the engine",
        },
        "kernel_sha256": hashlib.sha256(args.kernel.read_bytes()).hexdigest(),
        "versions": {
            "ariaephemeris": ariaephemeris.__version__,
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "pyerfa": erfa.__version__,
            "skyfield": skyfield.__version__,
        },
        "definitions": CHART_POINT_DEFINITIONS,
        "shared_dependencies": "ERFA GST06A/OBL06/NUT06A on both sides of the angle checks",
        "scope": "Measured sample comparisons only; not continuous bounds or absolute accuracy.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": report["status"], "gates": report["gates"]}, indent=2))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
