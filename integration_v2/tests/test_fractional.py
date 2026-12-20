from dataclasses import replace
import numpy as np
import pytest
from shapely.geometry import box
from integration_v2.scenario import prepare_scenario
from test_dynamic import example, snapshot, solve


def test_area_threshold_overlap_and_legacy_mode():
    world, ref, cfg = example()
    c = (2, 2)
    polygons = {i: box(60, 60, x, 90) for i, x in enumerate([75, 82.5, 90, 90], 1)}
    s = prepare_scenario(world, ref, cfg, snapshot(world), 2, perimeters=polygons)
    assert [s.demand_at(c, t) for t in (1, 2, 3)] == [450, 675, 900]
    half = s.credits_at(c, 1)[c]
    assert abs(2 * half - s.footprints[c][c]) <= 2
    assert half < s.credits_at(c, 2)[c] <= s.credits_at(c, 3)[c]
    old = prepare_scenario(world, ref, replace(cfg, demand_mode="full-cell"),
                           snapshot(world), 2, perimeters=polygons)
    assert old.demand_at(c, 1) == 900 and old.credits_at(c, 1)[c] == old.footprints[c][c]


def test_partial_extinction_persists_after_forecast_expansion():
    world, ref, cfg = example()
    c = (2, 2)
    # Carried partial water plus a small drop crosses the half-cell threshold only.
    cfg = replace(cfg, drop_volume_l=400)
    world.delivered_l[c] = 449
    half = box(60, 60, 75, 90)
    polygons = {1: half, 2: half, 3: box(60, 60, 90, 90), 4: box(60, 60, 90, 90)}
    s = prepare_scenario(world, ref, cfg, snapshot(world), 2, perimeters=polygons)
    _, replay = solve(s, lambda b: b.model.addConstr(b.drop[0, 0, 1] == 1))
    assert [g[c] for g in replay["states"]] == [1, 1, 2, 2, 2]
    assert 450 <= replay["delivered_history"][2][c] < 900
    world.grid = replay["states"][2]
    world.delivered_l = replay["delivered_history"][2].copy()
    prepare_scenario(world, ref, cfg, snapshot(world), 2)
    world.delivered_l[c] = 449
    with pytest.raises(ValueError, match="required water"):
        prepare_scenario(world, ref, cfg, snapshot(world), 2)


def test_partial_footprint_with_hole():
    from integration_v2.drop_pattern import _integrated_fraction
    outer, hole = box(-5, -4, 5, 4), box(-2, -1, 2, 1)
    mass = lambda g: _integrated_fraction(g, 0, 16, 20, 40)
    assert mass(outer.difference(hole)) == pytest.approx(mass(outer) - mass(hole))
