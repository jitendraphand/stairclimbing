"""Run everything, write results.json and the figures used in docs/feasibility.md."""
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import figures
from model import (antitip_margin, cg_on_slope, concepts, contact_scan, flat_run, landing, lean_shift,
                   load, pitch, side_margin, sizing, slope_margins, topple, variant)
from sim import edge_rates, simulate, summary
from stairwell import depth_bounds, length_tradeoff, min_landing_depth, skid_turn, trip

OUT = Path(__file__).parent / "results.json"


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)):
        return [clean(v) for v in o]
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (float, np.floating)):
        return None if not math.isfinite(o) else round(float(o), 4)
    return int(o) if isinstance(o, np.integer) else o


def scenarios(p):
    lean = p["rider"]["lean"] * p["rider"]["lean_fraction"]
    s0 = p["rider"]["s"]
    down_up = variant(p, rider__s=s0 - lean)
    lean_up = variant(p, rider__s=s0 + lean)
    light = variant(p, rider__mass=45.0)
    s38 = variant(p, stair__rise=.25 * math.tan(math.radians(38)))
    # moments for the faults, read off the normal runs
    up, dn = simulate(p, "up"), simulate(p, "down")
    mid = (p["stair"]["steps"] - 1) * p["stair"]["going"] / 2
    t_mid = float(up["t"][np.argmax(up["cg_x"] > mid)])
    t_low = float(up["t"][np.argmax((up["cg_x"] > 2 * mid) & (up["pitch"] < math.radians(20)))])
    t_lift = float(dn["t"][np.argmax(dn["pitch"] > math.radians(15))])
    runs = {
        "climb": (p, "up", {}), "descend": (p, "down", {}),
        "climb, landing arms not used": (p, "up", {"arm": False}),
        "descend, landing arms not used": (p, "down", {"arm": False}),
        "climb, rider leaning downhill": (down_up, "up", {}),
        "climb, rider leaning uphill": (lean_up, "up", {}),
        "descend, rider leaning downhill": (down_up, "down", {}),
        "descend, rider leaning uphill": (lean_up, "down", {}),
        "climb, 45 kg rider": (light, "up", {}), "descend, 45 kg rider": (light, "down", {}),
        "climb, leveller dead, no interlock": (p, "up", {"leveller": False}),
        "climb, leveller dead, stop at 5 deg": (p, "up", {"leveller": False, "tilt_stop": 5.0}),
        "climb, leveller jams mid-flight, no interlock": (p, "up", {"lev_fail_at": t_mid}),
        "climb, leveller jams mid-flight, stop at 5 deg": (p, "up", {"lev_fail_at": t_mid, "tilt_stop": 5.0}),
        "climb, grip 0.9": (p, "up", {"mu": 0.9}),
        "climb, grip 0.7": (p, "up", {"mu": 0.7}), "descend, grip 0.7": (p, "down", {"mu": 0.7}),
        "climb, stop while the arms lower": (p, "up", {"stop_at": t_low}),
        "descend, stop while the arms lift": (p, "down", {"stop_at": t_lift}),
        "climb 150x300 stair, rider leaning uphill": (variant(lean_up, stair__rise=.15, stair__going=.30), "up", {}),
        "climb 38 deg stair": (s38, "up", {}), "descend 38 deg stair": (s38, "down", {}),
        "climb 220x220 stair (45 deg)": (variant(p, stair__rise=.22, stair__going=.22), "up", {}),
        "climb 220x220 stair (45 deg), foot interlock off": (variant(p, stair__rise=.22, stair__going=.22), "up", {"feet": False}),
    }
    series, out = {}, {}
    for name, (q, d, kw) in runs.items():
        r = simulate(q, d, **kw)
        series[name], out[name] = r, summary(r)
        out[name]["edge_rate_deg_s"] = edge_rates(q, r)
        want = (q["stair"]["steps"] - 1) * q["stair"]["going"] + 0.75 if d == "up" else -0.75
        out[name]["finished"] = bool((r["x"][-1] > want) if d == "up" else (r["x"][-1] < want)) and not r["tipped"]
    return series, out


def catch_force(static, gap, k):
    """Peak force when a load whose static share is `static` drops `gap` onto a
    spring k. Energy balance: static * (gap + x) = k x^2 / 2. An upper estimate:
    it ignores losses in the tracks, step edges and seat drive."""
    return static * (1 + math.sqrt(1 + 2 * k * gap / static))


def one_arm(p, static):
    """Can a drop put more on one arm than it was tested at? One arm takes all."""
    a, th = p["landing_arm"], pitch(p)[0]
    lim = a["tested_load"] * a["tested_factor"]
    need = landing(p)["arm_angle_needed_deg"]
    sims = []
    for k in (1.5e5, 2.5e5, 4e5):                       # one tyre, 2.5e5 is the CAD specification
        c = 0.3 * math.sqrt(k * 250)                    # about 15% damping, ASSUMED
        for kind, deg, kw in (("stops short at the edge", 4.0, {"arm_fix": need - 4}),
                              ("stops short at the edge", 8.0, {"arm_fix": need - 8}),
                              ("gives way while lowering", 1.0, {"arm_slip": 1.0}),
                              ("gives way while lowering", 3.0, {"arm_slip": 3.0})):
            for on in (False, True) if "edge" in kind else (True,):
                r = simulate(p, "up", arm_k=k, arm_c=c, feet=on, **kw)
                seen = r["arm_N"] * ((r["pitch"] < 0.12) | ("edge" in kind))   # only after the fault
                i = int(np.argmax(seen))
                f = float(seen[i])
                sims.append({"case": kind, "deg": deg, "foot_interlock": on, "stiffness_N_m": k, "peak_N": f,
                             "pitch_at_peak_deg": float(np.degrees(r["pitch"][i])),
                             "gap_mm": 1000 * a["length"] * math.radians(deg) * (
                                 math.cos(math.radians(need) - th) if "edge" in kind else 0.99),
                             "stopped_before_edge": bool(r["cg_x"].max() < (p["stair"]["steps"] - 1) * p["stair"]["going"]),
                             "yield_factor": lim / f, "tipped": r["tipped"]})
        steep = variant(p, stair__rise=.22, stair__going=.22)
        for kind, q, d, kw in (("lugs slip while descending", p, "down", {"mu": 0.7}),
                               ("45 deg stair, interlock off", steep, "up", {"feet": False}),
                               ("leveller dead, both interlocks off", p, "up", {"leveller": False, "feet": False}),
                               ("leveller jams, interlock off", p, "up", {"lev_fail_at": 50.0})):
            r = simulate(q, d, arm_k=k, arm_c=c, **kw)
            f = float(r["arm_N"].max())
            sims.append({"case": kind, "stiffness_N_m": k, "peak_N": f, "yield_factor": lim / f, "tipped": r["tipped"]})
    table = [{"gap_mm": g, **{f"k_{int(k / 1e3)}k": catch_force(static, g / 1000, k) for k in (1.5e5, 2.5e5, 4e5)}}
             for g in (0, 2, 5, 10, 20, 50)]
    return {"simulated": sims, "energy_method": table}


def no_arms(p):
    """Crossing the edge without the arms: does the outcome hold up when the
    rider's lean and the leveller's speed change?"""
    lean = p["rider"]["lean"] * p["rider"]["lean_fraction"]
    rows = []
    for d in ("up", "down"):
        for e in (-lean, 0.0, lean):
            for rate in (10.0, 15.0, 25.0):
                r = summary(simulate(variant(p, rider__s=p["rider"]["s"] + e, leveller__rate=rate), d, arm=False))
                rows.append({"direction": d, "rider_shift_m": e, "leveller_deg_s": rate, "tipped": r["tipped"],
                             "max_pitch_rate_deg_s": r["max_pitch_rate_deg_s"],
                             "max_seat_tilt_deg": r["max_deck_tilt_deg"]})
    return rows


def steepest(p, spare=0.0, lean=False):
    """Steepest stair (deg) the landing arms reach with `spare` degrees of swing left,
    for a 45 or 120 kg rider, upright or leaning 150 mm downhill."""
    e = -p["rider"]["lean"] * p["rider"]["lean_fraction"] if lean else 0.0
    best = 0.0
    for deg in np.arange(20, 46, 0.1):
        q = variant(p, stair__rise=0.25 * math.tan(math.radians(deg)), rider__s=p["rider"]["s"] + e)
        need = max(landing(variant(q, rider__mass=m))["arm_angle_needed_deg"] for m in (45.0, 120.0))
        if need <= p["landing_arm"]["max_angle"] - spare:
            best = deg
    return best


def edge_speed_rules(p):
    """Pitching rate and time per flight under different slow-down rules at the edges."""
    rules = {"no slow-down, 0.10 m/s": (0.10, 0.04, 0), "0.04 m/s everywhere at an edge, sensors only": (0.04, 0.04, 0),
             "and 0.016 m/s over the top edge": (0.04, 0.016, 0),
             "and slow until the tracks settle (used here)": (0.04, 0.016, 1),
             "same, 0.03 m/s": (0.03, 0.016, 1), "same, sensors with no look-ahead": (0.04, 0.016, 1)}
    out = {}
    for name, (v, c, st) in rules.items():
        q = variant(p, drive__edge_speed=v, drive__cross_speed=c, drive__slow_until_settled=st)
        if "look-ahead" in name:
            q = variant(q, drive__edge_look=0.0)
        out[name] = {}
        for d in ("up", "down"):
            r = simulate(q, d)
            s = summary(r)
            out[name][d] = {**edge_rates(q, r), "peak_arm_N": s["peak_arm_N"], "duration_s": s["duration_s"]}
    return out


def start_phases(p, n=9):
    """The same flight from n start positions spread over one step."""
    x_up, x_dn, g = -0.75, (p["stair"]["steps"] - 1) * p["stair"]["going"] + 1.0, p["stair"]["going"]
    rows = []
    for d, x0, sgn in (("up", x_up, -1), ("down", x_dn, 1)):
        for i in range(n):
            r = simulate(p, d, start=x0 + sgn * i * g / n)
            s = summary(r)
            rows.append({"direction": d, "phase": i, **edge_rates(p, r), "peak_arm_N": s["peak_arm_N"],
                         "max_seat_tilt_deg": s["max_deck_tilt_deg"], "tipped": r["tipped"]})
    return rows


def seat_tilt(p):
    """Peak seat tilt on the two steepest stairs, with leans, both ways, and rocked onto the legs."""
    lean = p["rider"]["lean"] * p["rider"]["lean_fraction"]
    out = {}
    for deg in (math.degrees(pitch(p)[0]), 38.0):
        s = variant(p, stair__rise=p["stair"]["going"] * math.tan(math.radians(deg)))
        rows = []
        for m in (120.0, 45.0):
            for e in (-lean, 0.0, lean):
                q = variant(s, rider__mass=m, rider__s=p["rider"]["s"] + e)
                for d in ("up", "down"):
                    r = simulate(q, d)
                    top = (q["stair"]["steps"] - 1) * q["stair"]["going"]
                    rows.append({"rider_kg": m, "shift_m": e, "direction": d,
                                 "seat_deg": summary(r)["max_deck_tilt_deg"], "edge_rate_deg_s": edge_rates(q, r),
                                 "finished": bool(r["cg_x"][-1] > top + 0.5 if d == "up" else r["cg_x"][-1] < -0.5),
                                 "arm_swing_needed_deg": landing(q)["arm_angle_needed_deg"]})
        out[f"{deg:.1f}"] = {"runs": rows, "worst_deg": max(x["seat_deg"] for x in rows),
                             "rocked_onto_legs_deg": max(0.0, deg + antitip_margin(s)["rock_first_deg"]
                                                         - p["deck"]["max_tilt"])}
    return out


def estops(p):
    """Stop at 8 phases of one nosing spacing, going down and up, normal and locked."""
    d = pitch(p)[1]
    out = {}
    for label, t_stop in (("normal stop 0.25 s", 0.25), ("track jams 0.02 s", 0.02)):
        q = variant(p, drive__estop_time=t_stop)
        for direc in ("down", "up"):
            r = simulate(q, direc)
            mid = (p["stair"]["steps"] - 1) * p["stair"]["going"] * (0.62 if direc == "down" else 0.40)
            t0 = float(r["t"][np.argmax(r["cg_x"] < mid if direc == "down" else r["cg_x"] > mid)])
            worst = {"pitch_excursion_deg": 0.0, "deck_deg": 0.0, "tipped": False, "creep_mm": 0.0}
            for i in range(8):
                ts = t0 + i * d / p["drive"]["speed"] / 8
                r = simulate(q, direc, stop_at=ts, T=ts + 4)
                k = r["t"] > ts
                worst["pitch_excursion_deg"] = max(worst["pitch_excursion_deg"],
                                                   float(np.degrees(np.abs(r["pitch"][k] - pitch(p)[0]).max())))
                worst["deck_deg"] = max(worst["deck_deg"], float(np.degrees(np.abs(r["deck"][k]).max())))
                worst["tipped"] |= r["tipped"]
                worst["creep_mm"] = max(worst["creep_mm"], float(1000 * abs(r["x"][-1] - r["x"][k][100])))
            out[f"{direc}, {label}"] = worst
    return out


def envelope(p):
    """Worst-phase margin with the worst lean, for stair geometry, rider mass and CG."""
    stairs = [(.150, .300), (.170, .280), (.175, .250), (.190, .250), (.195, .250), (.200, .240), (.220, .220)]
    rows = []
    for rise, going in stairs:
        for m in (45, 75, 100, 120):
            q = variant(p, stair__rise=rise, stair__going=going, rider__mass=float(m))
            e = lean_shift(q)
            a, b, c = slope_margins(q, shift=-e), slope_margins(q, shift=e), slope_margins(q)
            rows.append({"rise": rise, "going": going, "pitch_deg": a["pitch_deg"], "rider_kg": m,
                         "down_deg": c["down_deg"], "up_deg": c["up_deg"],
                         "down_lean_deg": a["down_deg"], "up_lean_deg": b["up_deg"],
                         "worst_deg": min(a["down_deg"], b["up_deg"]),
                         "arm_deg": landing(q)["arm_angle_needed_deg"],
                         "tilt_ok": a["pitch_deg"] <= p["deck"]["max_tilt"]})
    cg = []
    for ds in np.arange(-0.15, 0.151, 0.05):
        q = variant(p, rider__s=p["rider"]["s"] + ds)
        m = slope_margins(q)
        cg.append({"rider_shift_m": ds, "down_deg": m["down_deg"], "up_deg": m["up_deg"]})
    return rows, cg


def turning(p):
    res = {}
    res["turn"] = {"bounds": depth_bounds(p), "skid": skid_turn(p)}
    res["turn"]["min_depth_by_flight_width"] = {
        f"{w:.2f}": {"skid": min_landing_depth(p, w), "sideways too": min_landing_depth(p, w, omni=True)}
        for w in (0.9, 1.0, 1.1, 1.2, 1.35, 1.5)}
    ends = p["envelope"]["length"] - flat_run(p)
    L = np.arange(0.60, 1.11, 0.02)
    res["length_tradeoff"] = {"flat_run": L, "margin_deg": length_tradeoff(p, L),
                              "margin_no_lean_deg": length_tradeoff(p, L, False),
                              "depth_flight_1.2": [min_landing_depth(p, 1.2, length=x + ends, fine=False) for x in L],
                              "depth_square": [depth_bounds(p, x + ends)["square_up_m"] for x in L]}
    return res


def main():
    p = load()
    th, _ = pitch(p)
    res = {"sizing": sizing(p), "slope": slope_margins(p),
           "slope_lean_down": slope_margins(p, shift=-lean_shift(p)),
           "slope_lean_up": slope_margins(p, shift=lean_shift(p)),
           "deck_locked_level_with_chassis": slope_margins(p, psi=th), "antitip": antitip_margin(p),
           "topple": topple(p), "topple_lean_down": topple(p, -lean_shift(p)), "topple_lean_up": topple(p, lean_shift(p)),
           "side_deg": side_margin(p), "side_lean_deg": side_margin(p, p["rider"]["lean"]),
           "landing": landing(p), "landing_30mm_past": landing(p, 0.03), "concepts": concepts(p)}
    _, n, m = contact_scan(p)
    res["contacts"] = {"min": n.min(), "max": n.max(), "share_with_3": float((n >= 3).mean())}
    a = p["drive"]["speed"] / p["drive"]["estop_time"]
    res["estop_equivalent_tilt_deg"] = math.degrees(math.atan(a * math.cos(th) / 9.81))
    simulate(p, "up", T=.1)                             # compile once, then share the cached code
    pool = ProcessPoolExecutor()
    jobs = {k: pool.submit(f, p) for k, f in (
        ("no_arms", no_arms), ("edge_speed_rules", edge_speed_rules), ("start_phases", start_phases),
        ("seat_tilt", seat_tilt), ("estop", estops), ("envelope", envelope), ("turning", turning))}
    series, res["scenarios"] = scenarios(p)
    r = series["descend, grip 0.7"]
    k = (r["x"] > 0.4) & (r["x"] < 1.4)
    res["slide_speed_m_s"] = np.median(np.abs(np.gradient(r["x"], r["t"][1])[k])) / math.cos(th)
    r = series["climb 150x300 stair, rider leaning uphill"]
    k = (r["x"] > 0.6) & (r["x"] < 1.6)
    res["gentle_stair_rock_deg"] = np.degrees(np.ptp(r["pitch"][k]))
    steady = max(v["peak_arm_N"] for k, v in res["scenarios"].items() if ("lean" in k or "38 deg" in k) and "150x300" not in k)
    A = p["landing_arm"]
    res["one_arm_catch"] = one_arm(p, steady)
    res["one_arm_limits"] = {"steady_worst_N": steady, "other_arm_lets_go_N": 1.5 * steady,
                             "sudden_zero_gap_N": 2 * steady,
                             "yield_at_N": A["tested_load"] * A["tested_factor"],
                             "actuator_hold_limit_N": A["actuator_hold"] / A["actuator_ratio"],
                             "actuator_move_limit_N": A["actuator_move"] / A["actuator_ratio"]}
    res["no_arms"] = jobs["no_arms"].result()
    res["steepest_stair_deg"] = {f"{s:.0f} deg spare" + (", leaning" if e else ""): steepest(p, s, e)
                                 for s in (0.0, 1.0, 3.0) for e in (False, True)}
    res["edge_speed_rules"] = jobs["edge_speed_rules"].result()
    res["start_phases"] = jobs["start_phases"].result()
    res["seat_tilt"] = jobs["seat_tilt"].result()
    res["estop"] = jobs["estop"].result()
    res["envelope"], res["cg_sweep"] = jobs["envelope"].result()
    res.update(jobs["turning"].result())
    pool.shutdown()
    s = res["scenarios"]
    res["trip"] = trip(p, s["climb"]["duration_s"], s["descend"]["duration_s"])
    res = clean(res)
    OUT.write_text(json.dumps(res, indent=1))
    figures.make(p, series, res)
    return res


if __name__ == "__main__":
    r = main()
    for k in ("sizing", "slope", "slope_lean_down", "slope_lean_up", "deck_locked_level_with_chassis", "antitip", "topple", "topple_lean_down", "topple_lean_up",
              "side_deg", "side_lean_deg", "landing", "landing_30mm_past", "contacts", "turn", "trip", "estop"):
        print(k, json.dumps(r[k]))
    for k, v in r["scenarios"].items():
        print(k, json.dumps(v))
    for e in r["envelope"]:
        print(json.dumps(e))
    print(json.dumps(r["cg_sweep"]))
    print(json.dumps(r["length_tradeoff"]))
