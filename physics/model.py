"""Geometry, static stability and hand-calculation level sizing."""
import copy
import math
import tomllib
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

G = 9.81
HERE = Path(__file__).parent


def load(path=HERE / "params.toml"):
    with open(path, "rb") as f:
        return tomllib.load(f)


def variant(p, **changes):
    """Copy p with section__key changed, e.g. variant(p, rider__mass=80)."""
    q = copy.deepcopy(p)
    for k, v in changes.items():
        a, b = k.split("__")
        q[a][b] = v
    return q


# ---------- geometry ----------
def pitch(p):
    """Slope angle and nosing spacing along the slope."""
    r, g = p["stair"]["rise"], p["stair"]["going"]
    return math.atan2(r, g), math.hypot(r, g)


def flat_run(p):
    s = [r[0] for r in p["track"]["rollers"] if abs(r[1] - r[2]) < 1e-6]
    return max(s) - min(s)


def outline(p, n=24):
    """Convex outline of the belt loop, counter-clockwise, as (s, w)."""
    a = np.linspace(0, 2 * np.pi, 4 * n, endpoint=False) - np.pi / 2
    pts = np.vstack([np.c_[s + r * np.cos(a), w + r * np.sin(a)]
                     for s, w, r in p["track"]["rollers"]])
    return pts[ConvexHull(pts).vertices]


def profile(p, x):
    """Stair height: floor for x<0, then steps, then the top landing."""
    r, g, n = (p["stair"][k] for k in ("rise", "going", "steps"))
    k = np.clip(np.floor(np.asarray(x, float) / g + 1e-9) + 1, 0, n)
    return k * r


def nosings(p):
    r, g, n = (p["stair"][k] for k in ("rise", "going", "steps"))
    k = np.arange(n)
    return np.c_[k * g, (k + 1) * r]


# ---------- masses ----------
def upper(p):
    """Mass and CG (relative to the pivot, deck level) of deck plus rider."""
    d, r = p["deck"], p["rider"]
    m = d["mass"] + r["mass"]
    return m, (d["mass"] * d["s"] + r["mass"] * r["s"]) / m, \
        (d["mass"] * d["w"] + r["mass"] * r["w"]) / m


def total_mass(p):
    return p["chassis"]["mass"] + upper(p)[0]


def cg_offset(p, phi, psi=0.0):
    """Combined CG minus pivot in world axes; chassis pitch phi, deck pitch psi."""
    mu, us, uw = upper(p)
    mc = p["chassis"]["mass"]
    cs = p["chassis"]["s"] - p["deck"]["pivot_s"]
    cw = p["chassis"]["w"] - p["deck"]["pivot_w"]
    M = mu + mc
    x = mc * (cs * np.cos(phi) - cw * np.sin(phi)) + mu * (us * np.cos(psi) - uw * np.sin(psi))
    z = mc * (cs * np.sin(phi) + cw * np.cos(phi)) + mu * (us * np.sin(psi) + uw * np.cos(psi))
    return x / M, z / M


def cg_on_slope(p, theta, psi=0.0):
    """Where the vertical through the CG meets the track line (s), and the CG
    height above that point, for a machine lying on a slope theta."""
    ps, pw = p["deck"]["pivot_s"], p["deck"]["pivot_w"]
    dx, dz = cg_offset(p, theta, psi)
    x = ps * math.cos(theta) - pw * math.sin(theta) + dx
    z = ps * math.sin(theta) + pw * math.cos(theta) + dz
    s = x / math.cos(theta)
    return s, z - s * math.sin(theta)


# ---------- closed-form stability on the flight ----------
def slope_margins(p, theta=None, psi=0.0, shift=0.0):
    """Worst-phase tip margins on the slope with nosings at spacing d.

    The lowest nosing under the flat run can be as far as d from its rear end
    and the highest as far as d from its front end. Returns signed angles (deg):
    how much further gravity would have to tilt before the machine tips.
    shift = horizontal movement of the combined CG, positive uphill.
    """
    th, d = pitch(p)
    if theta is not None:
        th = theta
        d = p["stair"]["going"] / math.cos(th)
    L = flat_run(p)
    s, h = cg_on_slope(p, th, psi)
    x = s * math.cos(th) + shift
    z = s * math.sin(th) + h

    def ang(sc, sign):
        return math.degrees(math.atan2(sign * (x - sc * math.cos(th)), z - sc * math.sin(th)))
    return {"s_cg": s, "height": h, "pitch_deg": math.degrees(th), "spacing": d,
            "down_deg": ang(d, 1), "up_deg": ang(L - d, -1),
            "down_best_deg": ang(0.0, 1), "contacts_min": math.floor(L / d + 1e-9)}


def topple(p, shift=0.0, n=80):
    """What happens past the rocking limit, for each end of the machine.

    When the CG passes the last nosing under the flat run, the machine rocks
    until the raised belt end lands on the next nosing. This walks through every
    phase of travel and returns the smallest remaining tilt margin (deg)
    about whatever carries the end afterwards (anti-tip legs ignored).
    """
    th, d = pitch(p)
    L, o = flat_run(p), outline(p, 60)
    s, h = cg_on_slope(p, th)
    cg = np.array([s * math.cos(th) + shift, s * math.sin(th) + h])
    c, k = math.cos(th), math.sin(th)
    O = np.c_[c * o[:, 0] - k * o[:, 1], k * o[:, 0] + c * o[:, 1]]
    out = {}
    for name, sign in (("down", 1), ("up", -1)):
        worst = 90.0
        for t in np.linspace(0, d, n, endpoint=False):
            s0 = d - t if sign > 0 else L - d + t      # last nosing under the flat run
            s1 = -t if sign > 0 else L + t             # the next one, just off the end
            a, b = s0 * np.array([c, k]), s1 * np.array([c, k])

            def tilt(q):
                return math.degrees(math.atan2(sign * (cg[0] - q[0]), cg[1] - q[1]))
            first = tilt(a)
            r = np.hypot(*(O - a).T)
            hit = None
            if d <= r.max():
                # rotation that carries some outline point at radius d onto the nosing b
                tgt = math.atan2(*(b - a)[::-1])
                far = (O - a) @ (b - a) > 0
                for i in np.where(far)[0]:
                    j = (i + 1) % len(O)
                    if (r[i] - d) * (r[j] - d) <= 0 and r[i] != r[j]:
                        f = (d - r[i]) / (r[j] - r[i])
                        q = O[i] + f * (O[j] - O[i]) - a
                        w = sign * math.remainder(tgt - math.atan2(q[1], q[0]), 2 * math.pi)
                        if w > -1e-6 and (hit is None or w < hit):
                            hit = max(w, 0.0)
            if hit is None:
                worst = min(worst, first)
            else:
                worst = min(worst, max(first, tilt(b)))
        out[name] = worst
    return out


def antitip_margin(p):
    """Tip-back margin once the machine has rocked onto the anti-tip legs.

    The legs carry support down to s = -reach, so some nosing is always at or
    below s = d - reach. Rocking first closes the gap under the leg wheels.
    """
    th, d = pitch(p)
    a = p["antitip"]
    m = slope_margins(p)
    s_low = d - a["reach"]
    gap = a["wheel_w"] - a["wheel_radius"]
    rock = math.degrees(math.atan2(gap, d))
    dx = (m["s_cg"] - s_low) * math.cos(th)
    dz = (m["s_cg"] - s_low) * math.sin(th) + m["height"]
    return {"margin_deg": math.degrees(math.atan2(dx, dz)), "rock_first_deg": rock}


def lean_shift(p, lean=None):
    r = p["rider"]
    return (r["lean"] if lean is None else lean) * r["lean_fraction"] * r["mass"] / total_mass(p)


def side_margin(p, lean=0.0):
    h = p["deck"]["pivot_w"] + cg_offset(p, 0.0)[1]
    b = (p["track"]["gauge"] + p["track"]["belt_width"]) / 2
    return math.degrees(math.atan2(b - lean_shift(p, lean), h))


# ---------- drive, brake, leveller, battery ----------
def sizing(p):
    th, d = pitch(p)
    W = total_mass(p) * G
    dr, st = p["drive"], p["stair"]
    pull_g = W * math.sin(th)
    pull = pull_g + dr["belt_loss"] * W
    mu, us, uw = upper(p)
    r = p["rider"]
    # leveller moment about the pivot, rider leaning, plus 10 degrees of lag
    m_lev = mu * G * abs(us) + r["mass"] * r["lean_fraction"] * G * r["lean"]
    m_lag = m_lev + mu * G * uw * math.sin(math.radians(10))
    return {
        "weight_N": W, "slope_deg": math.degrees(th), "spacing_m": d,
        "friction_needed": math.tan(th),
        "pull_gravity_N": pull_g, "pull_total_N": pull,
        "drive_torque_total_Nm": pull * dr["drive_radius"],
        "belt_power_W": pull * dr["speed"],
        "battery_power_W": pull * dr["speed"] / dr["efficiency"],
        "brake_hold_one_side_Nm": pull_g * dr["drive_radius"],
        "leveller_moment_Nm": m_lag, "leveller_force_N": m_lag / p["leveller"]["lever"],
    }


# ---------- contact count along the flight ----------
def contact_scan(p, n=1000):
    """Over one nosing spacing of travel: nosings under the flat run and the
    downhill tip margin (deg) about the lowest of them."""
    th, d = pitch(p)
    L = flat_run(p)
    s, h = cg_on_slope(p, th)
    t = np.linspace(0, d, n, endpoint=False)
    first = d - t                                   # lowest nosing, from the rear end
    count = np.floor((L - first) / d + 1e-9) + 1
    dx = (s - first) * math.cos(th)
    dz = (s - first) * math.sin(th) + h
    return t, count, np.degrees(np.arctan2(dx, dz))


# ---------- landing crossing ----------
def arm_foot(p, alpha):
    """Lowest point of the landing-arm wheel when the machine lies on the slope:
    (s, depth below the track line measured square to it) for swing alpha (rad)."""
    a, (th, _) = p["landing_arm"], pitch(p)
    s = a["pivot_s"] + a["length"] * math.cos(alpha)
    w = a["pivot_w"] - a["length"] * math.sin(alpha)
    # the wheel touches a level landing directly below its centre
    return s - a["wheel_radius"] * math.sin(th), -(w - a["wheel_radius"] * math.cos(th))


def landing(p, past=0.0):
    """Closed-form crossing of the top edge with a levelled deck; `past` is how far
    the edge has moved downhill along the track beyond the balance point."""
    th, _ = pitch(p)
    s_edge = cg_on_slope(p, th)[0] - past
    s_flat = cg_on_slope(p, 0.0)[0]
    M = total_mass(p)
    ps, pw = p["deck"]["pivot_s"], p["deck"]["pivot_w"]

    def z(phi):     # CG height above the edge, which touches the track at s_edge
        return (ps - s_edge) * math.sin(phi) + pw * math.cos(phi) + cg_offset(p, phi)[1]
    drop = z(th) - z(0.0)
    arm = p["landing_arm"]
    need = None                                  # swing at which the wheel lands
    for al in np.radians(np.arange(0, 90, 0.05)):
        s, dep = arm_foot(p, al)
        if dep >= (s - s_edge) * math.tan(th):
            need = al
            break
    foot = arm["pivot_s"] + arm["length"] * math.cos(math.asin(
        min(1.0, (arm["pivot_w"] - arm["wheel_radius"]) / arm["length"])))   # when flat
    force = M * G * (s_flat - s_edge) / (foot - s_edge)
    return {"edge_s": s_edge, "cg_s_flat": s_flat, "cg_drop_m": drop, "energy_J": M * G * drop,
            "arm_angle_needed_deg": math.degrees(need) if need is not None else math.inf,
            "arm_angle_available_deg": arm["max_angle"], "arm_force_flat_N": force,
            "foot_ahead_of_flat_cg_m": foot - s_flat}


# ---------- concept comparison ----------
def concepts(p):
    """First-order comparison, same stair and rider. Machine masses and
    efficiencies are engineering assumptions, for ranking only."""
    _, d = pitch(p)
    H = p["stair"]["steps"] * p["stair"]["rise"]
    rows = []
    for name, m, eff, supports, ripple in (
            ("Levelling tracks", total_mass(p) - p["rider"]["mass"], .60, 2, 0.0),
            ("Tri-wheel cluster", 60, .65, 1, d / math.sqrt(3) * 0.5),  # hub arcs over each step
            ("Walking legs", 110, .35, 2, 0.02),
            ("Fixed rail stairlift", 90, .60, 3, 0.0)):
        rows.append({"concept": name, "machine_kg": m,
                     "lift_Wh": (m + p["rider"]["mass"]) * G * H / eff / 3600,
                     "min_supports_along_slope": supports, "vertical_ripple_m": ripple})
    return rows
