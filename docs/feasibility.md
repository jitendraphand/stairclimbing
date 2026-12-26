# Can a tracked platform carry a seated person up and down a stairwell?

Paper study only. Nothing here has been built or tested, and no result below shows that the machine is safe to ride.

## Verdict

**Climbing a straight flight looks feasible. Turning on the landings is the obstacle, and landing size decides whether this machine can be used in your building at all.**

1. **It needs landings about 1.5 m deep and flights at least 1.0 m wide** to turn 180° between flights. Many stairwells have landings only as deep as the flight is wide, often 1.0 to 1.2 m, and it does not fit those. Even castors do not rescue it: the machine is 1.26 m long and must stand square to the next flight, which takes 1.29 m.
2. **Shortening it to fit costs tipping margin.** To stand square on a 1.22 m landing, the flat track run must drop from 920 to about 850 mm. The best rocking margin with a leaning rider then falls from about 7.0° to 4.6°.
3. **The landing arms are essential.** Without them the simulated machine falls over the top step edge, turning at over 120°/s. It tips right over in most climbing runs and about half the descending ones. With them it tilts at under 10°/s and the seat stays within about 2.5° of level. **The arms still need work:** a fault that drops the machine onto them can exceed the load they were tested at ([details](#sudden-loads-on-the-landing-arms)).
4. **Plain rubber friction is not enough.** 190 x 250 mm stairs need a grip coefficient of 0.76. The track lugs must hook the step edges. At 0.7 the model cannot climb, and slides down at about 0.5 m/s.
5. **Power and energy are easy.** Four floors up and down takes about 22 minutes and 40 Wh, about 10% of the usable battery.

**Measure first:** landing depth, flight width, step rise and going, and nosing shape on every floor.

![Crossing the top edge with and without the landing arms](figures/top_edge.png)

## Requirements and assumptions

| Item | Value | Basis |
|---|---|---|
| Use | Building stairwell, up to 4 floors | Given |
| Rider | One, seated, up to 120 kg, facing downhill | Assumed |
| Helper | An attendant is always present | Assumed |
| Steps | Straight, up to 190 mm rise x 250 mm going, 37.2° | Assumed |
| Building | 3.04 m per floor, two flights of 8 steps, 180° turn at each landing | Assumed |
| "4 floors" | Four storeys climbed, 12.2 m | Assumed. Three storeys if you start on floor 1 |
| Machine | 143.9 kg empty, 263.9 kg loaded, 1259 x 640 mm, 920 mm flat track run | CAD figures, after its safety check |
| Speed | 0.10 m/s along the slope | CAD figure |
| Battery | 24 V, 20 Ah, 512 Wh, of which 80% (410 Wh) is used | CAD figure, usable share assumed |
| Losses, actuator speeds, inertias, lug grip | See `physics/params.toml` | Assumed |

**Standards, from summaries and not checked against the full texts:**

- ISO 7176-28:2012 covers powered stair climbers. It tests on stairs pitched at 35°, or steeper if the maker declares it ([ISO sample](https://cdn.standards.iteh.ai/samples/45653/9b7042fc0bba475387a3f8c2db74b91a/ISO-7176-28-2012.pdf)). I could not see its stability limits, so **the margins below have no pass mark from a standard.**
- US building code: landing depth equal to the stair width, or 1219 mm if that is less ([summary](https://www.adacompliancepros.com/blog/minimum-stairway-landing-dimensions)). Sources disagree on the wording. A landing of that size is too short for this machine.
- Indian and UK landing rules: not verified. Sources conflicted on India's step sizes.

## Concepts compared

| Concept | Machine, kg | Lift energy per flight, Wh | Supports along the slope | Up-down ripple | Main catch |
|---|---|---|---|---|---|
| **Levelling tracks (picked)** | 144 | 1.8 | 2 to 3 | about 0 | Long, so it needs deep landings |
| Three-wheel cluster | 60 | 1.1 | 1 at mid-step | about 90 mm | A helper or balance system must hold it up |
| Walking legs | 110 | 2.7 | 2 | about 20 mm | Complex, many failure points |
| Fixed-rail stairlift | 90 | 1.4 | rail | 0 | Installation in the stairwell, one rail path |

Masses other than the tracks, and all efficiencies, are my estimates for ranking only. A [survey of stair-climbing vehicles](https://www.mdpi.com/2218-6581/12/3/74/html) names the same families and says that no single type dominates.

Tracks win on the flight because at least two step edges always carry the machine and it can stop anywhere. **They lose on tight landings.** If yours are under 1.3 m, choose a different concept, not a tweaked version of this one.

## Results

### On the flight

Step edges are 314 mm apart along the slope. The tracks touch three of them for 93% of the travel and two for the rest. The worst moment is just after an edge leaves the end of the track.

| Extra tilt available on 190 x 250 mm, 120 kg rider | Downhill | Uphill |
|---|---|---|
| Before the tracks rock onto the next edge, rider upright | 13.0° | 10.7° |
| Same, rider leaning 150 mm that way | 9.4° | 5.7° |
| Before it topples right over, leaning, anti-tip legs ignored | 19° | 48° |

- **Rocking is not toppling.** The raised track end lands on the next edge. In the simulation, the worst gentle stair rocked by under 1°.
- **The anti-tip legs** should raise the downhill figure to about 25°, after the machine first rocks about 5° onto them.
- **Gentle stairs are worse uphill.** On 150 x 300 mm the uphill margin is slightly negative (-2.1°) with the rider leaning back, so expect rocking there.
- **Sideways:** 36° upright, 32° leaning. This assumes both tracks on level steps.
- **Emergency stop** in 0.25 s equals about 2° of tilt. Eight stop positions each way, plus a sudden track jam, moved the machine by less than 0.5°.

![Rocking margin on different stairs](figures/rocking_margin.png)

### Over the top and bottom edges

- **Uncontrolled**, the centre of gravity drops 86 mm and releases about 220 J in under a second. The seat leveller cannot keep up.
- **Arm reach is tight.** The arms need about 60° of their 65° swing on these stairs, 63° if the weight has gone 30 mm past the edge, and 65° on 200 x 240 mm stairs. They run out of reach at 39.8°, so **treat 38° as the steepest stair**, which leaves 3° spare. The 40° limit in the CAD notes leaves none. At 45° neither the arms nor the 42° leveller reach: the machine partly falls, at 39°/s.
- **Arm load** peaks at about 0.90 kN for the pair, 0.93 kN with a leaning rider.
- **Tilt speed is above the CAD's 4°/s target.** The arms lower the machine at about 3.5°/s, but it peaks at 7.6°/s as it settles onto them and 9.9°/s at the bottom edge, where the arms do not act. The model has no slow-down there. Slowing the tracks to roughly 0.04 m/s at the bottom edge should bring it under 4°/s, but I have not simulated that.
- **Bottom edge:** the machine is carried at both ends, so no fall appeared in any run.
- **Every trip crosses 16 top edges.** The arms are used so often that a rare fault still matters.

![Track pitch and seat tilt over a flight](figures/time_history.png)

### Sudden loads on the landing arms

**In normal use the arms are within their test load. In some faults they are not.** In the CAD, one arm was stress tested at 1.8 kN on one foot, with a factor of 2.0 on yield at its weakest part, the chassis mount. That puts yield at about 3.6 kN. Its actuator holds 9 kN, which is reached first, at about 2.0 kN on the foot.

| Case, worst case of one arm taking everything | Load on the foot |
|---|---|
| Normal lowering, leaning rider | 0.93 kN |
| Other arm lets go suddenly (hand estimate) | 1.4 kN |
| Arm slips 1° while lowering | 1.3 to 1.4 kN |
| Seat leveller jammed or dead, no interlock | 1.5 to 1.7 kN |
| Full load applied at once, no drop (hand estimate) | 1.9 kN |
| Arm slips 3° (about 20 mm) while lowering | 1.9 to 2.3 kN |
| Arms stop 4° short (about 24 mm) | 0.9 to 1.9 kN |
| Arms stop 8° short (about 48 mm) | 2.0 to 2.2 kN |
| Lugs slip while descending | 2.5 kN |
| 45° stair, outside the limits | 2.5 kN |

- **No simulated case reached yield**, but the worst leaves a factor of only about 1.4, and several exceed what the actuator is rated to hold.
- **The simulation is not the upper limit.** A simple energy estimate, which ignores all losses, gives 2.6 to 3.8 kN for a 10 mm drop and 3.1 to 4.9 kN for 20 mm. The stiffer the foot, the higher the load.
- **Ranges cover foot stiffness from 100 to 400 kN/m.** That stiffness and the damping are assumed, not measured.
- **Suggested changes:** test one arm and its mounts at 3 kN or more, add a spring or rubber stop at each foot, uprate the arm actuators, and do not let the weight cross the edge until both feet report load.

### Turning on the landings

| Flight width | Landing depth, turning on tracks | Landing depth, castors that also roll sideways |
|---|---|---|
| 0.9 m | no turn found, up to 2.6 m deep | 1.41 m |
| 1.0 m | 1.48 m | 1.36 m |
| 1.2 m | 1.48 m | 1.29 m |
| 1.5 m | 1.45 m | 1.29 m |

This includes 30 mm wall clearance and a 100 mm gap between flights, but no steering error, handrails, doors or helper. **Plan for 1.6 m or more in practice.**

- Spinning on the tracks takes about 780 N per track (50 N m per sprocket), 86% of the grip on a dry floor (0.7 assumed). It is marginal, will scuff the floor, and gets no easier with better grip because both scale together.
- Fourteen turns per round trip makes castors or a small turntable worth having even where tracks fit.

![Landing depth needed to turn](figures/turning.png)

![Track length against tipping margin and landing depth](figures/length_conflict.png)

**If your landings are too small, in order of preference:**

1. **Under about 1.3 m:** use a compact attendant-guided stair chair, or a rail stairlift built for the turns. One powered stair chair lists a [1 m minimum landing](https://www.stryker.com/ro/en/emergency-care/products/xpedition-powered-stair-chair.html).
2. **About 1.3 to 1.5 m:** redesign with track ends that fold up on the landing, plus castors. Folding both ends could bring the length to roughly 1.05 m. That adds a joint in a load path and needs its own study.
3. **1.5 m or more:** this machine is worth prototyping.

### Drive, brakes and battery

| Quantity | Result |
|---|---|
| Pull up the slope, with losses | 1.77 kN |
| Torque at the two sprockets together | 113 N m, 56 each against 120 rated |
| Power at the tracks / from the battery | 177 W / 296 W |
| Holding torque if one brake must do it all | 100 N m against 220 specified |
| Levelling moment, rider leaning and 10° of lag | 316 N m, 3.1 kN on the actuator pair against 6 kN rated each |
| One flight, simulated | 64 s up, 60 s down |
| Four floors up and back, 25 s per turn | 22 min (11.5 min up) |
| Energy: climbing / turning / electronics | 17 / 8 / 15 Wh |
| Reserve after one round trip | 90% of the usable 410 Wh |
| Motor heating over the climb, no cooling | about 8 °C |
| Brake heating if brakes alone absorbed the descent | about 44 °C in 1.5 kg of steel |

### Operating limits this suggests

- Stairs up to 38°, for example 195 x 250 mm. Not 200 x 240 mm (40°) or steeper.
- Rider 45 to 120 kg. Lighter riders have more tipping margin.
- Belt fastened, since lean is what uses up the margin.
- Flights at least 1.0 m wide, landings at least 1.5 m deep on paper and 1.6 m in practice.
- Dry, sound step edges that the lugs can hook.

## What can go wrong

| Failure | What the model shows | Meant to reduce it |
|---|---|---|
| Landing arms do not deploy | Falls over the edge and often tips over, up or down | Do not let the weight cross until both feet report load. Stop and reverse otherwise |
| One arm fails under load | All 0.93 kN on the other arm, up to 1.4 kN if it lets go suddenly | Size each arm and actuator for the sudden load, not the steady one |
| Arms stop short or slip, so the machine drops onto them | 1.3 to 2.3 kN, above the 1.8 kN arm test in the worse cases | See [sudden loads](#sudden-loads-on-the-landing-arms) |
| Leveller dead from the start | Seat reaches 39° and downhill margin falls to 2°. Arm load reaches 1.7 kN | Stop at 5° of seat tilt |
| Leveller jams mid-flight | Harmless until the landing, then the seat tilts 38° | Same stop. **It must freeze the landing arms as well as the tracks** |
| Leveller hunts | An early controller without a dead band swung the machine back and forth while parked near an edge | 0.3° dead band and low gain, then check on hardware |
| Lugs lose the edge (worn, wet, rounded or carpeted) | Slides down at about 0.5 m/s with the belts at 0.1 m/s, and loads the arms to 2.5 kN | Pull test per step type. Detect slip. The brakes cannot help once the lugs slip |
| Stop during an edge crossing | Holds position | Self-locking actuators |
| Power loss | Not simulated | Spring-applied brakes, manual release and a way to get the rider off mid-flight |

Published friction for rubber on concrete is about 0.6 to 0.85 dry and 0.45 to 0.75 wet ([table](https://ecampusontario.pressbooks.pub/physicsfundamentals/back-matter/appendix/)). I found no measured figures for carpet, wood or a step nosing.

## What is not proven

- **Lug grip.** I assumed 1.2. It is the most important unknown.
- **3D behaviour:** climbing at an angle, one track slipping, or uneven, curved or damaged steps.
- **Impact forces.** The model's contacts are stiff, so its peaks (7 kN on a track in normal use, and the sudden arm loads above) depend on assumed stiffness.
- **Mass figures** come from CAD, and the inertias are estimates.
- **Sensing.** The simulated controller knows exactly where the step edge is.
- **Strength, fatigue, electrical and software safety, and rescue.** None is covered here.
- **Fire escape.** This was not studied as an evacuation device, and it occupies most of the stair.

The tests show that the model agrees with hand calculations and conserves energy to within 2%. They do not show that it matches a real machine.

## Next steps

1. Measure the stairwell. This decides whether to continue.
2. Pull-test a lugged belt on your actual step edges, dry and wet.
3. Build an unmanned rig with a 120 kg dummy, on a low flight with an overhead safety line. Test edge crossings and forced faults first.
4. Buy ISO 7176-28 and set pass marks from it.
5. Have a qualified engineer review the design before anyone rides it.

## Sources and method

Sources are linked where used and were read as search summaries, not in full. The model is in [`physics/`](../physics): `model.py` (statics and sizing), `sim.py` (2D simulation), `stairwell.py` (turning and trip) and `results.json` (every figure above).
