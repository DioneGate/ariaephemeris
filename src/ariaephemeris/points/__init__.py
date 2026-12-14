# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 DioneGate
"""Calculated lunar points: mean/true nodes and mean apogee (RM-002/002).

Definitions (see docs/conventions.md and docs/algorithms/README.md):

* Mean node and mean apogee use the IERS Conventions 2003 lunar fundamental
  arguments (Simon et al. 1994) as implemented by ERFA: Omega = faom03,
  l = fal03, F = faf03 (F = L - Omega). They are longitudes on the mean
  ecliptic measured from the mean equinox of date. Each is built as a unit
  vector in that frame and rotated into the requested output frame with the
  engine's own frame rotations; nutation is never added by hand.
* The true node is the ascending node of the instantaneous (osculating)
  geocentric lunar orbit: h = r x v from the geometric DE geocentric Moon
  state, rotated into the requested ecliptic frame; node = z x h. Only the
  direction of h is used, so no gravitational parameter enters.
"""

from typing import Any

import erfa
import numpy as np

from ..errors import AriaError
from ..frames import rotation
from ..sources import Kernel
from ..time import ResolvedTime

POINT_DEFINITIONS = {
    "north_node_mean": "mean-node-iers2003-v1",
    "south_node_mean": "south-node-mean-v1",
    "north_node_true": "true-node-osculating-geocentric-v1",
    "south_node_true": "south-node-true-v1",
    "black_moon_lilith_mean": "mean-apogee-iers2003-v1",
}
# Observer-dependent chart points (RM-002/004): available only through Ephemeris.chart().
CHART_POINT_DEFINITIONS = {
    "asc": "angle-horizon-ecliptic-v1",
    "mc": "angle-horizon-ecliptic-v1",
    "dsc": "angle-horizon-ecliptic-v1",
    "ic": "angle-horizon-ecliptic-v1",
    "vertex": "vertex-prime-vertical-west-v1",
    "antivertex": "antivertex-v1",
    "part_of_fortune": "fortune-sect-v1",
    "part_of_fortune_day": "fortune-day-formula-v1",
}
SECT_DEFINITION = "sect-solar-altitude-v1"
ECLIPTIC_FRAMES = ("ecliptic_j2000", "mean_ecliptic_of_date", "true_ecliptic_of_date")
# Five-point central difference over +/-2h days, the same stencil as the body pipeline.
RATE_STEP_DAYS = 0.001


def _centuries_tdb(times: list[ResolvedTime]) -> Any:
    return np.array([((t.tdb1 - 2451545.0) + t.tdb2) / 36525.0 for t in times])


def mean_node_rad(times: list[ResolvedTime]) -> Any:
    """Mean longitude of the lunar ascending node, mean ecliptic/equinox of date."""
    return np.array([erfa.faom03(c) for c in _centuries_tdb(times)])


def mean_apogee_rad(times: list[ResolvedTime]) -> Any:
    """Mean longitude of the lunar apogee: (F + Omega) - l + pi."""
    c = _centuries_tdb(times)
    f = np.array([erfa.faf03(x) for x in c])
    om = np.array([erfa.faom03(x) for x in c])
    el = np.array([erfa.fal03(x) for x in c])
    return f + om - el + np.pi


def _tt(times: list[ResolvedTime]) -> tuple[Any, Any]:
    return np.array([t.tt1 for t in times]), np.array([t.tt2 for t in times])


def _mean_point_vectors(longitude_rad: Any, times: list[ResolvedTime], frame: str) -> Any:
    tt1, tt2 = _tt(times)
    med = np.stack(
        [np.cos(longitude_rad), np.sin(longitude_rad), np.zeros_like(longitude_rad)], axis=-1
    )
    # ecm06 maps ICRS -> mean ecliptic of date, so its transpose maps back to ICRS.
    icrs = np.einsum("nji,nj->ni", erfa.ecm06(tt1, tt2), med)
    return np.einsum("nij,nj->ni", rotation(frame, tt1, tt2), icrs)


def _true_node_vectors(kernel: Kernel, times: list[ResolvedTime], frame: str) -> Any:
    t1 = np.array([t.tdb1 for t in times])
    t2 = np.array([t.tdb2 for t in times])
    mp, mv = kernel.state(301, t1, t2)
    ep, ev = kernel.state(399, t1, t2)
    h = np.cross((mp - ep).T, (mv - ev).T)
    tt1, tt2 = _tt(times)
    hf = np.einsum("nij,nj->ni", rotation(frame, tt1, tt2), h)
    # Ascending node direction: ecliptic pole z cross h = (-h_y, h_x, 0).
    node = np.stack([-hf[:, 1], hf[:, 0], np.zeros(len(times))], axis=-1)
    if np.any(np.hypot(node[:, 0], node[:, 1]) == 0):
        raise AriaError("UNDEFINED_POSITION", "Lunar orbit plane coincides with the ecliptic")
    return node


def point_vectors(kernel: Kernel, point: str, times: list[ResolvedTime], frame: str) -> Any:
    """Direction vectors of the north-type points in the requested ecliptic frame."""
    if point == "north_node_mean":
        return _mean_point_vectors(mean_node_rad(times), times, frame)
    if point == "black_moon_lilith_mean":
        return _mean_point_vectors(mean_apogee_rad(times), times, frame)
    if point == "north_node_true":
        return _true_node_vectors(kernel, times, frame)
    raise AriaError("UNSUPPORTED_POINT", point)


def _lon_lat(v: Any) -> tuple[Any, Any]:
    lon = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360
    lat = np.degrees(np.arctan2(v[:, 2], np.hypot(v[:, 0], v[:, 1])))
    return lon, lat


def point_coordinates(
    kernel: Kernel, point: str, times: list[ResolvedTime], frame: str
) -> tuple[Any, Any, Any]:
    """Longitude, latitude (degrees) and signed longitude rate (degrees per TT day)."""
    if frame not in ECLIPTIC_FRAMES:
        raise AriaError("UNSUPPORTED_FRAME", "Calculated points require an ecliptic frame")
    if point.startswith("south_node_"):
        # Exact antipode of the corresponding north node: +180 degrees, mirrored
        # latitude, identical rate (no separately differentiated rounding noise).
        lon, lat, rate = point_coordinates(kernel, "north_" + point[6:], times, frame)
        return (lon + 180.0) % 360.0, -lat + 0.0, rate
    lon, lat = _lon_lat(point_vectors(kernel, point, times, frame))
    if point == "north_node_true" or frame == "mean_ecliptic_of_date":
        # Zero by definition: the osculating node lies on the output ecliptic, and the
        # mean points lie on the mean ecliptic of date. Avoid rounding residue.
        lat = np.zeros_like(lat)

    def shifted(days: float) -> Any:
        moved = [t.shift(days, earth_rotation=False) for t in times]
        sl, _ = _lon_lat(point_vectors(kernel, point, moved, frame))
        return (sl - lon + 180) % 360 - 180

    h = RATE_STEP_DAYS
    d: list[Any] = [shifted(s) for s in (-2 * h, -h, h, 2 * h)]
    rate = (d[0] - 8 * d[1] + 8 * d[2] - d[3]) / (12 * h)
    return lon, lat, rate


def supported_points() -> tuple[str, ...]:
    return tuple(POINT_DEFINITIONS)
