# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 DioneGate
"""RM-002/002 lunar points through the engine, batch, chart, CLI and schemas."""

import json
from dataclasses import replace
from pathlib import Path

import jsonschema
import pytest

from ariaephemeris import AriaError, Observer, PositionRequest, TimeInput
from ariaephemeris.cli import main
from ariaephemeris.points import POINT_DEFINITIONS

pytestmark = pytest.mark.kernel
ROOT = Path(__file__).resolve().parents[2]
POINTS = tuple(POINT_DEFINITIONS)
T = TimeInput(jd=(2451545.0, 0.0), scale="TT")


def schema(name):
    return json.loads((ROOT / "schemas" / f"{name}.json").read_text())


def as_json(value):
    # Validate the serialised JSON shape (tuples become arrays), as the CLI emits it.
    return json.loads(json.dumps(value))


def test_requests_without_points_are_unchanged(engine):
    plain = engine.positions(PositionRequest(T)).to_dict()
    explicit = engine.positions(PositionRequest(T, points=())).to_dict()
    assert plain == explicit
    assert "points" not in plain and not any(k.startswith("point_") for k in plain["metadata"])
    jsonschema.validate(as_json(plain), schema("positions-result-v1"))


def test_all_points_carry_definitions_and_validate_v2(engine):
    r = engine.positions(PositionRequest(T, points=POINTS))
    assert [p.point for p in r.points] == list(POINTS)
    for p in r.points:
        assert p.definition == POINT_DEFINITIONS[p.point]
        assert (p.frame, p.point_origin, p.position_mode) == (
            "true_ecliptic_of_date",
            "geocentric",
            "definition",
        )
        assert 0 <= p.longitude_deg < 360
    assert r.metadata["point_definitions"] == POINT_DEFINITIONS
    jsonschema.validate(as_json(r.to_dict()), schema("positions-result-v2"))
    by = {p.point: p for p in r.points}
    for kind in ("mean", "true"):
        n, s = by[f"north_node_{kind}"], by[f"south_node_{kind}"]
        assert abs((s.longitude_deg - n.longitude_deg - 180 + 180) % 360 - 180) < 1e-12
        assert s.longitude_rate_deg_day == n.longitude_rate_deg_day
    assert by["north_node_mean"].motion == "retrograde"
    assert by["north_node_true"].latitude_deg == 0.0


def test_points_only_request_and_scalar_batch_agreement(engine):
    r = PositionRequest(T, bodies=(), points=POINTS)
    times = [TimeInput(jd=(2451545.0 + d, 0.0), scale="TT") for d in (0, 3.7, 400.25)]
    batch = engine.positions_batch(r, times)
    for t, b in zip(times, batch, strict=True):
        assert b.bodies == ()
        single = engine.positions(replace(r, time=t))
        assert [p.longitude_deg for p in single.points] == [p.longitude_deg for p in b.points]
        assert [p.longitude_rate_deg_day for p in single.points] == [
            p.longitude_rate_deg_day for p in b.points
        ]


def test_true_node_station_classification(engine):
    # A true-node station nominated for the Horizons fixture lies in this week.
    rates = [
        engine.positions(
            PositionRequest(
                TimeInput(jd=(2451551.0 + 0.25 * k, 0.0), scale="TT"),
                bodies=(),
                points=("north_node_true",),
            )
        )
        .points[0]
        .longitude_rate_deg_day
        for k in range(12)
    ]
    assert min(rates) < 0 < max(rates)


def test_topocentric_points_remain_geocentric(engine):
    obs = Observer(51.5, -0.1)
    geo = engine.positions(PositionRequest(T, bodies=(), points=POINTS))
    topo = engine.positions(
        PositionRequest(
            T,
            bodies=(),
            points=POINTS,
            origin="topocentric",
            observer=obs,
            strict=False,
        )
    )
    assert [p.longitude_deg for p in topo.points] == [p.longitude_deg for p in geo.points]
    assert topo.metadata["point_origin"] == "geocentric"


def test_chart_includes_point_signs_and_houses(engine):
    t = TimeInput(jd=(2451545.0, 0.0), scale="TT", delta_t_seconds=64.0)
    c = engine.chart(PositionRequest(t, points=POINTS), Observer(51.5, -0.1))
    for p in POINTS:
        assert p in c.signs and 1 <= c.houses[p] <= 12
    assert all(p not in (a.body_a, a.body_b) for a in c.aspects for p in POINTS)
    jsonschema.validate(as_json(c.to_dict()), schema("chart-result-v2"))
    plain = engine.chart(PositionRequest(t), Observer(51.5, -0.1)).to_dict()
    assert "points" not in plain["positions"]


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"points": ("north_node_osculating",)}, "INVALID_REQUEST"),
        ({"points": ("north_node_true", "north_node_true")}, "INVALID_REQUEST"),
        ({"origin": "heliocentric", "position_mode": "geometric"}, "INVALID_REQUEST"),
        ({"frame": "icrs"}, "UNSUPPORTED_FRAME"),
        ({"time": TimeInput(jd=(2488500.0, 0.0), scale="TT")}, "OUT_OF_RANGE"),
        ({"time": TimeInput(jd=(2410000.0, 0.0), scale="TT")}, "OUT_OF_RANGE"),
    ],
)
def test_structured_failures(engine, change, code):
    base = PositionRequest(T, bodies=(), points=("north_node_mean", "north_node_true"))
    with pytest.raises(AriaError) as e:
        engine.positions(replace(base, **change))
    assert e.value.code == code


def test_birth_time_analysis_rejects_points(engine):
    t = TimeInput(
        value="2000-01-01T12:00:00",
        scale="UTC",
        time_accuracy="approximate",
        uncertainty_seconds=600.0,
    )
    with pytest.raises(AriaError) as e:
        engine.birth_time_analysis(PositionRequest(t, points=("north_node_mean",), strict=False))
    assert e.value.code == "INVALID_REQUEST"


def test_cli_points_request(engine, capsys, tmp_path):
    kernel = engine.kernel._spk.daf.file.name
    req = {
        "time": {"jd": [2451545.0, 0.0], "scale": "TT"},
        "bodies": ["moon"],
        "points": list(POINTS),
    }
    jsonschema.validate(req, schema("position-request-v2"))
    path = tmp_path / "req.json"
    path.write_text(json.dumps(req))
    assert main(["positions", "--kernel", kernel, "--request", str(path)]) == 0
    out = json.loads(capsys.readouterr().out)
    jsonschema.validate(out, schema("positions-result-v2"))
    assert [p["point"] for p in out["points"]] == list(POINTS)
