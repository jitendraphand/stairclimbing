# Can a tracked platform carry a seated person up and down a stairwell?

Paper study only. Nothing here has been built or tested, and no result below shows that the machine is safe to ride.

## Verdict

**Climbing a straight flight looks feasible. Turning on the landings is the obstacle, and landing size decides whether this machine can be used in your building at all.**

1. **It needs landings about 1.5 m deep and flights at least 1.0 m wide** to turn 180° between flights. Many stairwells have landings only as deep as the flight is wide, often 1.0 to 1.2 m, and it does not fit those. Even castors do not rescue it: the machine is 1.28 m long over its covers and must stand square to the next flight, which takes 1.31 m.
2. **Shortening it to fit costs tipping margin.** To stand square on a 1.22 m landing, the flat track run must drop from 920 to about 830 mm. The best rocking margin with a leaning rider then falls from about 7.2° to 4.1°.
3. **The landing arms are essential.** Without them the simulated machine falls over the top step edge, turning at over 115°/s. Going up it tips right over in 8 of 9 runs. Going down it stayed upright in all 9, but threw the seat to 28° to 42°. With them, and slow edges, it tilts at 3 to 6°/s and the seat stays within about 1.1° of level.
   - **Their reach sets the stair limit.** With a 120 kg rider leaning downhill they run out at 37.4°, so the limit is now 36° ([details](#over-the-top-and-bottom-edges)).
   - **Their strength now covers most drops I simulated, not all.** Slipping lugs can exceed the 3 kN test ([details](#sudden-loads-on-the-landing-arms)).
4. **Plain rubber friction is not enough.** 190 x 250 mm stairs need a grip coefficient of 0.76. The track lugs must hook the step edges. At 0.7 the model cannot climb, and slides down at about 0.5 m/s.
5. **Power and energy are easy.** Four floors up and down takes about 37 minutes and 50 Wh, about 12% of the usable battery. Slower edges and slower arms account for about 14 of those minutes.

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
| Machine | 150.6 kg empty, 270.6 kg loaded, 1277 x 640 mm over the track covers (1303 mm with the push handle), 920 mm flat track run | Saved CAD |
| Speed | 0.10 m/s on the flight, 0.04 m/s at both edges, 0.016 m/s while the weight passes over the top edge | CAD build steps |
| Landing arms | Lower the machine at 3°/s, swing 0 to 65° | CAD build steps |
| Seat levelling | 0 to 37.5°, about 8°/s | CAD figures |
| Battery | 24 V, 20 Ah, 512 Wh, of which 80% (410 Wh) is used | CAD figure, usable share assumed |
| Losses, actuator speeds, inertias, lug grip | See `physics/params.toml` | Assumed |

**Standards, from summaries and not checked against the full texts:**

- ISO 7176-28:2012 covers powered stair climbers. It tests on stairs pitched at 35°, or steeper if the maker declares it ([ISO sample](https://cdn.standards.iteh.ai/samples/45653/9b7042fc0bba475387a3f8c2db74b91a/ISO-7176-28-2012.pdf)). I could not see its stability limits, so **the margins below have no pass mark from a standard.**
- US building code: landing depth equal to the stair width, or 1219 mm if that is less ([summary](https://www.adacompliancepros.com/blog/minimum-stairway-landing-dimensions)). Sources disagree on the wording. A landing of that size is too short for this machine.
- Indian and UK landing rules: not verified. Sources conflicted on India's step sizes.

## Concepts compared

| Concept | Machine, kg | Lift energy per flight, Wh | Supports along the slope | Up-down ripple | Main catch |
|---|---|---|---|---|---|
| **Levelling tracks (picked)** | 151 | 1.9 | 2 to 3 | about 0 | Long, so it needs deep landings |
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
| Before the tracks rock onto the next edge, rider upright | 13.2° | 10.8° |
| Same, rider leaning 150 mm that way | 9.7° | 5.9° |
| Before it topples right over, leaning, anti-tip legs ignored | 19° | 49° |

- **Rocking is not toppling.** The raised track end lands on the next edge. In the simulation, the worst gentle stair rocked by about 1°.
- **The anti-tip legs** should raise the downhill figure to about 25°, after the machine first rocks about 5° onto them.
- **Gentle stairs are worse uphill.** On 150 x 300 mm the uphill margin is slightly negative (-2.0°) with the rider leaning back, so expect rocking there.
- **Sideways:** 36° upright, 33° leaning. This assumes both tracks on level steps.
- **Emergency stop** in 0.25 s equals about 2° of tilt. Eight stop positions each way, plus a sudden track jam, moved the machine by about 0.5° at most.

![Rocking margin on different stairs](figures/rocking_margin.png)

### Over the top and bottom edges

- **Uncontrolled**, the centre of gravity drops 85 mm and releases about 226 J in under a second. The seat leveller cannot keep up.
- **Arm reach is tight, and a lean uses it up.** The arms swing 65°. How much a 120 kg rider needs:

  | Stair | Leaning 150 mm downhill | Upright | Leaning uphill |
  |---|---|---|---|
  | 37.2° (190 x 250 mm) | 64.6° | 59.5° | 54.6° |
  | 38° (earlier CAD limit) | 66.2°, out of reach | 60.9° | 55.9° |

  In the simulation of that 38° case, the arms hit their stop and the foot interlock halts the tracks. The machine does not fall, but it halts with its weight about 15 mm past the top edge, resting lightly on both feet. How to recover from there is not specified or simulated. **Limit stairs to 36°, or lengthen the arms.** At 45° the interlock also refuses. With it switched off, the machine partly falls, at 37°/s.
- **Arm load** peaks at about 0.91 kN for the pair, 0.97 kN with a leaning rider.
- **Slow edges work, but only with all three rules.** Peak tilt speed, 120 kg rider upright:

  | Rule at the edges | Top edge, up / down | Bottom edge, up / down | One flight, up / down |
  |---|---|---|---|
  | No slowing on the approach (0.10 m/s) | 5.5 / 3.3°/s | 7.3 / 9.9°/s | 79 / 71 s |
  | 0.04 m/s while a sensor sees the edge | 5.5 / 3.3°/s | 2.9 / 9.4°/s | 112 / 102 s |
  | And 0.016 m/s while the weight passes over the top | 3.4 / 3.3°/s | 2.9 / 9.4°/s | 121 / 107 s |
  | And stay slow until the tracks read level (specified) | 3.4 / 3.3°/s | 2.9 / 5.5°/s | 121 / 109 s |

- **The bottom edge still bumps on the way down.** Tilt speed passes 4°/s in short bumps of about 0.1 s, up to 5.8°/s (6.3°/s on 38° stairs), each tilting the machine by about 1°. They come from the tracks rolling off step corners, so going slower barely helps: 0.03 m/s still gives 5.3°/s. With a leaning rider, the top edge and the climb onto the first step also pass 4°/s: up to 4.4°/s on 37.2° stairs and 5.6°/s on 38°.
- **Start position does not matter.** Nine start positions spread over one step gave the same peaks to within 0.2°/s.
- **The seat stays level.** Peak seat tilt was 1.0° on 37.2° stairs and 1.1° on 38°, over both edges, up and down, with 45 and 120 kg riders leaning either way. One of those runs did not finish: the 38° climb with the 120 kg rider leaning downhill, described above.
- **If the machine rocks right back onto its anti-tip legs**, the 37.5° of levelling runs out. The seat then tilts to 4.3° on 37.2° stairs and 5.0° on 38° (geometry, not simulated). Reaching the 5° stop is the intended response there.
- **Bottom edge:** the machine is carried at both ends, so no fall appeared in any run.
- **Every trip crosses 16 top edges.** The arms are used so often that a rare fault still matters.

![Track pitch and seat tilt over a flight](figures/time_history.png)

### Sudden loads on the landing arms

**The arms cover the normal load three times over. Slipping lugs can still exceed what they were tested at.** In the CAD, one arm with one actuator was stress tested at 3 kN on one foot. The weakest part, the chassis mount, has a factor of 2.07 on yield, so it yields at about 6.2 kN. The actuator is specified to hold 18 kN, reached at about 3.8 kN on the foot. That comes first.

| Case, one arm taking everything | Load on the foot | Against the 3 kN test |
|---|---|---|
| Normal lowering, leaning rider | 0.97 kN | Within |
| Other arm lets go suddenly (hand estimate) | 1.5 kN | Within |
| Arms stop 4° or 8° short, foot interlock working | about 0.2 kN, stops before the edge | Within |
| Arms stop 4° short, interlock failed | 0.3 to 0.4 kN | Within |
| Arm slips 1° while lowering | 1.3 to 1.4 kN | Within |
| Seat leveller jammed or dead, interlocks failed | 1.4 to 1.9 kN | Within |
| Full load applied at once, no drop (hand estimate) | 1.9 kN | Within |
| Arms stop 8° short, interlock failed | 2.0 to 2.2 kN | Within |
| Arm slips 3° (about 20 mm) while lowering | 2.1 to 2.3 kN | Within |
| 45° stair, outside the limits, interlock failed | 2.7 to 3.4 kN | **Can exceed** |
| Lugs slip while descending | 2.8 to 3.7 kN | **Can exceed**, and close to the actuator's limit |

Ranges cover one tyre at 150 to 400 N/mm. The CAD asks for 250, which nobody has measured, and the damping is assumed.

**Drops, by a simple energy estimate that ignores all losses (so an upper figure):**

| Drop onto one foot | 150 N/mm | 250 N/mm (specified) | 400 N/mm |
|---|---|---|---|
| 2 mm | 2.2 kN | 2.4 kN | 2.6 kN |
| 5 mm | 2.5 kN | 2.8 kN | 3.2 kN |
| 10 mm | 2.9 kN | 3.4 kN | 3.9 kN |
| 20 mm | 3.6 kN | 4.2 kN | 5.0 kN |
| 50 mm | 4.9 kN | 6.0 kN | 7.3 kN |

With the specified tyre, a straight drop passes the 3 kN test at about 6 mm, the actuator's holding limit at about 14 mm, and yield at about 55 mm. The simulated 20 mm slip reached only about half the estimate, because the tracks and step edges take part of the load.

**So the arms rely on the interlocks and on the lugs not slipping.** Detecting slip matters as much as arm strength.

### Turning on the landings

| Flight width | Landing depth, turning on tracks | Landing depth, castors that also roll sideways |
|---|---|---|
| 0.9 m | no turn found, up to 2.6 m deep | 1.43 m |
| 1.0 m | 1.49 m | 1.38 m |
| 1.2 m | 1.49 m | 1.31 m |
| 1.5 m | 1.46 m | 1.31 m |

This includes 30 mm wall clearance and a 100 mm gap between flights, but no steering error, handrails, doors or helper. **Plan for 1.6 m or more in practice.**

- Spinning on the tracks takes about 800 N per track (51 N m per sprocket), 86% of the grip on a dry floor (0.7 assumed). It is marginal, will scuff the floor, and gets no easier with better grip because both scale together.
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
| Pull up the slope, with losses | 1.82 kN |
| Torque at the two sprockets together | 116 N m, 58 each against 120 rated |
| Power at the tracks / from the battery | 182 W / 303 W |
| Holding torque if one brake must do it all | 102 N m against 220 specified |
| Levelling moment, rider leaning and 10° of lag | 318 N m, 3.1 kN on the actuator pair against 6 kN rated each |
| One flight, simulated | 121 s up, 109 s down |
| Four floors up and back, 25 s per turn | 37 min (19 min up) |
| Energy: climbing / turning / electronics | 17 / 9 / 24 Wh |
| Reserve after one round trip | 88% of the usable 410 Wh |
| Motor heating over the climb, no cooling | about 8 °C |
| Brake heating if brakes alone absorbed the descent | about 45 °C in 1.5 kg of steel |

### Operating limits this suggests

- Stairs up to 36° with a rider leaning up to 150 mm, for example 180 x 250 mm. That keeps 3° of arm swing spare with a heavy rider leaning downhill. The earlier 38° limit needs the rider upright, or longer arms.
- Rider 45 to 120 kg. Lighter riders have more tipping margin.
- Belt fastened, since lean is what uses up the margin.
- Flights at least 1.0 m wide, landings at least 1.5 m deep on paper and 1.6 m in practice.
- Dry, sound step edges that the lugs can hook.

## What can go wrong

"Specified" means it is in the CAD or build steps, but not built or tested. None of it is proven.

| Failure | What the model shows | Meant to reduce it | Status |
|---|---|---|---|
| Landing arms do not deploy | Falls over the edge at over 115°/s and often tips over going up | Tracks stop at the top edge until both feet report load and both arm positions agree | Specified. The model has one combined foot, so it cannot check left against right |
| Arms run out of reach (steep stair, rider leaning downhill) | From 37.4° with a 120 kg rider. The interlock stops the machine right at the edge | Stair limit, chest strap, foot interlock | Limit lowered from 38° to 36° in the build steps. The 190 x 250 mm design stairs (37.2°) now need longer arms |
| One arm fails under load | All 0.97 kN on the other arm, up to 1.5 kN if it lets go suddenly | One arm and actuator sized for 3 kN | Stress tested in CAD only |
| Arms stop short or slip | 0.2 kN if the interlock works, up to 2.3 kN if not | Stop the tracks if the arms slip or stop short. Soft tyres | Tyre stiffness specified, not measured |
| Lugs lose the edge (worn, wet, rounded or carpeted) | Slides down at about 0.5 m/s with the belts at 0.1 m/s. Up to 3.7 kN on one arm | Pull test per step type. Detect slip. The brakes cannot help once the lugs slip | **Not resolved:** no slip detection is specified |
| Edge sensor misses an edge, or sees it late | At full speed, up to 9.9°/s at the bottom edge. The rear sensors sit about 130 mm behind the track nose, so without 150 mm of warning the climb onto the first step peaks at 4.7°/s instead of 2.9 | Paired sensors that stop on disagreement. The attendant should start each climb slowly | Specified. How the sensors tell the last step from the others is not |
| Tilt sensor fails to report level | Speeds up too early at the bottom, 9.4°/s | Stay slow until the sensor reads level | Specified |
| Leveller dead from the start | Seat reaches 39° and downhill margin falls to 2°. With the stop switched off, the arms still run out of reach and the foot interlock halts it at the edge | Stop at 5° of seat tilt | Specified, simulated |
| Leveller jams mid-flight | Harmless until the landing, then the seat tilts 38° | Same stop. **It must freeze the landing arms as well as the tracks** | Specified, simulated |
| Machine rocks back onto the anti-tip legs | Seat tilts 4.3 to 5.0° and may trip the 5° stop, as intended | Legs fully out within 1 m of leaving the floor, position switches | Specified, geometry only |
| Leveller hunts | An early controller without a dead band swung the machine back and forth while parked near an edge | 0.3° dead band and low gain, then check on hardware | Simulated only |
| Rider leans or slides | Rocking margins drop by about 3.5 to 5° | Lap belt and chest strap | Specified, strap strength not checked here |
| Someone is caught or the machine must stop | Stopping during a crossing holds position | Attendant hold-to-run paddle, rider and attendant stop buttons, 25 mm gaps beside and behind the seat | Specified. A stop relies on self-locking actuators |
| Power loss | Not simulated. One brake must hold 102 N m | Spring-applied brakes rated 220 N m each, spare battery pack, hand release only with the machine on a rated line | Specified. The recovery drill is untested |

Published friction for rubber on concrete is about 0.6 to 0.85 dry and 0.45 to 0.75 wet ([table](https://ecampusontario.pressbooks.pub/physicsfundamentals/back-matter/appendix/)). I found no measured figures for carpet, wood or a step nosing.

## What is not proven

- **Lug grip.** I assumed 1.2. It is the most important unknown.
- **3D behaviour:** climbing at an angle, one track slipping, or uneven, curved or damaged steps.
- **Impact forces.** The model's contacts are stiff, so its peaks (7 to 8 kN on a track in normal use, and the sudden arm loads above) depend on assumed stiffness.
- **Long stops.** The model's friction creeps about 1 mm/s when parked, so stopped runs are ended after 5 s. It cannot show whether a parked machine creeps.
- **Mass figures** come from CAD and include a 3.5 kg allowance for fasteners and wiring, and the inertias are estimates.
- **Sensing.** The simulated controller knows exactly where the step edge is.
- **Strength, fatigue, electrical and software safety, and rescue.** None is covered here.
- **Fire escape.** This was not studied as an evacuation device, and it occupies most of the stair.

The tests show that the model agrees with hand calculations and conserves energy to within 2.5%. They do not show that it matches a real machine.

## Next steps

1. Measure the stairwell. This decides whether to continue.
2. Pull-test a lugged belt on your actual step edges, dry and wet.
3. Build an unmanned rig with a 120 kg dummy, on a low flight with an overhead safety line. Test edge crossings and forced faults first.
4. Buy ISO 7176-28 and set pass marks from it.
5. Have a qualified engineer review the design before anyone rides it.

## Sources and method

Sources are linked where used and were read as search summaries, not in full. The model is in [`physics/`](../physics): `model.py` (statics and sizing), `sim.py` (2D simulation), `stairwell.py` (turning and trip) and `results.json` (every figure above).
