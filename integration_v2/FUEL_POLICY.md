# Fuel endurance across rolling windows

The old dynamic model required every tanker to be at the airfield at the end
of each proposed horizon. That rule has been removed. Both tankers and scoopers
now use the same configurable time-based endurance constraint.

## Water and fuel locations

| Resource | Tanker | Scooper |
| --- | --- | --- |
| Suppression water | Airfield; two stationary intervals to refill by default | Configured water cell; one stationary interval by default |
| Fuel | Airfield | Airfield |

For `inputs/growing_fire`, the airfield is row 11, column 0, and the water
source is row 11, column 11. A scooper water refill does not reset its fuel
clock. Returning to the airfield does not automatically replenish water.

## Default and command

Both aircraft start with 30 minutes of endurance. The existing launcher now
uses this policy automatically:

```powershell
.\integration_v2\.venv\Scripts\python.exe .\integration_v2\inputs\growing_fire\run_scenario.py
```

To set endurance explicitly:

```powershell
.\integration_v2\.venv\Scripts\python.exe .\integration_v2\inputs\growing_fire\run_scenario.py --fuel-endurance-minutes 30
```

The unit is simulated minutes, not solver wall-clock time or the count of
optimisation solves. Ten three-minute execution prefixes represent 30 minutes;
ten two-minute prefixes in the growing-fire example represent 20 minutes.

The default growing-fire run stops after 16 simulation minutes. To run longer:

```powershell
.\integration_v2\.venv\Scripts\python.exe .\integration_v2\inputs\growing_fire\run_scenario.py --total-steps 40
```

Fire can reach the boundaries of this small synthetic landscape on longer runs.

## Constraint and state carry

`airborne_steps` is zero at the airfield. At every subsequent sampled boundary:

```text
At the airfield:        airborne_steps = 0
Away from the airfield: airborne_steps = previous_airborne_steps + 1
```

Flight, waiting, drops and water refills away from the airfield consume the
same interval budget. An interval ending in an airfield arrival must also fit
inside the endurance before the reset. Refuelling is instantaneous in this
first approximation; there is no separate landing/fuel-service action, fuel
volume or speed-dependent burn model.

The usable interval count is `floor(endurance_minutes / step_minutes)`.
Every planned state must also retain enough intervals to fly home directly
using the model's Manhattan distance and aircraft speed. This reserve applies
even when home arrival would be beyond the forecast horizon. For example, an
aircraft with two minutes left cannot be placed three minutes from base.

Only executed fuel use is carried into the next solve. Replanning does not
reset the clock. `airborne_steps` is included in initial/final aircraft states,
window metadata and executed-state JSON. Route entries additionally expose
`fuel_remaining_minutes`. The summary plot includes remaining fuel endurance.

Thirty minutes is a maximum time away between actual airfield visits, not a
requirement to visit at global minutes 30, 60, etc. A visit at minute 12 resets
the clock then. Both aircraft must retain a feasible way home. Once the fire
is out, the controller recovers both types promptly, subject to the overall
simulation limit. Active fire windows have no terminal-airfield constraint.

The previous restriction against a service crossing the execution boundary
remains. Fuel counters persist across windows; partially completed water
services are not introduced by this change. The old inherited static field
`return_scoopers` no longer governs the dynamic policy.

The two-pass objective remains burning cell-minutes first, then distance while
preserving the primary result. Fuel is a constraint, not a new objective.

## Automated verification

The complete dynamic test suite passed: **43 tests**. New tests cover:

- Both types ending an active planning horizon away from the airfield.
- An empty tanker returning, refilling and dropping within six intervals
  without being forced back again at the horizon end.
- Both types carrying a six-minute test budget across three executed prefixes,
  then returning and resetting by that deadline.
- Both types starting a window at minute 29 away from base and having to return
  in the very next interval under the production 30-minute budget.
- Scooping increasing water while consuming fuel time, without a fuel reset.
- Rejecting a route that can fly out but lacks enough fuel to return beyond
  the planning horizon.
- Independent replay rejecting a fabricated fuel reset away from base.
- Actual controller state carry, not just one isolated MILP.
- Prompt recovery of both types after extinction and invalid endurance inputs.

Tests used a shorter six-minute budget where helpful to exercise deadlines in
small models. The production default is 30 minutes. Command used:

```powershell
.\integration_v2\.venv\Scripts\python.exe -m pytest integration_v2/tests -q -p no:cacheprovider --basetemp integration_v2/outputs/pytest_fuel_final
```

Gurobi tests require the Windows account matching the installed academic
licence. A sandbox-account attempt failed on that username mismatch before
the successful run. An earlier pass emitted a non-fatal pytest cache warning;
the final 43-test pass disabled that cache and completed without warnings.

## Native FARSITE and Gurobi scenario

The updated growing-fire case completed 16 simulated minutes in
`outputs/growing_fire/20261110T072927Z_d06b34/` using the installed DLL and Gurobi.
All eight plans passed independent replay. Four windows proved both objectives
optimal; four returned feasible incumbents within the 20-second window budget.

The tanker completed drops at minutes 2 and 4, reached the airfield at minute 5,
refilled water during minutes 6-8, and completed two further drops at minutes
10 and 12. It therefore resumed suppression after its initial water was used.
The scooper made four drops and three water refills. Its fuel clock increased
through those water refills, reaching 16 at the simulation limit. The tanker
clock reset at the airfield and reached eight at the limit.

The final state was 19 burning, 12 extinguished and 113 unburned cells. This is
a reference execution, not an asserted optimal strategy for the whole run.
The 16-minute native case demonstrates state carry and water reuse; the tests
above separately exercise the 30-minute return deadline.
