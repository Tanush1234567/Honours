# A first flight-execution experiment with Salabim

The first question to test is whether five aircraft could reach their assigned
drop and refill sites on the schedule Gurobi proposes. The saved minute-66 run
provides a fixed set of assignments and a baseline of 52 completed drops.

## One clock and two loops

1. At the planning boundary, Python takes the actual aircraft and fire state.
   FARSITE forecasts spread and Gurobi proposes targets, sources and visits for
   the next six minutes.
2. One persistent Salabim environment advances through the next three minutes.
   Each aircraft is a component. The component travels, requests a service site,
   waits, receives service and logs its release or departure time. The airfield
   loader and scooping lane are capacity-limited resources. Capacity one at
   each site is a useful first experimental setting.
3. At each fire sampling boundary, apply only completed releases to the
   eligible area, using the simulated location, heading and litres. For a first
   implementation, credit a release at the first fire sample at or after its
   timestamp, and log that rounding delay. Water and fuel consumed in transit
   or service stay consumed. Update the perimeter and barriers from this
   execution before the next forecast.
4. At the next planning boundary return position, heading, remaining water and
   fuel, phase of flight, destination, queue position and remaining service
   time. Lock the unfinished leg or service until its earliest release time.
   Keep the same environment, resource queues and aircraft across windows.
   Choose one owner for water and fuel accounting, and reconcile its events
   against independent replay.

For example, if two tankers reach one loading point together, the first starts
loading and the second waits. When the clock reaches a commitment boundary, the
second aircraft may still be queued. Its next feasible drop shifts even if
Gurobi previously scheduled both aircraft to depart with full tanks.

## Three experiments in order

| Experiment | Inputs and check | What it measures |
|---|---|---|
| Replay the saved routes | Use fixed leg and service durations. Start with unlimited service capacity and reproduce the original drop counts, litres and times. Then limit the loader and scooping lane individually. | How much lateness and lost delivery capacity come from shared infrastructure alone. |
| Add flight phases | Give each aircraft cruise, turn/setup, approach, release and departure phases. Use projected distances, aircraft-specific speeds and a bounded turn rate. Carry unfinished phases across planning boundaries. Model fuelling and water loading as separate services with an explicit overlap rule. | Which planned drops require an infeasible turn, insufficient reserve, or more time for an approach than the grid allows. |
| Close the loop, then add uncertainty | Send observed delays and earliest next availability to the next solve. Once deterministic replay is stable, vary measured service or travel durations and compare policies with common random seeds. | Whether replanning recovers delayed drops and which changes reduce burning cell-minutes without shifting excessive delay to another aircraft. |

Record planned and actual drop times, useful litres on target, queue time by
site, fuel reserve on landing, service utilisation and burning cell-minutes.
Compare the open-loop replay and the closed-loop policy on the same ignition,
weather, demand rule and solver budget. Label service times, rates and capacities
as experimental assumptions until supported by aircraft and site data. Salabim
supplies the event and resource machinery. Aircraft performance equations and
their calibration would come from the project.

The Salabim manual documents the relevant building blocks.
[Aircraft components](https://salabim.org/manual/Component.html),
[shared resources](https://www.salabim.org/manual/Resource.html) and
[measurement monitors](https://www.salabim.org/manual/Monitor.html).
