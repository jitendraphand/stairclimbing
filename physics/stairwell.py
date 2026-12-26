"""Stairwell questions: does it turn on the landing, and what does a whole trip cost?"""
import math

import numpy as np
from numba import njit

from model import G, cg_on_slope, flat_run, pitch, sizing, total_mass


# ---------- turning on a half landing ----------
# Plan view: landing 0<X<D, 0<Y<W. The arriving flight is X<0, Y<flight (goes
# down, so the machine may overhang it). The departing flight is X<0,
# Y>W-flight and is solid. The machine must end square to it, uphill end first.
@njit(cache=True)
def _search(D, W, wf, L, B, cgo, clr, omni, cell, NA, hr, hw):
    na = NA
    da = 2 * math.pi / na
    x0, nx, ny = -0.9, int((D + 0.9) / cell) + 2, int(W / cell) + 2
    seen = np.zeros((na, nx, ny), np.bool_)
    qx = np.empty(na * nx * ny); qy = np.empty(na * nx * ny); qa = np.empty(na * nx * ny, np.int64)
    # outline samples
    m = 0
    P = np.empty((160, 2))
    for i in range(33):
        u = -0.5 + i / 32
        for v in (-0.5, 0.5):
            P[m] = (u * L, v * B); m += 1
        if i % 2 == 0:
            for v in (-0.5, 0.5):
                P[m] = (v * L, u * B); m += 1

    def ok(x, y, a):
        c, s = math.cos(a), math.sin(a)
        if x + c * cgo < 0.15:                     # keep the CG on the landing
            return False
        for k in range(m):
            X, Y = x + c * P[k, 0] - s * P[k, 1], y + s * P[k, 0] + c * P[k, 1]
            if X > D - clr or Y < clr or Y > W - clr:
                return False
            if X < 0 and Y > wf - clr:
                return False
        for v in (-hw, hw):                        # push handle: walls only, it clears the steps
            X, Y = x + c * (L / 2 + hr) - s * v, y + s * (L / 2 + hr) + c * v
            if X > D - clr or Y < clr or Y > W - clr:
                return False
        return True
    x, y = 0.16 - cgo, wf / 2
    if not ok(x, y, 0.0):
        return False
    h = t = 0
    qx[t], qy[t], qa[t] = x, y, 0; t += 1
    seen[0, int((x - x0) / cell), int(y / cell)] = True
    while h < t:
        x, y, ia = qx[h], qy[h], qa[h]; h += 1
        a = ia * da
        if ia == na // 2 and abs(y - (W - wf / 2)) < 0.03 and x < L / 2 + 0.05:
            return True
        for mv in range(10 if omni else 8):
            st, dj, lat = 0.0, 0, 0.0
            if mv < 2: st = 1.5 * cell * (1 - 2 * mv)
            elif mv < 4: dj = 1 - 2 * (mv - 2)
            elif mv < 8: st, dj = 1.5 * cell * (1 - 2 * (mv % 2)), 1 - 2 * ((mv - 4) // 2)
            else: lat = 1.5 * cell * (1 - 2 * (mv - 8))
            am = a + 0.5 * dj * da
            X = x + st * math.cos(am) - lat * math.sin(am)
            Y = y + st * math.sin(am) + lat * math.cos(am)
            ja = (ia + dj) % na
            i, j = int((X - x0) / cell), int(Y / cell)
            if i < 0 or j < 0 or i >= nx or j >= ny or seen[ja, i, j]:
                continue
            if not (ok(X, Y, ja * da) and ok(0.5 * (x + X), 0.5 * (y + Y), am)):
                continue
            seen[ja, i, j] = True
            qx[t], qy[t], qa[t] = X, Y, ja; t += 1
    return False


def min_landing_depth(p, flight=None, length=None, width=None, omni=False, fine=True):
    """Smallest landing depth on which a 180 degree turn is found (10 mm steps).

    fine=False searches a coarser grid, which reads up to about 50 mm too deep."""
    b, e = p["building"], p["envelope"]
    wf = flight or b["flight_width"]
    L, B = length or e["length"], width or e["width"]
    W = 2 * wf + b["well_gap"]
    cgo = cg_on_slope(p, 0.0)[0] - e["centre_s"]
    grid = (0.012, 180) if fine else (0.02, 120)
    grid += (e["handle_reach"], e["handle_half_width"])
    lo, hi = 0.8, 2.6
    if not _search(hi, W, wf, L, B, cgo, b["wall_clearance"], omni, *grid):
        return math.inf
    while hi - lo > 0.01:
        mid = (lo + hi) / 2
        if _search(mid, W, wf, L, B, cgo, b["wall_clearance"], omni, *grid):
            hi = mid
        else:
            lo = mid
    return hi


def depth_bounds(p, length=None):
    """No-search bounds: square to the next flight; spinning about the centre."""
    L, B, c = length or p["envelope"]["length"], p["envelope"]["width"], p["building"]["wall_clearance"]
    return {"square_up_m": L + c, "spin_m": math.hypot(L, B) + 2 * c}


def skid_turn(p, mu=None):
    """Scrub moment turning on the spot, evenly loaded track of length L."""
    mu = p["friction"]["floor"] if mu is None else mu
    W, L, g = total_mass(p) * G, flat_run(p), p["track"]["gauge"]
    M = mu * W * L / 4
    pull = M / g
    return {"moment_Nm": M, "pull_per_track_N": pull, "grip_per_track_N": mu * W / 2,
            "grip_used": pull / (mu * W / 2), "energy_per_180_J": M * math.pi}


# ---------- track length against tipping ----------
def length_tradeoff(p, lengths, lean=True):
    """Best achievable tip margin (levelled CG placed ideally) for each flat run."""
    from model import lean_shift
    th, d = pitch(p)
    _, h = cg_on_slope(p, th)
    e = lean_shift(p) if lean else 0.0
    out = []
    for L in lengths:
        a = L / 2 - d                                  # CG to each limiting nosing
        dx = a * math.cos(th) - e
        out.append(min(math.degrees(math.atan2(dx, h + a * math.sin(th))),
                       math.degrees(math.atan2(dx, h - a * math.sin(th)))))
    return np.array(out)


# ---------- a whole trip ----------
def trip(p, up_s, down_s, turn_s=25.0, battery=None):
    """Climb every floor and come back. up_s/down_s: simulated seconds per flight,
    landing run-on included."""
    b, st, dr = p["building"], p["stair"], p["drive"]
    n = b["floors"] * b["flights_per_floor"]
    H = n * st["steps"] * st["rise"]
    W, z = total_mass(p) * G, sizing(p)
    slope = n * st["steps"] * z["spacing_m"]
    turns = 2 * (n - 1)
    lift = W * H
    up = (lift + dr["belt_loss"] * W * slope) / dr["efficiency"]
    turn = turns * skid_turn(p)["energy_per_180_J"] / dr["efficiency"]
    T = n * (up_s + down_s) + turns * turn_s
    standby = dr["standby_power"] * T
    total = (up + turn + standby) / 3600                # no credit for regeneration
    use = dr["battery_wh"] * dr["usable"]
    return {"flights": n, "height_m": H, "turns": turns, "landing_crossings": 2 * n,
            "bottom_transitions": 2 * n, "time_min": T / 60, "climb_min": (n * up_s + turns / 2 * turn_s) / 60,
            "climb_Wh": up / 3600, "turn_Wh": turn / 3600, "standby_Wh": standby / 3600,
            "total_Wh": total, "trips_per_charge": use / total, "reserve_after_one": 1 - total / use,
            "motor_loss_W_climbing": z["battery_power_W"] - z["belt_power_W"],
            "descent_heat_kJ": lift / 1000 - dr["belt_loss"] * W * slope / 1000,
            # adiabatic: 6 kg of gearmotor climbing, 1.5 kg of brake steel doing the whole descent
            "motor_rise_K": (up - lift - dr["belt_loss"] * W * slope) / (6 * 480),
            "brake_only_rise_K": lift / (1.5 * 480)}
