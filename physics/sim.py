"""2D time-domain simulation of the machine on a real stair profile.

Two rigid bodies in the vertical plane: chassis (with tracks) and deck+rider,
joined at the levelling pivot. Coordinates: pivot x, z, chassis pitch, deck
pitch. The belt outline is rigid and touches every nosing, tread and landing
through a stiff damped contact with regularised Coulomb friction against the
moving belt. The leveller is a rate-limited, self-locking position servo and
the landing arm a rate-limited foot under the front of the chassis.
"""
import math

import numpy as np
from numba import njit

from model import G, cg_on_slope, nosings, outline, pitch, profile, upper

KN, CN = 4.0e5, 6.0e3          # contact stiffness N/m, damping N s/m (both tracks)
VS = 0.002                     # friction regularisation speed, m/s
KL, CL = 6.0e4, 1.5e3          # leveller N m/rad, N m s/rad


@njit(cache=True)
def _run(dt, nstep, every, y0, out, off, nrm, corner, rise, going, nst, mc, rcx, rcz, Ic,
         mu_, rux, ruz, Iu, fric, vcmd, acc, stop_t, stop_dec, lev_rate, lev_on, lev_fail_t,
         arm_on, arm_s, arm_w, arm_len, arm_r, arm_max, arm_rate, theta, mode, x_end, s_edge, s_flat,
         tilt_max, lev_stop, lev_gain, lev_db, KA, CA, arm_fix, arm_slip,
         v_edge, v_cross, look, settle, sen_lo, sen_hi, feet, f_seen):
    n = out.shape[0]
    y = y0.copy()               # x z phi psi  vx vz wphi wpsi
    H = nst * rise
    xtop = (nst - 1) * going
    beta = y[3] - y[2]          # leveller command (relative angle)
    ext = 0.0                   # landing-arm swing, rad
    vb = 0.0
    phase = 0
    W = np.zeros(6)             # drive, friction loss, contact loss, leveller, arm, spring energy
    rec = np.zeros((nstep // every + 1, 16))
    ir = 0
    tdone = theld = 0.0
    sgn = 1.0 if mode == 0 else -1.0
    for it in range(nstep):
        t = it * dt
        x, z, ph, ps_ = y[0], y[1], y[2], y[3]
        vx, vz, wp, wq = y[4], y[5], y[6], y[7]
        c, s = math.cos(ph), math.sin(ph)
        fx = fz = tq = 0.0
        spring = 0.0
        pdrive = pfric = pcont = 0.0
        nc = 0
        rear_x, front_x = 1e9, -1e9
        ft_sum = fn_sum = 0.0
        # nosings against the outline
        for k in range(nst + 0):
            rx, rz = corner[k, 0] - x, corner[k, 1] - z
            if abs(rx) > 1.6 or abs(rz) > 1.6:
                continue
            bx, bz = c * rx + s * rz, -s * rx + c * rz
            best, ib = -1e9, 0
            for i in range(n):
                dd = nrm[i, 0] * bx + nrm[i, 1] * bz - off[i]
                if dd > best:
                    best, ib = dd, i
            if best >= 0.0:
                continue
            nbx, nbz = -nrm[ib, 0], -nrm[ib, 1]        # pushes the body
            nx, nz = c * nbx - s * nbz, s * nbx + c * nbz
            pvx, pvz = vx - wp * rz, vz + wp * rx
            vn = pvx * nx + pvz * nz
            N = KN * -best - CN * vn
            if N <= 0.0:
                continue
            tx, tz = nz, -nx                             # forward along the underside
            slip = pvx * tx + pvz * tz - vb
            T = -fric * N * math.tanh(slip / VS)
            Fx, Fz = N * nx + T * tx, N * nz + T * tz
            fx += Fx; fz += Fz; tq += rx * Fz - rz * Fx
            spring += 0.5 * KN * best * best
            pcont += CN * vn * vn
            pfric += -T * slip
            pdrive += T * vb
            ft_sum += T; fn_sum += N
            if N > 20.0:
                nc += 1
                rear_x = min(rear_x, corner[k, 0]); front_x = max(front_x, corner[k, 0])
        # outline corners against floor, treads and landing
        for i in range(n):
            bx, bz = out[i, 0], out[i, 1]
            rx, rz = c * bx - s * bz, s * bx + c * bz
            wx, wz = x + rx, z + rz
            k = min(max(math.floor(wx / going + 1e-9) + 1.0, 0.0), float(nst))
            hgt = k * rise
            if wz >= hgt:
                continue
            pen = hgt - wz
            nx, nz = 0.0, 1.0
            if k > 0:
                face = (k - 1.0) * going
                if wx - face < pen:
                    pen = wx - face
                    nx, nz = -1.0, 0.0
                    if wx - face < 0.02 and hgt - wz < 0.02:
                        continue                          # the nosing test has this one
            pvx, pvz = vx - wp * rz, vz + wp * rx
            vn = pvx * nx + pvz * nz
            N = KN * pen - CN * vn
            if N <= 0.0:
                continue
            tx, tz = nz, -nx
            slip = pvx * tx + pvz * tz - vb
            T = -fric * N * math.tanh(slip / VS)
            Fx, Fz = N * nx + T * tx, N * nz + T * tz
            fx += Fx; fz += Fz; tq += rx * Fz - rz * Fx
            spring += 0.5 * KN * pen * pen
            pcont += CN * vn * vn
            pfric += -T * slip
            pdrive += T * vb
            ft_sum += T; fn_sum += N
            if N > 20.0:
                nc += 1
                rear_x = min(rear_x, wx); front_x = max(front_x, wx)
        # landing arm foot (a free roller)
        Fa = 0.0
        parm = pen_a = vn_a = 0.0
        if ext > 0.0:
            bx, bz = arm_s + arm_len * math.cos(ext), arm_w - arm_len * math.sin(ext)
            rx, rz = c * bx - s * bz, s * bx + c * bz - arm_r
            wx = x + rx
            hgt = min(max(math.floor(wx / going + 1e-9) + 1.0, 0.0), float(nst)) * rise
            pen = hgt - (z + rz)
            if pen > 0.0 and hgt >= H - 1e-6:
                vn = vz + wp * rx
                Fa = max(0.0, KA * pen - CA * vn)
                pen_a, vn_a = pen, vn
                fz += Fa; tq += rx * Fa
                spring += 0.5 * KA * pen * pen
        # ---- control ----
        cgx = x + (mc * (c * rcx - s * rcz) + mu_ * (math.cos(ps_) * rux - math.sin(ps_) * ruz)) / (mc + mu_)
        d_edge = cgx - xtop                               # CG past the top edge
        v_t = vcmd * sgn
        ext_v = 0.0
        x_lo, x_hi = x + c * sen_lo, x + c * sen_hi       # edge sensors
        if sgn > 0:
            x_hi += look
        else:
            x_lo -= look
        slow = x_lo <= 0.0 <= x_hi or x_lo <= xtop <= x_hi or (settle and 0.01 < ph < theta - 0.04)
        if slow:
            v_t = min(v_edge, vcmd) * sgn
        if arm_on:
            foot_x = x + c * (arm_s + arm_len * math.cos(ext)) - s * (arm_w - arm_len * math.sin(ext))
            if mode == 0:
                if phase == 0 and d_edge > -0.17 and foot_x > xtop + 0.05:
                    phase = 1
                if phase == 1:                            # reach for the landing
                    v_t = 0.0
                    ext_v = arm_rate
                    if Fa > 150.0 or (ext >= arm_max and not feet):
                        phase = 2
                elif phase == 2:                          # carry the CG over the edge
                    v_t = 0.0 if feet and Fa < f_seen else min(v_cross, vcmd)
                    ext_v = arm_rate * min(max((200.0 - Fa) / 200.0, -1.0), 1.0)
                    if feet and ext >= arm_max and Fa < f_seen:
                        phase = 8                         # out of reach: stay stopped
                    if d_edge > 0.03:
                        phase = 3
                elif phase == 3:                          # lower
                    v_t = 0.0
                    ext_v = 0.0 if arm_fix > 0.0 else -arm_rate
                    if arm_slip > 0.0 and ph < 0.12:      # let go, then catch
                        ext -= arm_slip
                        ext_v = 0.0
                        phase = 9
                    if ph < 0.004 and Fa < 60.0 or ext <= 0.0:
                        phase = 4
                elif phase == 4:
                    ext_v = -arm_rate * 2
                elif phase >= 8:                          # a fault stops the tracks
                    v_t = 0.0
            else:
                if phase == 0 and d_edge < (0.03 + (s_flat - s_edge)):
                    phase = 1
                if phase == 1:                            # push the front up
                    v_t = 0.0
                    ext_v = arm_rate
                    if ph > theta - 0.006 or ext >= arm_max:
                        phase = 2
                elif phase == 2:                          # back the CG over the edge
                    v_t = 0.0 if feet and Fa < f_seen and d_edge > 0.0 else -min(v_cross, vcmd)
                    ext_v = arm_rate * min(max((200.0 - Fa) / 200.0, -1.0), 1.0) if ph > theta - 0.006 else arm_rate
                    if d_edge < -0.12:
                        phase = 3
                elif phase == 3:
                    v_t = 0.0
                    ext_v = -arm_rate * 2
                    if ext <= 0.0:
                        phase = 4
        if abs(ps_) > lev_stop and stop_t > t:
            stop_t = t                                    # deck-tilt interlock
        if t > stop_t:                                    # a stop freezes the arms too
            v_t = 0.0
            ext_v = 0.0
            dv = stop_dec * dt
        else:
            dv = acc * dt
        if (mode == 0 and x > x_end) or (mode == 1 and x < x_end):
            v_t = 0.0
            tdone += dt
            if tdone > 1.5:
                break
        # A latched stop: watch it settle, then end. The smoothed friction law creeps about
        # 1 mm/s under load, which over minutes would move a machine that is really at rest.
        if phase >= 8 or t > stop_t or (arm_fix > 0.0 and phase == 3):
            theld += dt
            if theld > 5.0:
                break
        vb += min(max(v_t - vb, -dv), dv)
        ne = min(max(ext + ext_v * dt, 0.0), arm_max)
        if Fa > 0.0:                                      # work done by the arm drive
            u = arm_len * math.cos(ext - ph) * (ne - ext) / dt
            parm = Fa * u
            pcont += (KA * pen_a - Fa) * (vn_a - u)       # lost in the tyre
        ext = ne
        # leveller
        rel, wrel = ps_ - ph, wq - wp
        if lev_on and t < lev_fail_t:
            err = -ps_ if abs(ps_) > lev_db else 0.0
            bn = min(max(beta + min(max(err * lev_gain, -lev_rate), lev_rate) * dt, -tilt_max), 0.0)
            W[3] += KL * (beta - (ps_ - ph)) * (bn - beta)
            beta = bn
        Ml = KL * (beta - rel) - CL * wrel                # on the deck
        # ---- dynamics: M(q) q'' = f ----
        c2, s2 = math.cos(ps_), math.sin(ps_)
        ax_, az_ = c * rcx - s * rcz, s * rcx + c * rcz
        rux_ = rux
        bx_, bz_ = c2 * rux_ - s2 * ruz, s2 * rux_ + c2 * ruz
        M = np.zeros((4, 4))
        M[0, 0] = M[1, 1] = mc + mu_
        M[0, 2] = M[2, 0] = -mc * az_
        M[1, 2] = M[2, 1] = mc * ax_
        M[0, 3] = M[3, 0] = -mu_ * bz_
        M[1, 3] = M[3, 1] = mu_ * bx_
        M[2, 2] = Ic + mc * (rcx * rcx + rcz * rcz)
        M[3, 3] = Iu + mu_ * (rux_ * rux_ + ruz * ruz)
        f = np.array([fx + mc * ax_ * wp * wp + mu_ * bx_ * wq * wq,
                      fz + mc * az_ * wp * wp + mu_ * bz_ * wq * wq - (mc + mu_) * 9.81,
                      tq - Ml - mc * 9.81 * ax_,
                      Ml - mu_ * 9.81 * bx_])
        a = np.linalg.solve(M, f)
        if it % every == 0:
            ke = 0.5 * (mc * ((vx - wp * az_) ** 2 + (vz + wp * ax_) ** 2) + Ic * wp * wp
                        + mu_ * ((vx - wq * bz_) ** 2 + (vz + wq * bx_) ** 2) + Iu * wq * wq)
            pe = 9.81 * (mc * (z + az_) + mu_ * (z + bz_))
            sl = 0.5 * KL * (beta - rel) ** 2
            r = rec[ir]
            r[0], r[1], r[2], r[3], r[4], r[5], r[6] = t, x, z, ph, ps_, vb, ext
            r[7], r[8], r[9], r[10], r[11] = Fa, nc, ft_sum, fn_sum, Ml
            r[12] = ke + pe + spring + sl
            r[13] = W[0] + W[3] + W[4] - W[1] - W[2]
            r[14] = W[0]
            r[15] = cgx
            ir += 1
        W[0] += pdrive * dt
        W[1] += pfric * dt
        W[2] += (pcont + CL * wrel * wrel) * dt
        W[4] += parm * dt
        for j in range(4):
            y[4 + j] += a[j] * dt
        for j in range(4):
            y[j] += y[4 + j] * dt
        if abs(y[2]) > 1.6 or abs(y[3]) > 1.6:
            break                                         # gone over
    return rec[:ir], W


COLS = ["t", "x", "z", "pitch", "deck", "belt", "arm", "arm_N", "contacts", "pull_N",
        "normal_N", "lev_Nm", "energy", "work", "drive_J", "cg_x"]


def simulate(p, direction="up", arm=True, leveller=True, stop_at=None, lev_fail_at=None,
             tilt_stop=None, start=None, end=None, T=None, dt=5e-5, every=200, mu=None, arm_fix=0.0, arm_slip=0.0, arm_k=None, arm_c=None,
             feet=None):
    """Run one flight. direction 'up' drives front first up; 'down' reverses down.

    start/end are pivot x positions. stop_at (s) triggers the emergency stop.
    arm_fix (deg) stops the arms short at that swing and holds them there, so the
    machine drops onto them. arm_slip (deg) lets them give way by that much at 7
    degrees of pitch while lowering, then holds with the tracks stopped. feet=False switches off the interlock
    that keeps the tracks stopped at the top edge until the feet report load.
    Returns a dict of time series (radians, SI).
    """
    th, d = pitch(p)
    st, dr = p["stair"], p["drive"]
    ps, pw = p["deck"]["pivot_s"], p["deck"]["pivot_w"]
    o = outline(p) - [ps, pw]
    B = np.roll(o, -1, axis=0)
    n = np.c_[(B - o)[:, 1], -(B - o)[:, 0]]
    n /= np.linalg.norm(n, axis=1)[:, None]
    off = np.sum(n * o, axis=1)
    mu_, us, uw = upper(p)
    dk, r = p["deck"], p["rider"]
    Iu = dk["inertia"] + r["inertia"] + dk["mass"] * ((dk["s"] - us) ** 2 + (dk["w"] - uw) ** 2) \
        + r["mass"] * ((r["s"] - us) ** 2 + (r["w"] - uw) ** 2)
    ch, a = p["chassis"], p["landing_arm"]
    up = direction == "up"
    xtop = (st["steps"] - 1) * st["going"]
    x0 = start if start is not None else (-0.75 if up else xtop + 1.0)
    x1 = end if end is not None else (xtop + 0.8 if up else -0.8)
    h0 = 0.0 if x0 < 0 else st["steps"] * st["rise"]
    y0 = np.zeros(8)
    y0[0], y0[1] = x0, h0 + pw - 0.002
    s_e, _ = cg_on_slope(p, th)
    s_f, _ = cg_on_slope(p, 0.0)
    T = T or (abs(x1 - x0) / math.cos(th) / dr["speed"] * 1.15 + 45 + (90 if arm else 5))
    rec, W = _run(dt, int(T / dt), every, y0, o, off, n, nosings(p), st["rise"], st["going"],
                  st["steps"], ch["mass"], ch["s"] - ps, ch["w"] - pw, ch["inertia"], mu_, us, uw, Iu,
                  p["friction"]["cleat"] if mu is None else mu, dr["speed"], 0.2,
                  1e9 if stop_at is None else stop_at, dr["speed"] / dr["estop_time"],
                  math.radians(p["leveller"]["rate"]), leveller,
                  1e9 if lev_fail_at is None else lev_fail_at, arm, a["pivot_s"] - ps,
                  a["pivot_w"] - pw, a["length"], a["wheel_radius"], math.radians(arm_fix or a["max_angle"]),
                  math.radians(a["rate"]), th, 0 if up else 1, x1, s_e, s_f, math.radians(dk["max_tilt"]),
                  1e9 if tilt_stop is None else math.radians(tilt_stop),
                  p["leveller"]["gain"], math.radians(p["leveller"]["deadband"]),
                  arm_k or a["stiffness"], arm_c or a["damping"], math.radians(arm_fix), math.radians(arm_slip),
                  dr["edge_speed"], dr["cross_speed"], dr["edge_look"], bool(dr["slow_until_settled"]), dr["sensor_s"][0] - ps, dr["sensor_s"][1] - ps,
                  bool(a["interlock"]) if feet is None else feet, a["load_seen"])
    out = {k: rec[:, i] for i, k in enumerate(COLS)}
    out["losses"] = W
    out["tipped"] = bool(np.max(np.abs(rec[-1, 3:5])) > 1.2)
    return out


def edge_rates(p, r, after=1.0):
    """Fastest pitching (deg/s) around the bottom edge and around the top edge."""
    w = np.degrees(np.abs(np.gradient(r["pitch"], r["t"][1] - r["t"][0])))
    mid = (p["stair"]["steps"] - 1) * p["stair"]["going"] / 2
    k = r["t"] > after
    return {"bottom": float(w[k & (r["cg_x"] < mid)].max(initial=0)), "top": float(w[k & (r["cg_x"] >= mid)].max(initial=0))}


def summary(r, after=1.0):
    k = r["t"] > after
    dt = r["t"][1] - r["t"][0]
    w = np.gradient(r["pitch"], dt)
    wd = np.gradient(r["deck"], dt)
    return {"tipped": r["tipped"], "max_pitch_deg": float(np.degrees(r["pitch"][k].max())),
            "min_pitch_deg": float(np.degrees(r["pitch"][k].min())),
            "max_pitch_rate_deg_s": float(np.degrees(np.abs(w[k]).max())),
            "max_deck_tilt_deg": float(np.degrees(np.abs(r["deck"][k]).max())),
            "max_deck_rate_deg_s": float(np.degrees(np.abs(wd[k]).max())),
            "peak_contact_N": float(r["normal_N"][k].max()), "peak_pull_N": float(np.abs(r["pull_N"][k]).max()),
            "peak_arm_N": float(r["arm_N"][k].max()), "end_x": float(r["x"][-1]),
            "energy_error_J": float((r["energy"] - r["energy"][0] - r["work"])[-1]),
            "drive_J": float(r["drive_J"][-1]), "duration_s": float(r["t"][-1])}
