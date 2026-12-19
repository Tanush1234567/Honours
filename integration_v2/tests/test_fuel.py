"""Fuel deadlines must survive replanning and remain independent of water."""
import copy
import pytest

from integration_v2.optimisation import build_model, solve_model
from integration_v2.orchestrator import run_rolling
from integration_v2.replay import replay_and_validate
from integration_v2.scenario import World, prepare_scenario
from test_dynamic import example, snapshot, solve, RecordingEngine


@pytest.mark.parametrize("kind", ["tanker", "scooper"])
def test_active_horizon_can_finish_away_from_airfield(kind):
    world, ref, cfg = example(num_tankers=int(kind == "tanker"),
                              num_scoopers=int(kind == "scooper"))
    scenario = prepare_scenario(world, ref, cfg, snapshot(world), 2)

    def force(b):
        b.model.addConstr(b.row[0, cfg.horizon_steps] == 2)
        b.model.addConstr(b.col[0, cfg.horizon_steps] == 2)

    result, _ = solve(scenario, force)
    assert result["routes"][f"{kind}_0"][-1]["airborne_steps"] > 0


def test_empty_tanker_can_refill_and_drop_without_terminal_return():
    world, ref, cfg = example(horizon_steps=6)
    world.aircraft["tanker_0"].update(row=2, col=2, water_l=0, airborne_steps=4)
    scenario = prepare_scenario(world, ref, cfg, snapshot(world), 2)
    result, replay = solve(scenario)
    actions = result["actions"]
    assert any(a["kind"] == "refill" and a["start_step"] == 2 for a in actions)
    assert any(a["kind"] == "drop" and a["end_step"] == 6 for a in actions)
    assert replay["states"][-1][2, 2] == 2
    assert result["routes"]["tanker_0"][-1]["row"] == 2


@pytest.mark.parametrize("kind", ["tanker", "scooper"])
def test_fuel_clock_survives_windows_and_forces_return(kind):
    world, ref, cfg = example(num_tankers=int(kind == "tanker"),
                              num_scoopers=int(kind == "scooper"), fuel_endurance_minutes=6)
    name = f"{kind}_0"
    for index in range(3):
        scenario = prepare_scenario(world, ref, cfg, snapshot(world), 2)

        def force(b):
            for t in (1, 2):
                cell = cfg.airfield if index == 2 and t == 2 else (4, 4)
                b.model.addConstr(b.row[0, t] == cell[0])
                b.model.addConstr(b.col[0, t] == cell[1])

        result, replay = solve(scenario, force)
        route = result["routes"][name]
        assert route[0]["airborne_steps"] == index * 2
        assert route[1]["airborne_steps"] == index * 2 + 1
        assert route[2]["airborne_steps"] == (0 if index == 2 else index * 2 + 2)
        world = World(replay["states"][2], replay["delivered_history"][2],
                      {name: {k: route[2][k] for k in ("row", "col", "water_l", "airborne_steps")}},
                      world.step + 2)


def test_scooping_water_does_not_reset_fuel():
    world, ref, cfg = example(num_tankers=0, num_scoopers=1, water_cells=((4, 4),))
    world.aircraft["scooper_0"].update(row=4, col=4, water_l=0, airborne_steps=3)
    scenario = prepare_scenario(world, ref, cfg, snapshot(world), 2)
    result, _ = solve(scenario, lambda b: b.model.addConstr(b.refill[0, (4, 4), 0] == 1))
    point = result["routes"]["scooper_0"][1]
    assert point["water_l"] == 5000
    assert point["airborne_steps"] == 4
    assert point["fuel_remaining_minutes"] == 26


@pytest.mark.parametrize("kind", ["tanker", "scooper"])
def test_thirty_minute_budget_requires_return_before_next_interval(kind):
    world, ref, cfg = example(num_tankers=int(kind == "tanker"),
                              num_scoopers=int(kind == "scooper"))
    name = f"{kind}_0"
    world.step = 29
    world.aircraft[name].update(row=4, col=4, airborne_steps=29)
    scenario = prepare_scenario(world, ref, cfg, snapshot(world), 2)
    result, _ = solve(scenario)
    point = result["routes"][name][1]
    assert (point["row"], point["col"]) == cfg.airfield
    assert point["airborne_steps"] == 0
    assert point["fuel_remaining_minutes"] == 30


def test_return_fuel_is_reserved_beyond_horizon():
    world, ref, cfg = example(fuel_endurance_minutes=6, tanker_speed_m_min=30)
    scenario = prepare_scenario(world, ref, cfg, snapshot(world), 2)
    b = build_model(scenario)
    try:
        # Four intervals suffice to fly out, but not to also get home on six.
        b.model.addConstr(b.row[0, 4] == 2)
        b.model.addConstr(b.col[0, 4] == 2)
        assert not solve_model(b)["has_solution"]
    finally:
        b.model.dispose()


def test_replay_rejects_free_fuel_reset():
    world, ref, cfg = example()
    scenario = prepare_scenario(world, ref, cfg, snapshot(world), 2)
    result, _ = solve(scenario, lambda b: b.model.addConstr(b.drop[0, 0, 1] == 1))
    bad = copy.deepcopy(result)
    bad["routes"]["tanker_0"][2].update(airborne_steps=0, fuel_remaining_minutes=30)
    with pytest.raises(ValueError, match="fuel clock"):
        replay_and_validate(scenario, bad)


def test_controller_carries_fuel_in_executed_state(tmp_path, monkeypatch):
    from integration_v2 import orchestrator
    world, ref, cfg = example(fuel_endurance_minutes=6, total_steps=6,
                              water_demand_l_m2=100)
    engine = RecordingEngine()
    original = orchestrator.solve_model

    def forced(b, directory):
        for t in (1, 2):
            cell = cfg.airfield if engine.seen[-1].step == 4 and t == 2 else (4, 4)
            b.model.addConstr(b.row[0, t] == cell[0])
            b.model.addConstr(b.col[0, t] == cell[1])
        return original(b, directory)

    monkeypatch.setattr(orchestrator, "solve_model", forced)
    result = run_rolling(world, ref, cfg, engine, tmp_path, make_plots=False)
    assert [w.aircraft["tanker_0"]["airborne_steps"] for w in engine.seen] == [0, 2, 4]
    assert result["final_aircraft"]["tanker_0"]["airborne_steps"] == 0


def test_both_aircraft_return_promptly_after_extinction(tmp_path):
    world, ref, cfg = example(num_scoopers=1)
    world.grid[:] = 0
    for name, point in world.aircraft.items():
        point.update(row=2, col=2 if name == "tanker_0" else 3, airborne_steps=2)
    result = run_rolling(world, ref, cfg, RecordingEngine(), tmp_path, make_plots=False)
    assert result["status"] == "EXTINGUISHED"
    for name, route in result["routes"].items():
        assert (route[1]["row"], route[1]["col"]) == cfg.airfield
        assert result["final_aircraft"][name]["airborne_steps"] == 0


@pytest.mark.parametrize("endurance", [0, -1, float("nan"), float("inf")])
def test_invalid_endurance_rejected(endurance):
    _, _, cfg = example(fuel_endurance_minutes=endurance)
    with pytest.raises(ValueError, match="fuel_endurance_minutes"):
        cfg.validate()
