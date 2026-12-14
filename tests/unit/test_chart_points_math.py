# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 DioneGate
"""RM-002/004 chart-point geometry that needs no kernel."""

import math

import erfa
import numpy as np
import pytest

from ariaephemeris import AriaError, Observer, TimeInput
from ariaephemeris.astrology import angles, solar_altitude, vertex
from ariaephemeris.time import resolve


def _t(jd: float, dt: float = 64.0):
    # A UT1 input with delta-T yields both UT1 and TT without the engine or a kernel.
    return resolve(TimeInput(jd=(jd, 0.0), scale="UT1", delta_t_seconds=dt))


def _asc_textbook(theta: float, eps: float, phi: float) -> float:
    lam = math.atan2(
        math.cos(theta), -(math.sin(eps) * math.tan(phi) + math.cos(eps) * math.sin(theta))
    )
    east = -math.sin(theta) * math.cos(lam) + math.cos(theta) * math.sin(lam) * math.cos(eps)
    return math.degrees(lam + (math.pi if east < 0 else 0.0)) % 360


@pytest.mark.parametrize("lat", [-66.0, -45.0, -10.0, 0.0, 5.0, 23.0, 40.0, 60.0, 66.0])
def test_vertex_matches_colatitude_identity(lat):
    rng = np.random.default_rng(int(lat * 10) + 1000)
    for jd, lon in zip(rng.uniform(2415021, 2488433, 20), rng.uniform(-180, 180, 20)):
        t = _t(float(jd))
        theta = float(erfa.gst06a(t.ut11, t.ut12, t.tt1, t.tt2)) + math.radians(lon)
        eps = float(erfa.obl06(t.tt1, t.tt2) + erfa.nut06a(t.tt1, t.tt2)[1])
        colat = math.copysign(math.pi / 2 - abs(math.radians(lat)), lat if lat else 1.0)
        ref = _asc_textbook(theta + math.pi, eps, colat)
        got = vertex(Observer(lat, float(lon)), t)
        assert abs((got - ref + 180) % 360 - 180) < 1e-9
        # The Vertex lies on the western side, away from the Ascendant.
        asc = angles(Observer(lat, float(lon)), t)["ASC"]
        assert abs((got - asc + 180) % 360 - 180) > 1e-6


def test_solar_altitude_zenith_and_nadir():
    t = _t(2451545.0)
    obs = Observer(30.0, 0.0)
    theta = math.degrees(float(erfa.gst06a(t.ut11, t.ut12, t.tt1, t.tt2))) % 360
    assert solar_altitude(obs, t, theta, 30.0) == pytest.approx(90.0, abs=1e-9)
    assert solar_altitude(obs, t, (theta + 180) % 360, -30.0) == pytest.approx(-90.0, abs=1e-9)


def test_vertex_requires_specified_time_and_rejects_poles():
    with pytest.raises(AriaError) as e:
        vertex(Observer(90.0, 0.0), _t(2451545.0))
    assert e.value.code == "HOUSE_UNDEFINED"
    approx = resolve(
        TimeInput(
            value="2000-01-01T12:00:00Z",
            scale="UTC",
            time_accuracy="approximate",
            uncertainty_seconds=600.0,
            dut1_seconds=0.3,
        )
    )
    with pytest.raises(AriaError) as e:
        vertex(Observer(51.5, 0.0), approx)
    assert e.value.code == "TIME_DATA_UNAVAILABLE"
