# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 DioneGate
"""RM-002/002 lunar points: definitions and contracts that need no kernel."""

import json
from pathlib import Path

import jsonschema
import numpy as np
import pytest

from ariaephemeris import AriaError, PositionRequest, TimeInput
from ariaephemeris.models import PointPosition, PositionsResult
from ariaephemeris.points import (
    POINT_DEFINITIONS,
    mean_apogee_rad,
    mean_node_rad,
    point_coordinates,
)
from ariaephemeris.time import resolve

ROOT = Path(__file__).resolve().parents[2]
ARCSEC = 1 / 3600


def _times(*jds: float):
    return [resolve(TimeInput(jd=(jd, 0.0), scale="TT")) for jd in jds]


def _iers2010(c0, coeffs, t):
    c1, c2, c3, c4 = coeffs
    return (c0 + (c1 * t + c2 * t**2 + c3 * t**3 + c4 * t**4) * ARCSEC) % 360


def test_mean_node_matches_iers_2010_text():
    # IERS Conventions (2010) eq. 5.43, written from the published text.
    times = _times(2415021.0, 2451545.0, 2488433.0)
    for t, om in zip(times, np.degrees(mean_node_rad(times)) % 360, strict=True):
        c = ((t.tdb1 - 2451545.0) + t.tdb2) / 36525
        ref = _iers2010(125.04455501, (-6962890.5431, 7.4722, 0.007702, -0.00005939), c)
        assert abs((om - ref + 180) % 360 - 180) < 1e-9


def test_mean_apogee_is_perigee_plus_180_from_iers_2010_text():
    times = _times(2415021.0, 2451545.0, 2488433.0)
    for t, ap in zip(times, np.degrees(mean_apogee_rad(times)) % 360, strict=True):
        c = ((t.tdb1 - 2451545.0) + t.tdb2) / 36525
        el = _iers2010(134.96340251, (1717915923.2178, 31.8792, 0.051635, -0.00024470), c)
        f = _iers2010(93.27209062, (1739527262.8478, -12.7512, -0.001037, 0.00000417), c)
        om = _iers2010(125.04455501, (-6962890.5431, 7.4722, 0.007702, -0.00005939), c)
        assert abs((ap - (f + om - el + 180) + 180) % 360 - 180) < 1e-9


def test_known_j2000_mean_values_and_rates_in_own_frame():
    (t,) = _times(2451545.0)
    lon, lat, rate = point_coordinates(None, "north_node_mean", [t], "mean_ecliptic_of_date")
    assert lon[0] == pytest.approx(125.04455, abs=1e-4)
    assert lat[0] == 0.0
    assert rate[0] == pytest.approx(-0.0529538, abs=1e-6)
    lon, lat, rate = point_coordinates(None, "black_moon_lilith_mean", [t], "mean_ecliptic_of_date")
    assert lon[0] == pytest.approx(263.35324, abs=1e-4)
    assert rate[0] > 0.11


def test_south_mean_node_is_exact_antipode_in_every_frame():
    times = _times(2420000.25, 2451545.0, 2470000.75)
    for frame in ("true_ecliptic_of_date", "mean_ecliptic_of_date", "ecliptic_j2000"):
        n = point_coordinates(None, "north_node_mean", times, frame)
        s = point_coordinates(None, "south_node_mean", times, frame)
        assert np.all(np.abs((s[0] - n[0] - 180 + 180) % 360 - 180) < 1e-12)
        assert np.array_equal(s[2], n[2])
        assert np.array_equal(s[1], -n[1] + 0.0)


def test_points_require_ecliptic_frames():
    with pytest.raises(AriaError) as e:
        point_coordinates(None, "north_node_mean", _times(2451545.0), "icrs")
    assert e.value.code == "UNSUPPORTED_FRAME"


def test_request_points_field_and_empty_result_shape():
    t = TimeInput(jd=(2451545.0, 0.0), scale="TT")
    assert PositionRequest(t).points == ()
    assert PositionRequest(t, points=["north_node_true"]).points == ("north_node_true",)
    with pytest.raises(AriaError):
        PositionRequest(t, points="north_node_true")
    assert "points" not in PositionsResult({}, ()).to_dict()


def test_v2_schemas_extend_v1_without_changing_it():
    v1 = json.loads((ROOT / "schemas/position-request-v1.json").read_text())
    v2 = json.loads((ROOT / "schemas/position-request-v2.json").read_text())
    assert "points" not in v1["properties"]
    assert set(v2["properties"]) == set(v1["properties"]) | {"points"}
    assert v2["properties"]["points"]["items"]["enum"] == list(POINT_DEFINITIONS)
    req = {"time": {"jd": [2451545.0, 0.0], "scale": "TT"}, "points": ["north_node_mean"]}
    jsonschema.validate(req, v2)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(req, v1)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**req, "frame": "icrs"}, v2)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**req, "origin": "heliocentric"}, v2)
    point = PointPosition(
        "north_node_mean",
        POINT_DEFINITIONS["north_node_mean"],
        125.0,
        0.0,
        -0.05,
        "retrograde",
        "true_ecliptic_of_date",
        "geocentric",
        "definition",
    )
    result = PositionsResult(
        {
            "engine_version": "0.1.0",
            "dataset_id": "x",
            "dataset_sha256": "x",
            "time": {},
            "frame": "true_ecliptic_of_date",
            "origin": "geocentric",
            "corrections": [],
            "qualification": "x",
        },
        (),
        (point,),
    ).to_dict()
    result = json.loads(json.dumps(result))
    jsonschema.validate(result, json.loads((ROOT / "schemas/positions-result-v2.json").read_text()))


def test_frozen_horizons_lunar_node_fixture_integrity():
    import hashlib

    base = ROOT / "data/fixtures/horizons/lunar-nodes"
    doc = json.loads((base / "lunar-node-reference-v1.json").read_text())
    assert doc["schema"] == "aria-lunar-node-reference-v1"
    assert doc["case_count"] == len(doc["cases"]) == 224
    assert sum(c["kind"] == "station" for c in doc["cases"]) == 24
    for src in doc["sources"]:
        raw = (base / src["file"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == src["sha256"]
        assert b"IAU76 obliquity of 84381.448 arcseconds" in raw
    assert all(0 <= c["reference"]["om_deg"] < 360 for c in doc["cases"])
