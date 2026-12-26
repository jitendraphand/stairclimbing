"""Run everything, write results.json and the figures used in docs/feasibility.md."""
import json
import math
from pathlib import Path

import numpy as np

import figures
from model import (antitip_margin, cg_on_slope, concepts, contact_scan, flat_run, landing, lean_shift,
                   load, pitch, side_margin, sizing, slope_margins, topple, variant)
from sim import simulate, summary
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
        "climb, leveller jams mid-flight, no interlock": (p, "up", {"lev_fail_at": 22.0}),
        "climb, leveller jams mid-flight, stop at 5 deg": (p, "up", {"lev_fail_at": 22.0, "tilt_stop": 5.0}),
        "climb, grip 0.9": (p, "up", {"mu": 0.9}),
        "climb, grip 0.7": (p, "up", {"mu": 0.7}), "descend, grip 0.7": (p, "down", {"mu": 0.7}),
        "climb, stop while the arms lower": (p, "up", {"stop_at": 50.0}),
        "descend, stop while the arms lift": (p, "down", {"stop_at": 13.0}),
        "climb 150x300 stair, rider leaning uphill": (variant(lean_up, stair__rise=.15, stair__going=.30), "up", {}),
        "climb 220x220 stair (45 deg)": (variant(p, stair__rise=.22, stair__going=.22), "up", {}),
    }
    series, out = {}, {}
    for name, (q, d, kw) in runs.items():
        r = simulate(q, d, **kw)
        series[name], out[name] = r, summary(r)
        want = (q["stair"]["steps"] - 1) * q["stair"]["going"] + 0.75 if d == "up" else -0.75
        out[name]["finished"] = bool((r["x"][-1] > want) if d == "up" else (r["x"][-1] < want)) and not r["tipped"]
    return series, out


def estops(p):
    """Stop at 8 phases of one nosing spacing, going down and up, normal and locked."""
    d = pitch(p)[1]
    out = {}
    for label, t_stop in (("normal stop 0.25 s", 0.25), ("track jams 0.02 s", 0.02)):
        q = variant(p, drive__estop_time=t_stop)
        for direc, t0 in (("down", 33.0), ("up", 20.0)):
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
    stairs = [(.150, .300), (.170, .280), (.175, .250), (.190, .250), (.200, .240), (.220, .220)]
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
    series, res["scenarios"] = scenarios(p)
    r = series["descend, grip 0.7"]
    k = (r["x"] > 0.4) & (r["x"] < 1.4)
    res["slide_speed_m_s"] = np.median(np.abs(np.gradient(r["x"], r["t"][1])[k])) / math.cos(th)
    r = series["climb 150x300 stair, rider leaning uphill"]
    k = (r["x"] > 0.6) & (r["x"] < 1.6)
    res["gentle_stair_rock_deg"] = np.degrees(np.ptp(r["pitch"][k]))
    res["estop"] = estops(p)
    res["envelope"], res["cg_sweep"] = envelope(p)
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
