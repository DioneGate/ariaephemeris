# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 DioneGate
"""RM-002/004 chart points through the engine, CLI and schemas."""

import json
from pathlib import Path

import jsonschema
import pytest

from ariaephemeris import AriaError, Observer, PositionRequest, TimeInput
from ariaephemeris.cli import main
from ariaephemeris.points import CHART_POINT_DEFINITIONS

pytestmark = pytest.mark.kernel
ROOT = Path(__file__).resolve().parents[2]
CP = tuple(CHART_POINT_DEFINITIONS)
LONDON = Observer(51.5, -0.1)


def tt(jd: float) -> TimeInput:
    return TimeInput(jd=(jd, 0.0), scale="TT", delta_t_seconds=64.0)


def as_json(value):
    return json.loads(json.dumps(value))


def schema(name):
    return json.loads((ROOT / "schemas" / f"{name}.json").read_text())


def test_all_chart_points_and_exact_antipodes(engine):
    c = engine.chart(PositionRequest(tt(2451545.0), points=("north_node_true",) + CP), LONDON)
    p = {x.point: x for x in c.positions.points}
    assert [x.point for x in c.positions.points] == ["north_node_true", *CP]
    for name in CP:
        assert p[name].definition == CHART_POINT_DEFINITIONS[name]
        assert (p[name].frame, p[name].point_origin, p[name].position_mode) == (
            "true_ecliptic_of_date",
            "observer",
            "definition",
        )
        assert name in c.signs and 1 <= c.houses[name] <= 12
    for a, b in (("asc", "dsc"), ("mc", "ic"), ("vertex", "antivertex")):
        assert abs((p[b].longitude_deg - p[a].longitude_deg - 180 + 180) % 360 - 180) < 1e-12
        assert p[b].longitude_rate_deg_day == p[a].longitude_rate_deg_day
    assert p["asc"].longitude_deg == pytest.approx(c.angles_deg["ASC"], abs=1e-12)
    assert c.houses["asc"] == 1
    assert c.metadata["sect"]["definition"] == "sect-solar-altitude-v1"
    jsonschema.validate(as_json(c.to_dict()), schema("chart-result-v2"))


@pytest.mark.parametrize(("jd", "sect"), [(2451545.0, "day"), (2451545.5, "night")])
def test_fortune_follows_sect(engine, jd, sect):
    c = engine.chart(PositionRequest(tt(jd), bodies=("sun", "moon"), points=CP), LONDON)
    p = {x.point: x for x in c.positions.points}
    b = {x.body: x for x in c.positions.bodies}
    assert c.metadata["sect"]["sect"] == sect
    asc, sun, moon = p["asc"].longitude_deg, b["sun"].longitude_deg, b["moon"].longitude_deg
    day = (asc + moon - sun) % 360
    night = (asc + sun - moon) % 360
    expected = day if sect == "day" else night
    assert abs((p["part_of_fortune"].longitude_deg - expected + 180) % 360 - 180) < 1e-12
    assert abs((p["part_of_fortune_day"].longitude_deg - day + 180) % 360 - 180) < 1e-12


def test_fortune_without_luminaries_in_bodies(engine):
    c = engine.chart(PositionRequest(tt(2451545.0), bodies=("mars",), points=CP), LONDON)
    assert [b.body for b in c.positions.bodies] == ["mars"]
    with_lums = engine.chart(
        PositionRequest(tt(2451545.0), bodies=("sun", "moon"), points=CP), LONDON
    )
    a = {x.point: x.longitude_deg for x in c.positions.points}
    b = {x.point: x.longitude_deg for x in with_lums.positions.points}
    assert a == b


def test_chart_without_points_is_unchanged(engine):
    d = engine.chart(PositionRequest(tt(2451545.0)), LONDON).to_dict()
    assert "points" not in d["positions"] and "sect" not in d["metadata"]


@pytest.mark.parametrize(
    ("kwargs", "observer", "code"),
    [
        ({"frame": "ecliptic_j2000"}, LONDON, "UNSUPPORTED_FRAME"),
        ({}, Observer(90.0, 0.0), "HOUSE_UNDEFINED"),
        ({"points": ("vertex", "vertex")}, LONDON, "INVALID_REQUEST"),
        ({"points": ("vertex", "fortune")}, LONDON, "INVALID_REQUEST"),
    ],
)
def test_chart_point_failures(engine, kwargs, observer, code):
    req = {"points": ("vertex",), **kwargs}
    with pytest.raises(AriaError) as e:
        engine.chart(PositionRequest(tt(2451545.0), **req), observer)
    assert e.value.code == code


def test_positions_rejects_chart_points(engine):
    with pytest.raises(AriaError) as e:
        engine.positions(PositionRequest(tt(2451545.0), points=("part_of_fortune",)))
    assert e.value.code == "INVALID_REQUEST" and "chart()" in str(e.value)


def test_unknown_time_rejects_chart_points(engine):
    t = TimeInput(
        value="2000-01-01T12:00:00Z",
        scale="UTC",
        time_accuracy="approximate",
        uncertainty_seconds=600.0,
        dut1_seconds=0.3,
    )
    with pytest.raises(AriaError) as e:
        engine.chart(PositionRequest(t, points=("vertex",)), LONDON)
    assert e.value.code == "TIME_DATA_UNAVAILABLE"


def test_cli_chart_points(engine, capsys, tmp_path):
    kernel = engine.kernel._spk.daf.file.name
    req = {
        "time": {"jd": [2451545.0, 0.0], "scale": "TT", "delta_t_seconds": 64.0},
        "observer": {"latitude_deg": 51.5, "longitude_deg": -0.1},
        "points": list(CP),
    }
    jsonschema.validate(req, schema("chart-request-v2"))
    path = tmp_path / "chart.json"
    path.write_text(json.dumps(req))
    assert main(["chart", "--kernel", kernel, "--request", str(path)]) == 0
    out = json.loads(capsys.readouterr().out)
    jsonschema.validate(out, schema("chart-result-v2"))
    assert [p["point"] for p in out["positions"]["points"]] == list(CP)
