"""Checks against hand calculations, statics and energy balance. Run: pytest"""
import math

import numpy as np
import pytest

from model import (G, antitip_margin, cg_on_slope, contact_scan, flat_run, landing, load, outline, pitch,
                   profile, side_margin, sizing, slope_margins, topple, total_mass, variant)
from sim import edge_rates, simulate, summary
from stairwell import depth_bounds, min_landing_depth, skid_turn, trip

P = load()


@pytest.fixture(scope="module")
def climb():
    return simulate(P, "up")


@pytest.fixture(scope="module")
def descend():
    return simulate(P, "down")


def test_slope_by_hand():
    th, d = pitch(P)
    assert math.degrees(th) == pytest.approx(37.235, abs=.01)
    assert d == pytest.approx(math.sqrt(.19**2 + .25**2))


def test_profile():
    assert list(profile(P, [-.1, .01, .26, 9])) == pytest.approx([0, .19, .38, 1.52])


def test_levelled_cg_by_hand():
    # rider and deck act through the pin (plus their offset); chassis tilts
    th = pitch(P)[0]
    t = math.tan(th)
    up = .78 - .255 * t + (120 * -.06 + 36.8 * -.111) / 156.8 / math.cos(th)
    ch = .611 - .145 * t
    assert cg_on_slope(P, th)[0] == pytest.approx((156.8 * up + 113.8 * ch) / 270.6, abs=1e-6)


def test_flat_cg_is_simple_average():
    assert cg_on_slope(P, 0.0)[0] == pytest.approx((120 * .72 + 36.8 * .669 + 113.8 * .611) / 270.6)


def test_forces_by_hand():
    z = sizing(P)
    assert z["pull_gravity_N"] == pytest.approx(270.6 * 9.81 * .19 / math.hypot(.19, .25))
    assert z["brake_hold_one_side_Nm"] == pytest.approx(z["pull_gravity_N"] * .0637)
    assert z["friction_needed"] == pytest.approx(.76)


def test_side_margin_by_hand():
    h = (120 * .71 + 36.8 * .393 + 113.8 * .145) / 270.6
    assert side_margin(P) == pytest.approx(math.degrees(math.atan(.316 / h)))


def test_contact_count_and_worst_phase():
    _, n, m = contact_scan(P)
    L, d = flat_run(P), pitch(P)[1]
    assert n.min() == math.floor(L / d) and n.mean() == pytest.approx(L / d, abs=.01)
    assert m.min() == pytest.approx(slope_margins(P)["down_deg"], abs=.05)


def test_anti_tip_legs_add_margin():
    assert antitip_margin(P)["margin_deg"] > slope_margins(P)["down_deg"]


def test_topple_is_beyond_rocking():
    t = topple(P)
    assert t["down"] > slope_margins(P)["down_deg"]


def test_outline_touches_ground():
    o = outline(P)
    assert o[:, 1].min() == pytest.approx(0, abs=1e-9)
    assert np.ptp(o[:, 0]) == pytest.approx(1.259, abs=.002)   # belt only, CAD y -.601 to .656


def test_landing_drop_by_hand():
    # one rigid mass on the pin, no offsets: drop = h/cos - h
    q = variant(P, chassis__mass=1e-9, rider__s=0.0, deck__s=0.0)
    assert landing(q)["cg_drop_m"] == pytest.approx(.255 * (1 / math.cos(pitch(P)[0]) - 1), abs=1e-6)


def test_arm_moment_balance_against_simulation(climb):
    # the foot load as the tracks come down flat, from moments about the edge
    top = (P["stair"]["steps"] - 1) * P["stair"]["going"]
    k = np.where((climb["arm_N"] > 100) & (climb["pitch"] < math.radians(3)) & (climb["cg_x"] > 1.7))[0][0]
    a, x, z, ph = P["landing_arm"], climb["x"][k], climb["z"][k], climb["pitch"][k]
    al = climb["arm"][k]
    u = a["pivot_s"] - P["deck"]["pivot_s"] + a["length"] * math.cos(al)
    w = a["pivot_w"] - P["deck"]["pivot_w"] - a["length"] * math.sin(al)
    foot = x + math.cos(ph) * u - math.sin(ph) * w
    F = total_mass(P) * G * (climb["cg_x"][k] - top) / (foot - top)
    assert climb["arm_N"][k] == pytest.approx(F, rel=.05)


@pytest.mark.parametrize("name", ["climb", "descend"])
def test_energy_balance(name, request):
    r = request.getfixturevalue(name)
    s = summary(r)
    # the climb is 2.1% out: a one-off 95 J as the tracks mount the first step, whatever the
    # time step, from handing contact between a step's edge and its faces
    assert abs(s["energy_error_J"]) < .025 * abs(s["drive_J"])


def test_weight_and_pull_on_the_slope(climb):
    # steady climbing: normal = W cos, pull = W sin
    k = (climb["cg_x"] > .7) & (climb["cg_x"] < 1.1)
    W, th = total_mass(P) * G, pitch(P)[0]
    assert climb["normal_N"][k].mean() == pytest.approx(W * math.cos(th), rel=.03)
    assert climb["pull_N"][k].mean() == pytest.approx(W * math.sin(th), rel=.03)


def test_drive_work_equals_lift(climb):
    i, j = (int(np.argmax(climb["cg_x"] > x)) for x in (.7, 1.1))
    dz = climb["z"][j] - climb["z"][i]
    assert climb["drive_J"][j] - climb["drive_J"][i] == pytest.approx(total_mass(P) * G * dz, rel=.03)


def test_time_step_converged(climb):
    r = simulate(P, "up", dt=2.5e-5, every=400)
    assert r["x"][-1] == pytest.approx(climb["x"][-1], abs=.01)
    assert summary(r)["peak_arm_N"] == pytest.approx(summary(climb)["peak_arm_N"], rel=.03)


def test_slips_exactly_when_friction_law_says():
    need = math.tan(pitch(P)[0])
    assert not summary(simulate(P, "up", mu=need * .92))["end_x"] > 1.75
    assert summary(simulate(P, "up", mu=need * 1.15))["end_x"] > 2.5


def test_falls_without_arms_and_not_with(climb, descend):
    assert not climb["tipped"] and not descend["tipped"]
    # without them it always falls fast, and tips right over going up
    up, down = simulate(P, "up", arm=False), simulate(P, "down", arm=False)
    assert up["tipped"]
    for r in (up, down):
        assert summary(r)["max_pitch_rate_deg_s"] > 90


def test_simulation_agrees_with_closed_form_on_where_it_tips():
    # put the CG clearly past the downhill nosing limit and beyond the idler's reach
    q = variant(P, rider__s=-.65)
    assert slope_margins(q)["down_deg"] < 0
    assert simulate(q, "up", arm=False, T=40)["tipped"]


def test_turning():
    b = depth_bounds(P)
    assert b["spin_m"] == pytest.approx(math.hypot(1.277, .64) + .06)
    for w in (1.2, 1.5):
        d = min_landing_depth(P, w)
        assert b["square_up_m"] - .06 <= d <= b["spin_m"] + .08     # goal tolerance 50 mm
    s = skid_turn(P)
    assert s["moment_Nm"] == pytest.approx(.7 * 270.6 * 9.81 * .92 / 4)


def test_trip_energy_by_hand():
    t = trip(P, 64, 60)
    assert t["height_m"] == pytest.approx(12.16)
    assert t["climb_Wh"] * .6 * 3600 == pytest.approx(270.6 * 9.81 * (12.16 + .08 * 64 * pitch(P)[1]), rel=1e-6)


def test_sudden_catch_is_bounded_by_the_energy_method():
    from run import catch_force
    assert catch_force(100.0, 0.0, 1e5) == pytest.approx(200.0)       # suddenly applied load
    k, slip = 2e5, 3.0
    r = simulate(P, "up", arm_slip=slip, arm_k=k, arm_c=0.3 * math.sqrt(k * 250))
    after = r["arm_N"][r["pitch"] < .12]
    static = np.median(after[after > 0][-200:])                       # settled load
    gap = P["landing_arm"]["length"] * math.radians(slip) - static / k   # the spring unloads first
    assert 1.5 * static < after.max() <= catch_force(static, gap, k)


def test_foot_interlock_stops_short_of_the_edge():
    need = landing(P)["arm_angle_needed_deg"]
    r = simulate(P, "up", arm_fix=need - 8)
    top = (P["stair"]["steps"] - 1) * P["stair"]["going"]
    assert r["cg_x"].max() < top and abs(r["belt"][-1]) < 1e-6
    off = simulate(P, "up", arm_fix=need - 8, feet=False)            # without it, it drops onto the arms
    assert off["arm_N"].max() > 1.5 * r["arm_N"].max()


def test_slow_edges_cut_the_pitching_rate(climb, descend):
    fast = variant(P, drive__edge_speed=.10, drive__cross_speed=.04, drive__slow_until_settled=0)
    for r, d in ((climb, "up"), (descend, "down")):
        assert edge_rates(P, r)["bottom"] < .7 * edge_rates(fast, simulate(fast, d))["bottom"]
        assert edge_rates(P, r)["top"] < 4.0


def test_seat_stays_level_on_the_steepest_stair():
    q = variant(P, stair__rise=.25 * math.tan(math.radians(38)))
    for d in ("up", "down"):
        assert summary(simulate(q, d))["max_deck_tilt_deg"] < 2.0
