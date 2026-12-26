"""Figures for docs/feasibility.md."""
import math
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from model import nosings, outline  # noqa: E402

DIR = Path(__file__).parent.parent / "docs" / "figures"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID, BASE = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": BASE, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7,
    "axes.axisbelow": True, "axes.titlesize": 10, "axes.titlelocation": "left", "legend.frameon": False,
    "lines.linewidth": 2, "figure.dpi": 100, "savefig.dpi": 200, "xtick.major.size": 0, "ytick.major.size": 0})


def save(f, name):
    DIR.mkdir(parents=True, exist_ok=True)
    f.savefig(DIR / name, bbox_inches="tight", facecolor="white")
    plt.close(f)


def draw(ax, p, r, i):
    x, z, ph, ps = (r[k][i] for k in ("x", "z", "pitch", "deck"))
    dk, a = p["deck"], p["landing_arm"]

    def w(q, ang):
        q = np.atleast_2d(q)
        c, s = math.cos(ang), math.sin(ang)
        return np.c_[x + c * q[:, 0] - s * q[:, 1], z + s * q[:, 0] + c * q[:, 1]]
    piv = np.array([dk["pivot_s"], dk["pivot_w"]])
    n = nosings(p)
    X, Z = [-3], [0]
    for xk, zk in n:
        X += [xk, xk]
        Z += [zk - p["stair"]["rise"], zk]
    ax.fill_between(X + [6], Z + [Z[-1]], -1, color="#ededed", lw=0)
    ax.plot(X + [6], Z + [Z[-1]], color=BASE, lw=1.2)
    o = w(outline(p) - piv, ph)
    ax.fill(*o.T, color=BLUE, alpha=.25, lw=0)
    ax.plot(*np.vstack([o, o[:1]]).T, color=BLUE, lw=1.6)
    if r["arm"][i] > 0.01:
        s0 = np.array([a["pivot_s"], a["pivot_w"]]) - piv
        e = s0 + a["length"] * np.array([math.cos(r["arm"][i]), -math.sin(r["arm"][i])])
        q = w([s0, e], ph)
        ax.plot(*q.T, color=ORANGE, lw=2.5)
        ax.add_patch(plt.Circle(q[1], a["wheel_radius"], color=ORANGE))
    # the rider faces downhill (-x)
    seat = w([[.16, .72], [.12, .22], [-.27, .22], [-.40, -.15]], ps)
    body = w([[-.02, .72], [.02, .30], [-.32, .30], [-.40, -.13]], ps)
    ax.plot(*seat.T, color=MUTED, lw=2)
    ax.plot(*body.T, color=INK, lw=4, solid_capstyle="round", solid_joinstyle="round")
    ax.add_patch(plt.Circle(w([[-.03, .87]], ps)[0], .10, color=INK))
    cg = r["cg_x"][i]
    ax.axvline(cg, color=INK, lw=.8, ls=(0, (3, 3)))
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)


def make(p, series, res):
    top = (p["stair"]["steps"] - 1) * p["stair"]["going"]
    H = p["stair"]["steps"] * p["stair"]["rise"]
    a, b = series["climb"], series["climb, landing arms not used"]
    # 1 snapshots at the top edge
    f, ax = plt.subplots(2, 4, figsize=(11, 6.2))
    ta = [int(np.argmin(abs(a["cg_x"] - top + .25))), int(np.argmax(a["arm_N"] > 40))]
    k = np.where((a["arm_N"] > 100) & (a["pitch"] < math.radians(18)) & (a["cg_x"] > top / 2))[0]
    ta += [int(k[0]), int(len(a["t"]) - 420)]
    kb = int(np.argmax((b["pitch"] < math.radians(30)) & (b["cg_x"] > top / 2)))
    tb = [int(np.argmin(abs(b["cg_x"][:kb] - top + .25))), kb,
          kb + int(np.argmax(b["pitch"][kb:] < math.radians(5))), len(b["t"]) - 25]
    for row, (r, idx) in enumerate(((a, ta), (b, tb))):
        for q, i in zip(ax[row], idx):
            draw(q, p, r, i)
            q.set_xlim(top - 1.35, top + 1.45); q.set_ylim(H - 1.25, H + 1.6)
            q.set_title(f"{r['t'][i]:.1f} s   tracks {math.degrees(r['pitch'][i]):.0f}°, seat "
                        f"{math.degrees(r['deck'][i]):.0f}°", fontsize=8.5, color=MUTED)
    f.text(.13, .93, "With landing arms (orange): lowered onto the landing", fontsize=11)
    f.text(.13, .50, "Landing arms not used: the machine falls over the edge and tips", fontsize=11)
    f.text(.13, .07, "Simulated. Dashed line: vertical through the combined centre of gravity.", color=MUTED)
    save(f, "top_edge.png")

    # 2 time histories
    f, ax = plt.subplots(2, 2, figsize=(10, 5), sharex="col", sharey="row")
    for j, d in enumerate(("climb", "descend")):
        for name, c, lab in ((d, BLUE, "arms used"), (f"{d}, landing arms not used", ORANGE, "arms not used")):
            r = series[name]
            end = len(r["t"]) - (0 if not r["tipped"] else 1)
            ax[0, j].plot(r["t"][:end], np.degrees(r["pitch"][:end]), color=c, label=lab)
            ax[1, j].plot(r["t"][:end], np.degrees(r["deck"][:end]), color=c, label=lab)
        ax[0, j].set_title(d.capitalize())
        ax[1, j].set_xlabel("time, s")
        ax[0, j].set_ylim(-30, 60); ax[1, j].set_ylim(-30, 60)
    ax[0, 0].set_ylabel("track pitch, deg"); ax[1, 0].set_ylabel("seat tilt, deg")
    ax[0, 1].legend(loc="upper right")
    f.text(.125, -.02, "Simulated, 120 kg rider, one flight of 8 steps, 190 x 250 mm. Tipped runs leave the axes.", color=MUTED)
    save(f, "time_history.png")

    # 3 rocking margin by stair
    f, ax = plt.subplots(figsize=(7.5, 3.6))
    rows = [e for e in res["envelope"] if e["rider_kg"] == 120]
    y = np.arange(len(rows))
    for key, c, lab, off in (("down_lean_deg", BLUE, "downhill, rider leaning downhill", .12),
                             ("up_lean_deg", ORANGE, "uphill, rider leaning uphill", -.12)):
        v = [e[key] for e in rows]
        ax.hlines(y + off, 0, v, color=c, lw=2)
        ax.plot(v, y + off, "o", color=c, ms=8, mec="white", mew=1.5, label=lab)
        for yy, vv in zip(y + off, v):
            ax.annotate(f"{vv:.0f}°", (vv, yy), (8 if vv >= 0 else -8, 0), textcoords="offset points", va="center",
                        ha="left" if vv >= 0 else "right", fontsize=8)
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_yticks(y, [f"{e['rise']*1000:.0f} x {e['going']*1000:.0f} mm, {e['pitch_deg']:.0f}°" for e in rows])
    ax.set_xlim(-5, 18); ax.grid(axis="y", visible=False)
    ax.set_xlabel("extra tilt before the tracks rock onto the next step edge, deg")
    ax.legend(loc="upper center", bbox_to_anchor=(.45, 1.2), ncol=2)
    save(f, "rocking_margin.png")

    # 4 turning
    d = res["turn"]["min_depth_by_flight_width"]
    w = np.array([float(k) for k in d])
    f, ax = plt.subplots(figsize=(7.5, 4))
    for key, c, lab in (("skid", BLUE, "tracks only (skid turn)"), ("sideways too", ORANGE, "castors, can move sideways")):
        v = np.array([np.nan if e[key] is None else e[key] for e in d.values()], float)
        ax.plot(w, v, "o-", color=c, ms=8, mec="white", mew=1.5, label=lab)
    ax.plot([.85, 1.55], [.85, 1.55], color=MUTED, lw=1.2, ls=(0, (4, 3)))
    ax.annotate("landing as deep\nas the flight is wide", (1.12, 1.12), (.93, 1.17), color=MUTED, fontsize=8, arrowprops={"arrowstyle": "-", "color": MUTED})
    ax.text(.87, 1.66, "Flights 0.9 m wide: no turn found on tracks at any depth up to 2.6 m", fontsize=8, color=INK)
    ax.set_xlim(.85, 1.55); ax.set_ylim(.85, 1.75)
    ax.set_xlabel("flight width, m"); ax.set_ylabel("smallest landing depth for a 180° turn, m")
    ax.legend(loc="lower right")
    save(f, "turning.png")

    # 5 the length conflict
    t = res["length_tradeoff"]
    L = np.array(t["flat_run"])
    f, ax = plt.subplots(2, 1, figsize=(7.5, 5.6), sharex=True)
    ax[0].plot(L, t["margin_no_lean_deg"], color=BLUE, label="rider upright")
    ax[0].plot(L, t["margin_deg"], color=ORANGE, label="rider leaning 150 mm")
    ax[0].axhline(0, color=MUTED, lw=1)
    ax[0].set_ylabel("best rocking margin, deg"); ax[0].legend(loc="upper left")
    ax[1].plot(L, t["depth_flight_1.2"], color=BLUE, label="180° turn on tracks, 1.2 m flights")
    ax[1].plot(L, t["depth_square"], color=ORANGE, label="just to stand square to the next flight")
    ax[1].axhline(1.219, color=MUTED, lw=1.2, ls=(0, (4, 3)))
    ax[1].text(1.10, 1.205, "1.22 m landing", ha="right", va="top", color=MUTED, fontsize=8)
    ax[1].set_ylabel("landing depth needed, m"); ax[1].set_xlabel("flat track run, m")
    ax[1].legend(loc="upper left")
    for q in ax:
        q.axvline(.92, color=INK, lw=.8, ls=":")
    ax[0].text(.925, ax[0].get_ylim()[0] + .6, "this design", fontsize=8)
    save(f, "length_conflict.png")
