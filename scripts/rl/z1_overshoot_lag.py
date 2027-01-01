"""Read-only analysis of the z1 N = 2 push logs: is the big-turn overshoot a lag effect (the box coasting on after the
ducks stop turning it)? Added 2026-12-31, after z1, for the box-design findings. Standard library only.

    /usr/bin/python3 scripts/rl/z1_overshoot_lag.py > runs/z1_overshoot_lag.txt       # needs runs/stage3-scaling/z1/pushlog/
    /usr/bin/python3 scripts/rl/z1_overshoot_lag_post.py > runs/z1_overshoot_lag_post.txt

The summary of the output is experiments/stage3-scaling/decentralized/z1-zeroshot/results/overshoot_lag.md."""
import json, math, os, statistics, sys

D = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "runs/stage3-scaling/z1/pushlog/")
FILES = {"clean": "n2__clean__all.json", "L2": "n2__L2__all.json"}
TOL = 15.0          # same as run_z1_zeroshot.py
STILL_VX = 0.02     # same as run_z1_zeroshot.py
DT = 0.2
W = 2               # smoothing half-width: centred 5-step (1.0 s) mean, truncated at the ends
EPS = 0.02          # N m: smoothed net torque above -EPS counts as "clockwise drive off or reversed"


def overshoot_step(plog):          # copied from run_z1_zeroshot.py
    inside = False
    for r in plog:
        if abs(r["yaw_error_deg"]) <= TOL:
            inside = True
        elif inside and r["yaw_error_deg"] < -TOL:
            return r["step"]
    return None


def smooth(x):
    return [sum(x[max(0, i - W):i + W + 1]) / len(x[max(0, i - W):i + W + 1]) for i in range(len(x))]


def q(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def mq(xs, nd=1):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "n=0"
    f = "%." + str(nd) + "f"
    return ("median " + f + " (IQR " + f + " to " + f + ", min " + f + ", max " + f + ", n=%d)") % (
        q(xs, .5), q(xs, .25), q(xs, .75), min(xs), max(xs), len(xs))


def still(d):
    return d["vx"] < STILL_VX and d["vyaw"] == 0.0


def analyse(e, setkey):
    pl = e["push_log"]
    n = len(pl)
    err = [r["yaw_error_deg"] for r in pl]
    rate = [r["yaw_rate_dps"] for r in pl]
    tq = [sum(d["torque"] for d in r["ducks"].values()) for r in pl]
    vy = [sum(d["vyaw"] for d in r["ducks"].values()) / len(r["ducks"]) for r in pl]
    rs, ts, vs = smooth(rate), smooth(tq), smooth(vy)
    anystill = [any(still(d) for d in r["ducks"].values()) for r in pl]
    o = overshoot_step(pl)
    row = {"set": setkey, "id": e["id"], "success": bool(e["success"]), "coop": bool(e["cooperative"]), "reason": e["reason"],
           "steps": n, "err1": err[0], "overshoot": o, "aim1": pl[0]["aim_deg"]}
    # arrival steps (0-based indices)
    i15 = next((i for i in range(n) if abs(err[i]) <= TOL), None)
    i0 = next((i for i in range(i15, n) if err[i] <= 0), None) if i15 is not None else None
    im = o - 1 if o is not None else None
    row.update(i15=i15, i0=i0, im=im)
    for nm, i in (("15", i15), ("0", i0), ("m15", im)):
        row["rate_" + nm] = rate[i] if i is not None else None
        row["rates_" + nm] = rs[i] if i is not None else None
        row["tq_" + nm] = ts[i] if i is not None else None
        row["vy_" + nm] = vs[i] if i is not None else None
        row["aim_" + nm] = pl[i]["aim_deg"] if i is not None else None
        row["nstill_" + nm] = sum(still(d) for d in pl[i]["ducks"].values()) if i is not None else None
        row["t_" + nm] = pl[i]["t"] if i is not None else None
    # wrong-way start: yaw before step 1, then the largest counter-clockwise excursion in the first 1 s and 2 s
    yaw = [r["box_yaw_deg"] for r in pl]
    un = [0.0]
    for r_ in rate:
        un.append(un[-1] + r_ * DT)     # cumulative rotation from the start, + = counter-clockwise
    row["need_cw"] = err[0] - rate[0] * DT > 0
    row["ccw_exc_1s"] = max(un[1:6]); row["ccw_exc_2s"] = max(un[1:11])
    row["rot_1s"] = un[5]; row["rot_2s"] = un[10]
    # end point of the window: the -15 crossing, or for non-overshoot episodes the last step
    end = im if im is not None else n - 1
    row["end_is_crossing"] = im is not None
    if i15 is not None:
        win = range(i15, end + 1)
        row["win_steps"] = len(win)
        row["drive_on_share"] = sum(ts[i] < -EPS for i in win) / len(win)
        row["raw_cw_share"] = sum(tq[i] < 0 for i in win) / len(win)
        row["drive_on_at_end"] = ts[end] < -EPS
        row["drive_ever_off"] = any(ts[i] >= -EPS for i in win)
        row["drive_ever_reversed"] = any(ts[i] > EPS for i in win)
        # sustained stop: the start of the final run, ending at `end`, of steps with the clockwise drive off
        if ts[end] >= -EPS:
            s = end
            while s > 0 and ts[s - 1] >= -EPS:
                s -= 1
            row["stop_i"] = s
            z = next((i for i in range(s, n) if rs[i] >= 0), None)
            row["lag_steps"] = (z - s) if z is not None else None
            row["coast_deg"] = (err[s] - err[z]) if z is not None else None
            row["stop_to_end_steps"] = end - s
            row["rot_stop_to_end"] = err[s] - err[end]
        # first drive-off step at or after arrival, whatever happens later (for the weaker "any stop" lag)
        f = next((i for i in win if ts[i] >= -EPS), None)
        if f is not None:
            row["first_off_i"] = f
            z = next((i for i in range(f, n) if rs[i] >= 0), None)
            row["first_off_lag_steps"] = (z - f) if z is not None else None
            row["first_off_coast_deg"] = (err[f] - err[z]) if z is not None else None
        # command change: first step at or after arrival with a duck standing still, or smoothed mean vyaw > 0
        c_still = next((i for i in win if anystill[i]), None)
        c_sign = next((i for i in win if vs[i] > 0), None)
        row["cmd_still_i"] = c_still; row["cmd_sign_i"] = c_sign
        row["still_before_arrival"] = any(anystill[:i15])
        cands = [c for c in (c_still, c_sign) if c is not None]
        row["cmd_i"] = min(cands) if cands else None
        if cands:
            c = min(cands)
            row["cmd_to_end_steps"] = end - c
            row["rot_cmd_to_end"] = err[c] - err[end]
            z = next((i for i in range(c, n) if rs[i] >= 0), None)
            row["cmd_lag_steps"] = (z - c) if z is not None else None
            row["cmd_coast_deg"] = (err[c] - err[z]) if z is not None else None
        # when does the box stop turning clockwise after the end point (crossing)?
        if im is not None:
            z = next((i for i in range(im, n) if rs[i] >= 0), None)
            row["cross_to_ratezero_steps"] = (z - im) if z is not None else None
            row["min_err_after"] = min(err[im:])
            row["final_err"] = err[-1]
            zt = next((i for i in range(im, n) if ts[i] >= -EPS), None)
            row["cross_to_driveoff_steps"] = (zt - im) if zt is not None else None
            # outer duck = the one with the larger mean pos (left end, the outer end of a clockwise turn)
            ds = list(pl[0]["ducks"])
            outer = max(ds, key=lambda d: sum(r["ducks"][d]["pos"] for r in pl))
            row["outer_vyaw_m15"] = pl[im]["ducks"][outer]["vyaw"]
            inner = [d for d in ds if d != outer][0]
            row["inner_vyaw_m15"] = pl[im]["ducks"][inner]["vyaw"]
            row["outer_still_m15"] = still(pl[im]["ducks"][outer]); row["inner_still_m15"] = still(pl[im]["ducks"][inner])
    row["_series"] = (rate, tq, vy, rs, ts, vs)
    return row


def corr(x, y):
    n = len(x)
    if n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sx = math.sqrt(sum((a - mx) ** 2 for a in x)); sy = math.sqrt(sum((b - my) ** 2 for b in y))
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy) if sx and sy else None


def lagcorr(rows, a, b, lags):
    """Pearson r between series a at step i and series b at step i + lag, pooled over all episodes."""
    out = {}
    for L in lags:
        xs, ys = [], []
        for r in rows:
            A, B = r["_series"][a], r["_series"][b]
            for i in range(len(A)):
                if 0 <= i + L < len(B):
                    xs.append(A[i]); ys.append(B[i + L])
        out[L] = corr(xs, ys)
    return out


def cnt(rows, key, val=True):
    return sum(1 for r in rows if r.get(key) == val)


def report(name, rows):
    P = print
    P("\n=== %s: %d episodes (%d task successes, %d cooperative) ===" % (name, len(rows), cnt(rows, "success"), cnt(rows, "coop")))
    if not rows:
        return
    P("yaw error at step 1 (deg):", mq([r["err1"] for r in rows]))
    P("1. box rotation rate, degrees per second (negative = clockwise)")
    for nm, lab in (("15", "first within 15"), ("0", "first at or below 0"), ("m15", "first below -15 (overshoot step)")):
        P("   %-34s raw 1-step: %s" % (lab, mq([r["rate_" + nm] for r in rows])))
        P("   %-34s 1 s mean:   %s" % ("", mq([r["rates_" + nm] for r in rows])))
        v = [r["rates_" + nm] for r in rows if r["rates_" + nm] is not None]
        P("   %-34s 1 s mean clockwise faster than 2 dps: %d of %d; faster than 5 dps: %d of %d" % ("", sum(x < -2 for x in v), len(v), sum(x < -5 for x in v), len(v)))
        P("   %-34s time (s): %s" % ("", mq([r["t_" + nm] for r in rows])))
    P("   steps from first within 15 to the 0 crossing:", mq([r["i0"] - r["i15"] for r in rows if r["i0"] is not None and r["i15"] is not None], 0))
    P("   steps from the 0 crossing to below -15:", mq([r["im"] - r["i0"] for r in rows if r["im"] is not None and r["i0"] is not None], 0))
    P("2. drive and commands (net torque N m, 1 s mean, negative = clockwise; mean vyaw rad/s, 1 s mean)")
    for nm in ("15", "0", "m15"):
        P("   at %-4s net torque: %s" % (nm, mq([r["tq_" + nm] for r in rows], 3)))
        P("   at %-4s mean vyaw:  %s" % (nm, mq([r["vy_" + nm] for r in rows], 2)))
        v = [r["nstill_" + nm] for r in rows if r["nstill_" + nm] is not None]
        P("   at %-4s ducks standing still: 0 in %d, 1 in %d, 2 in %d episodes" % (nm, v.count(0), v.count(1), v.count(2)))
        P("   at %-4s aim_deg:    %s" % (nm, mq([r["aim_" + nm] for r in rows])))
    w = [r for r in rows if r["i15"] is not None]
    endlab = "the -15 crossing" if all(r["end_is_crossing"] for r in w) else "the last step (no crossing)"
    P("   window = first within 15 to %s; steps in it: %s" % (endlab, mq([r["win_steps"] for r in w], 0)))
    P("   share of window steps with clockwise drive on (1 s net torque < -%.2f): %s" % (EPS, mq([r["drive_on_share"] for r in w], 2)))
    P("   share of window steps with raw net torque < 0: %s" % mq([r["raw_cw_share"] for r in w], 2))
    P("   clockwise drive still ON at the window end: %d of %d" % (cnt(w, "drive_on_at_end"), len(w)))
    P("   drive never off at any window step: %d of %d; ever reversed (> +%.2f): %d of %d" % (len(w) - cnt(w, "drive_ever_off"), len(w), EPS, cnt(w, "drive_ever_reversed"), len(w)))
    P("   a duck stood still before arrival: %d of %d" % (cnt(w, "still_before_arrival"), len(w)))
    P("   command change inside the window: none in %d; stand-still first in %d; vyaw sign first or only in %d" % (
        sum(r["cmd_i"] is None for r in w),
        sum(r["cmd_i"] is not None and r["cmd_still_i"] == r["cmd_i"] for r in w),
        sum(r["cmd_i"] is not None and r["cmd_still_i"] != r["cmd_i"] for r in w)))
    c = [r for r in w if r["cmd_i"] is not None]
    P("   command change, steps after first within 15: %s" % mq([r["cmd_i"] - r["i15"] for r in c], 0))
    P("   command change, yaw error at that step (deg): %s" % mq([r["_err_cmd"] for r in c]))
    P("   command change to window end: steps %s" % mq([r["cmd_to_end_steps"] for r in c], 0))
    P("   command change to window end: clockwise rotation (deg) %s" % mq([r["rot_cmd_to_end"] for r in c]))
    P("3. lag")
    s = [r for r in w if "stop_i" in r]
    P("   sustained drive stop before the window end (drive off at the end): %d of %d" % (len(s), len(w)))
    P("     stop to rate >= 0 (1 s mean): steps %s" % mq([r["lag_steps"] for r in s], 0))
    P("     rate never reaches 0 after the stop: %d" % sum(r["lag_steps"] is None for r in s))
    P("     coasting rotation stop to rate zero (deg clockwise): %s" % mq([r["coast_deg"] for r in s]))
    P("     stop to window end: steps %s; rotation (deg) %s" % (mq([r["stop_to_end_steps"] for r in s], 0), mq([r["rot_stop_to_end"] for r in s])))
    f = [r for r in w if "first_off_i" in r]
    P("   any drive-off step in the window (first one): %d of %d" % (len(f), len(w)))
    P("     first off to rate >= 0: steps %s" % mq([r["first_off_lag_steps"] for r in f], 0))
    P("     rotation first off to rate zero (deg clockwise): %s" % mq([r["first_off_coast_deg"] for r in f]))
    P("   command change to rate >= 0: steps %s; never: %d" % (mq([r["cmd_lag_steps"] for r in c], 0), sum(r["cmd_lag_steps"] is None for r in c)))
    P("     rotation command change to rate zero (deg clockwise): %s" % mq([r["cmd_coast_deg"] for r in c]))
    x = [r for r in w if r["end_is_crossing"]]
    if x:
        P("   after the -15 crossing: steps until rate >= 0: %s; never: %d" % (mq([r["cross_to_ratezero_steps"] for r in x], 0), sum(r["cross_to_ratezero_steps"] is None for r in x)))
        P("   after the -15 crossing: steps until drive off: %s; never: %d" % (mq([r["cross_to_driveoff_steps"] for r in x], 0), sum(r["cross_to_driveoff_steps"] is None for r in x)))
        P("   lowest yaw error from the crossing on (deg): %s" % mq([r["min_err_after"] for r in x]))
        P("   final yaw error (deg): %s" % mq([r["final_err"] for r in x]))
        P("   at the crossing: outer duck vyaw %s" % mq([r["outer_vyaw_m15"] for r in x], 2))
        P("   at the crossing: inner duck vyaw %s" % mq([r["inner_vyaw_m15"] for r in x], 2))
        P("   at the crossing: outer duck vyaw > 0 in %d, < 0 in %d, still in %d; inner vyaw > 0 in %d, < 0 in %d, still in %d (of %d)" % (
            sum(r["outer_vyaw_m15"] > 0 for r in x), sum(r["outer_vyaw_m15"] < 0 for r in x), cnt(x, "outer_still_m15"),
            sum(r["inner_vyaw_m15"] > 0 for r in x), sum(r["inner_vyaw_m15"] < 0 for r in x), cnt(x, "inner_still_m15"), len(x)))
    P("5. first steps (needed direction clockwise in %d of %d)" % (cnt(rows, "need_cw"), len(rows)))
    for k, lab in (("ccw_exc_1s", "largest counter-clockwise excursion in the first 1 s"), ("ccw_exc_2s", "largest counter-clockwise excursion in the first 2 s"),
                   ("rot_1s", "net rotation after 1 s (negative = clockwise)"), ("rot_2s", "net rotation after 2 s")):
        P("   %s (deg): %s" % (lab, mq([r[k] for r in rows], 2)))
    for th in (0.0, 0.5, 1.0, 2.0):
        P("   episodes with counter-clockwise excursion > %.1f deg: 1 s %d, 2 s %d; net counter-clockwise by more than that at 1 s %d, at 2 s %d" % (
            th, sum(r["ccw_exc_1s"] > th for r in rows), sum(r["ccw_exc_2s"] > th for r in rows), sum(r["rot_1s"] > th for r in rows), sum(r["rot_2s"] > th for r in rows)))


def main():
    rows = []
    for key, f in FILES.items():
        d = json.load(open(D + f))
        for e in d["episodes"]:
            r = analyse(e, key)
            if r.get("cmd_i") is not None:
                r["_err_cmd"] = e["push_log"][r["cmd_i"]]["yaw_error_deg"]
            rows.append(r)
            keys = set(e["push_log"][0]["ducks"]["duck_a"].keys()); top = set(e["push_log"][0].keys())
    print("Overshoot lag analysis, z1 N = 2 push logs (clean + L2, first 30 big-turn starts each)")
    print("record keys:", sorted(top), "| per duck:", sorted(keys))
    print("duck heading in the log:", any("head" in k or "yaw" in k for k in keys if k != "vyaw"))
    print("episodes: %d; overshoot: %d; overshoot and success: %d" % (len(rows), sum(r["overshoot"] is not None for r in rows),
                                                                        sum(r["overshoot"] is not None and r["success"] for r in rows)))
    for key in FILES:
        rr = [r for r in rows if r["set"] == key]
        print("  %s: %d episodes, %d overshoot, %d success, steps %s" % (key, len(rr), sum(r["overshoot"] is not None for r in rr), cnt(rr, "success"), sorted(set(r["steps"] for r in rr))[:3]))
    # sign checks
    print("\nSign checks")
    print("  yaw error at step 1 > 0 in %d of %d episodes; its range %.1f to %.1f deg" % (sum(r["err1"] > 0 for r in rows), len(rows), min(r["err1"] for r in rows), max(r["err1"] for r in rows)))
    print("  aim_deg at step 1: %s" % mq([r["aim1"] for r in rows]))
    # does a negative rate make the error fall? compare d(error) with rate * DT
    bad = tot = 0
    for key, f in FILES.items():
        for e in json.load(open(D + f))["episodes"]:
            pl = e["push_log"]
            for a, b in zip(pl, pl[1:]):
                tot += 1
                if abs((b["yaw_error_deg"] - a["yaw_error_deg"]) - b["yaw_rate_dps"] * DT) > 0.02:
                    bad += 1
    print("  steps where the change in yaw error differs from rate x 0.2 s by more than 0.02 deg: %d of %d" % (bad, tot))
    print("  pooled Pearson r, raw per-step, series at step i against series at step i + lag (lag in steps of 0.2 s):")
    lags = [-2, -1, 0, 1, 2, 3, 4, 5, 8, 10, 15]
    for a, b, lab in ((1, 0, "net torque -> box rate (raw)"), (4, 3, "net torque -> box rate (1 s means)"), (2, 0, "mean vyaw -> box rate (raw)"),
                      (5, 3, "mean vyaw -> box rate (1 s means)"), (5, 4, "mean vyaw -> net torque (1 s means)")):
        lc = lagcorr(rows, a, b, lags)
        print("    %-36s " % lab + "  ".join("%+d:%+.2f" % (L, lc[L]) for L in lags))
    ov = [r for r in rows if r["overshoot"] is not None]
    report("ALL 60", rows)
    report("OVERSHOOT, all", ov)
    report("OVERSHOOT, task failure", [r for r in ov if not r["success"]])
    report("OVERSHOOT, task success", [r for r in ov if r["success"]])
    report("NO OVERSHOOT", [r for r in rows if r["overshoot"] is None])
    report("ALL TASK SUCCESSES among the 60", [r for r in rows if r["success"]])
    print("\nNon-overshoot episodes, one line each:")
    for r in rows:
        if r["overshoot"] is None:
            print("  %s id %s success %s reason %s steps %d err1 %.1f first-within-15 step %s min/final err n/a" % (r["set"], r["id"], r["success"], r["reason"], r["steps"], r["err1"], None if r["i15"] is None else r["i15"] + 1))
    print("\nPer-episode table (overshoot episodes): set id success | steps: within15, zero, below-15 | 1 s rate at each | 1 s net torque at each | cmd-change step | drive on at crossing")
    for r in ov:
        print("  %-5s %3d %-5s | %3d %3s %3d | %6.1f %6.1f %6.1f | %+.3f %+.3f %+.3f | %4s | %s" % (
            r["set"], r["id"], r["success"], r["i15"] + 1, r["i0"] + 1, r["im"] + 1, r["rates_15"], r["rates_0"], r["rates_m15"],
            r["tq_15"], r["tq_0"], r["tq_m15"], "none" if r["cmd_i"] is None else r["cmd_i"] + 1, r["drive_on_at_end"]))


main()
