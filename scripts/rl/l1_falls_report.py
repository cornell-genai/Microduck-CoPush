"""Tables and clips from the replays of scripts/rl/l1_falls.py (plain Python for `report`; `clips` needs the simulator).

CLIP RULE, fixed before the full replays were looked at: from this machine's replay of l1 seed 1 at 1M on the 14 cm
box (case n3a_s1), (a) the first 4 by start id among episodes that end in a fall within the 444-step limit on a
straight push (turn needed within 15 degrees either way), and (b) the first 2 by start id among the episodes still
running at step 444 in which every duck was commanded to stand still for 5 s straight before step 444.

A trace row is [distance to target (m), box angle error (deg), overlap, box turning rate (deg/s), box movement this
step (mm), per duck [forward command (m/s), turn command, stand-still held, force on the box (N), force toward the
target, force across, turning moment on the box (N m), position along the box (m, + is left), touching the box,
duck tilt (deg), heading minus box heading (deg)], pairs of ducks touching each other, gaps between neighbours (m)].
"""
import json
import math
import os

from l1_falls import CASES, OUT, ROOT, STILL_VX, WINDOW

ORDER = ["n2_10", "n2_14", "n3a_start", "n3a_s1"]
VX, VYAW, HOLD, FORCE, ALONG, ACROSS, TORQUE, POS, TOUCH_BOX, TILT, HEAD = range(11)
DIST, YERR, OVER, YRATE, MOVE, DUCKS, PAIRS, GAPS = range(8)


def med(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return None
    m = len(v) // 2
    return v[m] if len(v) % 2 else 0.5 * (v[m - 1] + v[m])


def fmt(v, f="%.1f"):
    return "" if v is None else f % v


def group(t):
    return "straight" if abs(t) <= 15.0 else "turn"


def roles(e):
    """Each duck's role, by its position along the box at the start and the sign of the turn needed (+ is clockwise,
    for which the left end is the outside of the turn)."""
    pos = [d[POS] for d in e["trace"][0][DUCKS]]
    order = sorted(range(len(pos)), key=lambda j: -pos[j])           # leftmost first
    out = [None] * len(pos)
    straight = abs(e["turn"]) <= 15.0
    for rank, j in enumerate(order):
        if 0 < rank < len(order) - 1:
            out[j] = "middle"
        elif straight:
            out[j] = "end"
        else:
            left = rank == 0
            out[j] = "outer" if left == (e["turn"] > 0) else "inner"
    return out


def stall_step(e, limit):
    run = 0
    for i, r in enumerate(e["trace"][:limit]):
        run = run + 1 if all(d[VX] < STILL_VX for d in r[DUCKS]) else 0
        if run >= 25:
            return i - 24
    return None


def classify(win):
    """What the box was doing in the window before a fall; first match wins. Thresholds are this script's choice."""
    yr = med([abs(r[YRATE]) for r in win])
    mv = med([r[MOVE] for r in win])
    n = len(win[0][DUCKS])
    tq = [sum(r[DUCKS][j][TORQUE] for r in win) / len(win) for j in range(n)]
    force = sum(sum(r[DUCKS][j][FORCE] for r in win) / len(win) for j in range(n))
    if yr >= 3.0:
        return "box turning (3 deg/s or more)"
    if mv >= 3.0:
        return "box moving (3 mm per step or more)"
    if force < 1.0:
        return "hardly any push on the box (under 1 N in all)"
    if max(tq) > 0.02 and min(tq) < -0.02 and abs(sum(tq)) < 0.5 * sum(abs(t) for t in tq):
        return "box stopped, ducks turning it against each other"
    return "box stopped, ducks pushing the same way"


CLASSES = ["box turning (3 deg/s or more)", "box moving (3 mm per step or more)", "box stopped, ducks turning it against each other",
           "box stopped, ducks pushing the same way", "hardly any push on the box (under 1 N in all)"]


def load(case):
    p = os.path.join(ROOT, OUT, case + ".json")
    return json.load(open(p)) if os.path.exists(p) else None


def report(a):
    runs = [(c, load(c)) for c in ORDER]
    runs = [(c, d) for c, d in runs if d]
    L, out = [], {}
    head = lambda cols: ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]      # noqa: E731
    L += ["# Falls and stalls at N = 3 on the 14 cm box: replay tables", "",
          "Made by `scripts/rl/l1_falls.py report` from per-step replays on a Mac (%s): every start of each case's check set (200), "
          "clean starts, at twice the case's step limit. The policy does not see the time, so up to the normal limit an episode is "
          "what the normal evaluation gives on this machine; the pods' episodes differ start by start. \"Before a fall\" means the "
          "last %d control steps (2 s). Nothing was trained and no config file was changed; the 2-duck 14 cm box is built in memory "
          "(box %s, ducks the same 4.5 cm behind the rear face)." % (
              runs[0][1]["machine"], WINDOW, next((d["box_size"] for c, d in runs if c == "n2_14"), "not run")), ""]

    L += ["## 1. Outcomes", ""] + head(["case", "cooperative by the limit", "falls by the limit", "timeouts at the limit",
                                        "of those, by twice the limit: success", "fall", "not done", "timeouts where the whole team stood still 5 s"])
    for c, d in runs:
        E, lim = d["episodes"], d["limit"]
        T = [e for e in E if e["steps"] > lim]
        rec = dict(n=len(E), limit=lim, coop=sum(e["cooperative"] and e["steps"] <= lim for e in E),
                   falls=sum(e["reason"] == "fall" and e["steps"] <= lim for e in E), timeouts=len(T),
                   later_success=sum(e["reason"] == "success" for e in T), later_fall=sum(e["reason"] == "fall" for e in T),
                   later_none=sum(e["reason"] == "timeout" for e in T), stalled=sum(stall_step(e, lim) is not None for e in T),
                   other=sum(e["steps"] <= lim and e["reason"] not in ("fall", "success") for e in E),
                   task_not_coop=sum(e["reason"] == "success" and not e["cooperative"] and e["steps"] <= lim for e in E))
        out.setdefault("outcomes", {})[c] = rec
        L.append("| %s (limit %d) | %d/%d | %d | %d | %d | %d | %d | %d |" % (d["label"], lim, rec["coop"], len(E), rec["falls"], len(T),
                                                                           rec["later_success"], rec["later_fall"], rec["later_none"], rec["stalled"]))
    L += ["", "Falls by the limit, by turn needed (falls / starts):", ""] + head(["case", "below -15", "-15 to +15", "+15 to +45", "above +45"])
    for c, d in runs:
        E, lim = d["episodes"], d["limit"]
        cells = []
        for lo, hi in ((-1e9, -15.0), (-15.0, 15.0), (15.0, 45.0), (45.0, 1e9)):
            S = [e for e in E if (lo < e["turn"] <= hi if lo > -1e8 and lo != -15.0 else (e["turn"] < -15.0 if lo < -1e8 else -15.0 <= e["turn"] <= 15.0))]
            cells.append("%d/%d" % (sum(e["reason"] == "fall" and e["steps"] <= lim for e in S), len(S)))
        L.append("| %s | %s |" % (d["label"], " | ".join(cells)))

    L += ["", "## 2. Which duck falls, and whether it touched a neighbour", "",
          "Role: by the duck's place along the box at the start. On a turn (turn needed over 15 degrees either way) the end duck on the "
          "outside of the turn is outer and the other end inner; on a straight push the two ends are both \"end\". A fall can involve "
          "more than one duck.", ""]
    L += head(["case", "falls", "ducks that fell", "on turns: outer", "middle", "inner", "on straight pushes: end", "middle",
               "median fall step", "faller touched another duck before the fall", "median steps of the 10 it was touching",
               "median gap to its nearest neighbour before the fall (m)", "smallest such gap (m)"])
    for c, d in runs:
        E, lim = d["episodes"], d["limit"]
        F = [e for e in E if e["reason"] == "fall" and e["steps"] <= lim]
        cnt = {"outer": 0, "middle": 0, "inner": 0, "end": 0, "smiddle": 0}
        touched, tsteps, gaps, fallers = 0, [], [], 0
        for e in F:
            ro, win = roles(e), e["trace"][-WINDOW:]
            for j, fell in enumerate(e["fell"]):
                if not fell:
                    continue
                fallers += 1
                cnt["smiddle" if (ro[j] == "middle" and group(e["turn"]) == "straight") else ro[j]] += 1
                ts = sum(any(j in p for p in r[PAIRS]) for r in win)
                touched += ts > 0
                tsteps.append(ts)
                g = [min([r[GAPS][i] for i in (j - 1, j) if 0 <= i < len(r[GAPS])]) for r in win]
                gaps.append(min(g))
        rec = dict(falls=len(F), fallers=fallers, roles=cnt, fall_step=med([e["steps"] for e in F]), touched=touched,
                   touch_steps=med(tsteps), gap=med(gaps), gap_min=min(gaps) if gaps else None)
        out.setdefault("fallers", {})[c] = rec
        L.append("| %s | %d | %d | %d | %d | %d | %d | %d | %s | %d of %d | %s | %s | %s |" % (
            d["label"], len(F), fallers, cnt["outer"], cnt["middle"], cnt["inner"], cnt["end"], cnt["smiddle"], fmt(rec["fall_step"], "%.0f"),
            touched, fallers, fmt(rec["touch_steps"], "%.0f"), fmt(rec["gap"], "%.3f"), fmt(rec["gap_min"], "%.3f")))
    L += ["", "For scale, how often ducks touch each other when nobody falls (episodes that end in success by the limit): share of steps "
          "with any two ducks touching, and the median gap between neighbours.", ""]
    L += head(["case", "successes", "share of steps with ducks touching", "median gap between neighbours (m)", "same share in episodes that end in a fall",
               "share of steps by pair (left to right)"])
    for c, d in runs:
        E, lim = d["episodes"], d["limit"]
        S = [e for e in E if e["reason"] == "success" and e["steps"] <= lim]
        F = [e for e in E if e["reason"] == "fall" and e["steps"] <= lim]
        sh = lambda X: (sum(sum(bool(r[PAIRS]) for r in e["trace"]) for e in X) / max(1, sum(len(e["trace"]) for e in X)))     # noqa: E731
        n = d["n_ducks"]
        pairs = {}
        for e in S + F:
            pos = [x[POS] for x in e["trace"][0][DUCKS]]
            rank = {j: r for r, j in enumerate(sorted(range(n), key=lambda j: -pos[j]))}
            for r in e["trace"]:
                for p in r[PAIRS]:
                    key = "-".join(str(x + 1) for x in sorted(rank[j] for j in p))
                    pairs[key] = pairs.get(key, 0) + 1
        tot = max(1, sum(len(e["trace"]) for e in S + F))
        rec = dict(successes=len(S), touch_share=sh(S), gap=med([g for e in S for r in e["trace"] for g in r[GAPS]]), touch_share_falls=sh(F),
                   pairs={k: v / tot for k, v in sorted(pairs.items())})
        out.setdefault("touching", {})[c] = rec
        L.append("| %s | %d | %.0f%% | %s | %.0f%% | %s |" % (d["label"], len(S), 100 * rec["touch_share"], fmt(rec["gap"], "%.3f"),
                                                            100 * rec["touch_share_falls"],
                                                            ", ".join("%s: %.0f%%" % (k, 100 * v) for k, v in rec["pairs"].items())))

    L += ["", "## 3. What the box was doing before a fall", "",
          "Over the 2 s before each fall, first match: the box was turning (median turning rate 3 degrees per second or more); it was "
          "moving (3 mm per step or more); it was stopped with hardly any push (all ducks together under 1 N); it was stopped with the "
          "ducks' turning moments on it opposed (one duck turning it each way and the net under half of the sum); it was stopped with "
          "the ducks pushing the same way. Thresholds are this script's choice.", ""]
    L += head(["case", "falls"] + CLASSES)
    for c, d in runs:
        E, lim = d["episodes"], d["limit"]
        F = [e for e in E if e["reason"] == "fall" and e["steps"] <= lim and len(e["trace"]) >= WINDOW]
        cl = [classify(e["trace"][-WINDOW:]) for e in F]
        out.setdefault("before_fall_class", {})[c] = {k: cl.count(k) for k in CLASSES}
        L.append("| %s | %d | %s |" % (d["label"], len(F), " | ".join(str(cl.count(k)) for k in CLASSES)))
    L += ["", "Medians over falls, in the 2 s before the fall (in brackets: the same over the episode's earlier steps):", ""]
    L += head(["case", "box movement (mm per step)", "box turning rate (deg/s, absolute)", "ducks touching the box (of N)", "total force on the box (N)",
               "force toward the target (N)", "distance to the target (m)", "overlap", "box angle error (deg)", "faller touching the box (share of steps)",
               "faller's heading off the box's push direction (deg)", "faller's forward command (share of full)", "faller's turn command (absolute, share of full)",
               "faller beyond the end of the box"])
    for c, d in runs:
        E, lim = d["episodes"], d["limit"]
        F = [e for e in E if e["reason"] == "fall" and e["steps"] <= lim and len(e["trace"]) >= 2 * WINDOW]
        half = d["box_size"][0] / 2.0
        def stat(fn, F=F):
            a = med([fn(e["trace"][-WINDOW:], e) for e in F])
            b = med([fn(e["trace"][:-WINDOW], e) for e in F])
            return a, b
        n = d["n_ducks"]
        fj = lambda e: [j for j, f in enumerate(e["fell"]) if f][0]      # noqa: E731
        vy_max = max([abs(x[VYAW]) for e in E[:40] for r in e["trace"] for x in r[DUCKS]] or [1.0])
        cols = [stat(lambda w, e: med([r[MOVE] for r in w])), stat(lambda w, e: med([abs(r[YRATE]) for r in w])),
                stat(lambda w, e: sum(sum(x[TOUCH_BOX] for x in r[DUCKS]) for r in w) / len(w)),
                stat(lambda w, e: sum(sum(x[FORCE] for x in r[DUCKS]) for r in w) / len(w)),
                stat(lambda w, e: sum(sum(x[ALONG] for x in r[DUCKS]) for r in w) / len(w)),
                stat(lambda w, e: w[-1][DIST]), stat(lambda w, e: w[-1][OVER]), stat(lambda w, e: abs(w[-1][YERR])),
                stat(lambda w, e: sum(r[DUCKS][fj(e)][TOUCH_BOX] for r in w) / len(w)),
                stat(lambda w, e: med([abs((r[DUCKS][fj(e)][HEAD] + 90.0 + 180.0) % 360.0 - 180.0) for r in w])),
                stat(lambda w, e: sum(r[DUCKS][fj(e)][VX] for r in w) / len(w) / 0.3),
                stat(lambda w, e: sum(abs(r[DUCKS][fj(e)][VYAW]) for r in w) / len(w) / vy_max)]
        beyond = sum(any(abs(r[DUCKS][fj(e)][POS]) > half for r in e["trace"][-WINDOW:]) for e in F)
        out.setdefault("before_fall", {})[c] = dict(n=len(F), cols=cols, beyond=beyond, vyaw_max=vy_max)
        L.append("| %s | %s | %d of %d |" % (d["label"], " | ".join("%s (%s)" % (fmt(a, "%.2f"), fmt(b, "%.2f")) for a, b in cols), beyond, len(F)))

    L += ["", "## 4. The team-stands-still timeouts", "",
          "Episodes still running at the limit in which every duck was commanded to stand still (forward command under %.2f m/s, which "
          "puts the duck on its standing policy) for 5 s straight. \"Stopped for good\": the step a duck began the stand-still run it was "
          "in when the whole team stalled." % STILL_VX, ""]
    L += head(["case", "stalled timeouts", "median step the team stall began", "earliest", "latest", "median steps from the first duck stopping for good to the last",
               "first to stop, on turns: outer", "middle", "inner", "first to stop, straight: end", "middle",
               "some duck moves again before the limit", "before twice the limit", "median distance left (m)", "median overlap", "median angle error (deg)"])
    for c, d in runs:
        E, lim = d["episodes"], d["limit"]
        S = [(e, stall_step(e, lim)) for e in E if e["steps"] > lim]
        S = [(e, x) for e, x in S if x is not None]
        first = {"outer": 0, "middle": 0, "inner": 0, "end": 0, "smiddle": 0}
        spans, again, again2 = [], 0, 0
        for e, x in S:
            ro, n = roles(e), len(e["fell"])
            begin = []
            for j in range(n):
                i = x
                while i > 0 and e["trace"][i - 1][DUCKS][j][VX] < STILL_VX:
                    i -= 1
                begin.append(i)
            spans.append(max(begin) - min(begin))
            for j in range(n):
                if begin[j] == min(begin):
                    first["smiddle" if (ro[j] == "middle" and group(e["turn"]) == "straight") else ro[j]] += 1
            again += any(any(q[VX] >= STILL_VX for q in r[DUCKS]) for r in e["trace"][x + 25:lim])
            again2 += any(any(q[VX] >= STILL_VX for q in r[DUCKS]) for r in e["trace"][x + 25:])
        rec = dict(n=len(S), step=med([x for _, x in S]), earliest=min([x for _, x in S], default=None), latest=max([x for _, x in S], default=None),
                   span=med(spans), first=first, again=again, again2=again2, dist=med([e["trace"][x][DIST] for e, x in S]),
                   overlap=med([e["trace"][x][OVER] for e, x in S]), angle=med([abs(e["trace"][x][YERR]) for e, x in S]))
        out.setdefault("stalls", {})[c] = rec
        L.append("| %s | %d | %s | %s | %s | %s | %d | %d | %d | %d | %d | %d | %d | %s | %s | %s |" % (
            d["label"], len(S), fmt(rec["step"], "%.0f"), fmt(rec["earliest"], "%.0f"), fmt(rec["latest"], "%.0f"), fmt(rec["span"], "%.0f"),
            first["outer"], first["middle"], first["inner"], first["end"], first["smiddle"], again, again2,
            fmt(rec["dist"], "%.3f"), fmt(rec["overlap"], "%.2f"), fmt(rec["angle"])))
    L += ["", "How long each duck uses the stand-still action, in the stalled timeouts: median steps held up to the limit, then (in brackets) "
          "median steps held before the team stall began.", ""]
    L += head(["case", "turn", "episodes", "outer / end", "middle", "inner"])
    for c, d in runs:
        E, lim = d["episodes"], d["limit"]
        S = [(e, stall_step(e, lim)) for e in E if e["steps"] > lim]
        S = [(e, x) for e, x in S if x is not None]
        for g in ("straight", "turn"):
            G = [(e, x) for e, x in S if group(e["turn"]) == g]
            if not G:
                continue
            cells = []
            for want in (("end",) if g == "straight" else ("outer",), ("middle",), ("inner",)):
                tot, pre = [], []
                for e, x in G:
                    ro = roles(e)
                    for j, r_ in enumerate(ro):
                        if r_ in want:
                            tot.append(sum(r[DUCKS][j][HOLD] for r in e["trace"][:lim]))
                            pre.append(sum(r[DUCKS][j][HOLD] for r in e["trace"][:x]))
                cells.append("%s (%s)" % (fmt(med(tot), "%.0f"), fmt(med(pre), "%.0f")) if tot else "")
            out.setdefault("stand_still_steps", {}).setdefault(c, {})[g] = cells
            L.append("| %s | %s | %d | %s |" % (d["label"], g, len(G), " | ".join(cells)))
    L += ["", "For scale, the same in episodes that end in success by the limit (median steps held, and as a share of the episode):", ""]
    L += head(["case", "turn", "episodes", "outer / end", "middle", "inner"])
    for c, d in runs:
        E, lim = d["episodes"], d["limit"]
        for g in ("straight", "turn"):
            G = [e for e in E if e["reason"] == "success" and e["steps"] <= lim and group(e["turn"]) == g]
            if not G:
                continue
            cells = []
            for want in (("end",) if g == "straight" else ("outer",), ("middle",), ("inner",)):
                tot, shr = [], []
                for e in G:
                    for j, r_ in enumerate(roles(e)):
                        if r_ in want:
                            h = sum(r[DUCKS][j][HOLD] for r in e["trace"])
                            tot.append(h)
                            shr.append(h / len(e["trace"]))
                cells.append("%s (%.0f%%)" % (fmt(med(tot), "%.0f"), 100 * med(shr)) if tot else "")
            L.append("| %s | %s | %d | %s |" % (d["label"], g, len(G), " | ".join(cells)))

    open(a.out + ".md", "w").write("\n".join(L) + "\n")
    json.dump(out, open(a.out + ".json", "w"), indent=1)
    print("\n".join(L))


SPACING = [("n3a_start", "n3w_start", "n1 seed 1, no training at N = 3"), ("n3a_s1", "n3w_s1", "l1 seed 1 at 1M")]


def spacing_row(d):
    """The spacing test's numbers for one case (outcomes read at the case's step limit)."""
    E, lim, half = d["episodes"], d["limit"], d["box_size"][0] / 2.0
    by = [e for e in E if e["steps"] <= lim]
    F = [e for e in by if e["reason"] == "fall"]
    S = [e for e in by if e["reason"] == "success"]
    T = [(e, stall_step(e, lim)) for e in E if e["steps"] > lim]
    ST = [(e, x) for e, x in T if x is not None]
    touch = lambda rows: sum(bool(r[PAIRS]) for r in rows)                   # noqa: E731
    succ_steps = sum(len(e["trace"]) for e in S)
    pre = [e["trace"][:(stall_step(e, lim) if stall_step(e, lim) is not None else lim)] for e in E]
    end_fallers = past_fallers = fallers = 0
    for e in F:
        ro = roles(e)
        for j, fell in enumerate(e["fell"]):
            if fell:
                fallers += 1
                if ro[j] != "middle":
                    end_fallers += 1
                    past_fallers += any(abs(r[DUCKS][j][POS]) > half for r in e["trace"][-WINDOW:])
    ends = past = 0
    for e in E:
        for j, r_ in enumerate(roles(e)):
            if r_ != "middle":
                ends += 1
                past += any(abs(r[DUCKS][j][POS]) > half for r in e["trace"][:lim])
    first = {"outer": 0, "middle": 0, "inner": 0, "end": 0, "smiddle": 0}
    for e, x in ST:
        ro, n = roles(e), len(e["fell"])
        begin = []
        for j in range(n):
            i = x
            while i > 0 and e["trace"][i - 1][DUCKS][j][VX] < STILL_VX:
                i -= 1
            begin.append(i)
        for j in range(n):
            if begin[j] == min(begin):
                first["smiddle" if (ro[j] == "middle" and group(e["turn"]) == "straight") else ro[j]] += 1
    bins = {}
    for name, test in (("below -15", lambda t: t < -15), ("-15 to +15", lambda t: -15 <= t <= 15), ("+15 to +45", lambda t: 15 < t <= 45),
                       ("above +45", lambda t: t > 45)):
        G = [e for e in E if test(e["turn"])]
        bins[name] = dict(n=len(G), coop=sum(e["cooperative"] and e["steps"] <= lim for e in G),
                          falls=sum(e["reason"] == "fall" and e["steps"] <= lim for e in G))
    return dict(n=len(E), limit=lim, box=d["box_size"], coop=sum(e["cooperative"] for e in by), task=len(S), falls=len(F),
                falls_130=sum(e["reason"] == "fall" and e["steps"] <= 130 for e in E), timeouts=len(T), stalls=len(ST),
                touch_success=touch([r for e in S for r in e["trace"]]) / max(1, succ_steps), success_steps=succ_steps,
                touch_before_stall=touch([r for rows in pre for r in rows]) / max(1, sum(len(rows) for rows in pre)),
                gap_success=med([g for e in S for r in e["trace"] for g in r[GAPS]]),
                fallers=fallers, end_fallers=end_fallers, end_fallers_past=past_fallers, end_ducks=ends, end_ducks_past=past,
                first_still=first, stall_step=med([x for _, x in ST]), bins=bins,
                fall_ids=sorted(e["id"] for e in F), coop_ids=sorted(e["id"] for e in by if e["cooperative"]))


def paired(a_ids, b_ids, ids):
    """Rate of b minus rate of a over the same starts, in points, with a 95% interval (normal approximation)."""
    x = [(i in b_ids) - (i in a_ids) for i in ids]
    n = len(x)
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return 100 * m, 100 * (m - 1.96 * sd / math.sqrt(n)), 100 * (m + 1.96 * sd / math.sqrt(n))


def spacing(a):
    """The spacing test: the 30 cm box next to the 20 cm box, and the plan's rule scored as written."""
    L, out = [], {"policies": {}}
    L += ["# s1 spacing test: ducks 30 cm apart against 20 cm at N = 3", "",
          "Made by `scripts/rl/l1_falls.py spacing` from per-step replays on a Mac: 200 clean check starts per case (the same box and "
          "target poses for both boxes), every duck active, both boxes with a 444-step limit. 20 cm: the 0.48 m long, 14 cm deep box. "
          "30 cm: the 0.68 m long, 14 cm deep box. Both 0.90 kg. Nothing was trained.", ""]
    rows = {}
    for c20, c30, name in SPACING:
        d20, d30 = load(c20), load(c30)
        if not d20 or not d30:
            continue
        ids20, ids30 = sorted(e["id"] for e in d20["episodes"]), sorted(e["id"] for e in d30["episodes"])
        r20, r30 = spacing_row(d20), spacing_row(d30)
        same = ids20 == ids30 and all(abs(x["turn"] - y["turn"]) < 1e-6 for x, y in zip(sorted(d20["episodes"], key=lambda e: e["id"]),
                                                                                         sorted(d30["episodes"], key=lambda e: e["id"])))
        pf = paired(set(r20["fall_ids"]), set(r30["fall_ids"]), ids20) if ids20 == ids30 else None
        pc = paired(set(r20["coop_ids"]), set(r30["coop_ids"]), ids20) if ids20 == ids30 else None
        half_ok = r30["falls"] * 2 <= r20["falls"]
        touch_ok = r30["touch_success"] < 0.30
        rows[name] = (r20, r30, pf, pc, half_ok, touch_ok, same)
        out["policies"][name] = {"20cm": r20, "30cm": r30, "same_starts": same, "paired_falls_points": pf, "paired_cooperative_points": pc,
                                 "falls_at_most_half": half_ok, "touching_below_30pct": touch_ok}
    ok = bool(rows) and all(v[4] and v[5] for v in rows.values())
    out["rule"] = ("Crowding is confirmed as the main cause if falls drop by at least half and touching drops below 30% of steps "
                   "(both policies, falls within the step limit, touching in episodes that end in success).")
    out["confirmed"] = ok
    L += ["## The rule (fixed before the runs)", "", out["rule"], ""]
    L += ["| policy | falls, 20 cm | falls, 30 cm | at most half | touching in successes, 20 cm | 30 cm | below 30% | both met |", "|---|---|---|---|---|---|---|---|"]
    for name, (r20, r30, pf, pc, half_ok, touch_ok, same) in rows.items():
        L.append("| %s | %d/200 | %d/200 | %s | %.0f%% | %.0f%% | %s | %s |" % (name, r20["falls"], r30["falls"], "yes" if half_ok else "no",
                                                                            100 * r20["touch_success"], 100 * r30["touch_success"],
                                                                            "yes" if touch_ok else "no", "yes" if half_ok and touch_ok else "no"))
    L += ["", "**%s**" % ("CONFIRMED by the rule: both policies meet both conditions." if ok else
                          "NOT CONFIRMED by the rule: not every policy meets both conditions."), ""]
    L += ["## Side by side", ""]
    for name, (r20, r30, pf, pc, half_ok, touch_ok, same) in rows.items():
        L += ["**%s**%s" % (name, "" if same else " (the two sets do not hold the same starts)"), "", "| | 20 cm | 30 cm |", "|---|---|---|"]
        f = lambda k, fmt="%d": (fmt % r20[k], fmt % r30[k])                  # noqa: E731
        pct = lambda k: ("%.0f%%" % (100 * r20[k]), "%.0f%%" % (100 * r30[k]))   # noqa: E731
        line = lambda label, pair: L.append("| %s | %s | %s |" % (label, pair[0], pair[1]))   # noqa: E731
        line("cooperative success (of 200)", f("coop"))
        line("task success", f("task"))
        line("falls within 444 steps", f("falls"))
        line("falls within the first 130 steps", f("falls_130"))
        line("timeouts at 444 steps", f("timeouts"))
        line("team stalls (every duck standing still 5 s straight)", f("stalls"))
        line("median step the team stall began", (fmt(r20["stall_step"], "%.0f"), fmt(r30["stall_step"], "%.0f")))
        line("steps with two ducks touching, in successes", pct("touch_success"))
        line("steps with two ducks touching, every episode, before any team stall", pct("touch_before_stall"))
        line("median gap between neighbours in successes (m)", (fmt(r20["gap_success"], "%.3f"), fmt(r30["gap_success"], "%.3f")))
        line("ducks that fell", f("fallers"))
        line("end ducks that fell, and of those past the end of the box in the last 2 s",
             tuple("%d, %d" % (r["end_fallers"], r["end_fallers_past"]) for r in (r20, r30)))
        line("end ducks ever past the end of the box (of 400)", tuple("%d (%.0f%%)" % (r["end_ducks_past"], 100.0 * r["end_ducks_past"] / r["end_ducks"])
                                                                      for r in (r20, r30)))
        line("first to stand still in team stalls, on turns: outer, middle, inner",
             tuple("%d, %d, %d" % (r["first_still"]["outer"], r["first_still"]["middle"], r["first_still"]["inner"]) for r in (r20, r30)))
        line("first to stand still, straight pushes: end, middle", tuple("%d, %d" % (r["first_still"]["end"], r["first_still"]["smiddle"]) for r in (r20, r30)))
        for b in ("below -15", "-15 to +15", "+15 to +45", "above +45"):
            line("turn needed %s: cooperative, falls (of %d)" % (b, r20["bins"][b]["n"]),
                 tuple("%d, %d" % (r["bins"][b]["coop"], r["bins"][b]["falls"]) for r in (r20, r30)))
        if pf:
            L += ["", "Paired on the same 200 starts, 30 cm minus 20 cm: falls %+.1f points (95%% interval %.1f to %.1f); cooperative success "
                  "%+.1f points (%.1f to %.1f)." % (pf + pc)]
        L.append("")
    open(a.out + ".md", "w").write("\n".join(L) + "\n")
    json.dump(out, open(a.out + ".json", "w"), indent=1)
    print("\n".join(L))


ENDS = [("n3a_start", "n3e_start", "n3w_start", "n1 seed 1, no training at N = 3", 51, 69),
        ("n3a_s1", "n3e_s1", "n3w_s1", "l1 seed 1 at 1M", 50, 62)]      # (A, E, W, name, "longer box" at most, "spacing" at least)


def ends_verdict(falls):
    """The box-ends rule on the fall counts of box E, one (falls, at most, at least) per policy."""
    if all(f <= lo for f, lo, hi in falls):
        return "The longer box explains the drop"
    if all(f >= hi for f, lo, hi in falls):
        return "The spacing explains the drop"
    return "Both, or not settled"


def ends(a):
    """The box-ends test: box E (0.68 m, 20 cm) between box A (0.48 m, 20 cm) and box W (0.68 m, 30 cm), rule scored."""
    L, out, scored = [], {"policies": {}}, []
    L += ["# s2 box-ends test: the 0.68 m box with ducks 20 cm apart, next to boxes A and W", "",
          "Made by `scripts/rl/l1_falls.py ends` from per-step replays on a Mac: 200 clean check starts per case (the same box and "
          "target poses for all three boxes), every duck active, 444-step limit. A: 0.48 m long, ducks 20 cm apart. E: 0.68 m long, "
          "20 cm apart. W: 0.68 m long, 30 cm apart. All 14 cm deep, 0.90 kg. Nothing was trained.", ""]
    body = []
    for ca, ce, cw, name, lo, hi in ENDS:
        D = [load(c) for c in (ca, ce, cw)]
        if not all(D):
            continue
        R3 = [spacing_row(d) for d in D]
        ids = [sorted(e["id"] for e in d["episodes"]) for d in D]
        same = ids[0] == ids[1] == ids[2]
        pair = {}
        if same:
            for k, j in (("A", 0), ("W", 2)):
                pair["falls_E_minus_" + k] = paired(set(R3[j]["fall_ids"]), set(R3[1]["fall_ids"]), ids[0])
                pair["cooperative_E_minus_" + k] = paired(set(R3[j]["coop_ids"]), set(R3[1]["coop_ids"]), ids[0])
        scored.append((name, R3, lo, hi))
        out["policies"][name] = {"A": R3[0], "E": R3[1], "W": R3[2], "same_starts": same, "paired_points": pair,
                                 "longer_box_at_most": lo, "spacing_at_least": hi}
        body += ["**%s**%s" % (name, "" if same else " (the three sets do not hold the same starts)"), "",
                 "| | A: 0.48 m, 20 cm | E: 0.68 m, 20 cm | W: 0.68 m, 30 cm |", "|---|---|---|---|"]
        line = lambda label, f: body.append("| %s | %s |" % (label, " | ".join(f(r) for r in R3)))    # noqa: E731
        line("cooperative success (of 200)", lambda r: "%d" % r["coop"])
        line("task success", lambda r: "%d" % r["task"])
        line("falls within 444 steps", lambda r: "%d" % r["falls"])
        line("falls within the first 130 steps", lambda r: "%d" % r["falls_130"])
        line("timeouts at 444 steps", lambda r: "%d" % r["timeouts"])
        line("team stalls (every duck standing still 5 s straight)", lambda r: "%d" % r["stalls"])
        line("median step the team stall began", lambda r: fmt(r["stall_step"], "%.0f"))
        line("steps with two ducks touching, in successes", lambda r: "%.0f%%" % (100 * r["touch_success"]))
        line("steps with two ducks touching, every episode, before any team stall", lambda r: "%.0f%%" % (100 * r["touch_before_stall"]))
        line("median distance between neighbours in successes (m)", lambda r: fmt(r["gap_success"], "%.3f"))
        line("ducks that fell", lambda r: "%d" % r["fallers"])
        line("end ducks that fell; of those, past the end of the box in the last 2 s", lambda r: "%d; %d" % (r["end_fallers"], r["end_fallers_past"]))
        line("middle ducks that fell", lambda r: "%d" % (r["fallers"] - r["end_fallers"]))
        line("end ducks ever past the end of the box (of 400)", lambda r: "%d (%.0f%%)" % (r["end_ducks_past"], 100.0 * r["end_ducks_past"] / r["end_ducks"]))
        line("first to stand still in team stalls, on turns: outer, middle, inner",
             lambda r: "%d, %d, %d" % (r["first_still"]["outer"], r["first_still"]["middle"], r["first_still"]["inner"]))
        line("first to stand still, straight pushes: end, middle", lambda r: "%d, %d" % (r["first_still"]["end"], r["first_still"]["smiddle"]))
        for b in ("below -15", "-15 to +15", "+15 to +45", "above +45"):
            line("turn needed %s: cooperative, falls (of %d)" % (b, R3[0]["bins"][b]["n"]), lambda r, b=b: "%d, %d" % (r["bins"][b]["coop"], r["bins"][b]["falls"]))
        if pair:
            body += ["", "Paired on the same 200 starts, in points with 95%% intervals. E minus A: falls %+.1f (%.1f to %.1f), cooperative success "
                     "%+.1f (%.1f to %.1f). E minus W: falls %+.1f (%.1f to %.1f), cooperative success %+.1f (%.1f to %.1f)."
                     % (pair["falls_E_minus_A"] + pair["cooperative_E_minus_A"] + pair["falls_E_minus_W"] + pair["cooperative_E_minus_W"])]
        body.append("")
    verdict = ends_verdict([(R3[1]["falls"], lo, hi) for _, R3, lo, hi in scored]) if len(scored) == len(ENDS) else "not every case has been run"
    out["rule"] = ("The longer box explains the drop in falls if box E has at most 51 (n1 seed 1) and at most 50 (l1 seed 1 at 1M) falls; the "
                   "spacing explains it if box E has at least 69 and at least 62; anything else is both, or not settled.")
    out["verdict"] = verdict
    L += ["## The rule (fixed before the runs)", "", out["rule"], "",
          "| policy | falls, A | falls, E | falls, W | longer box if at most | spacing if at least |", "|---|---|---|---|---|---|"]
    for name, R3, lo, hi in scored:
        L.append("| %s | %d/200 | %d/200 | %d/200 | %d | %d |" % (name, R3[0]["falls"], R3[1]["falls"], R3[2]["falls"], lo, hi))
    L += ["", "**%s.**" % verdict, "", "## Side by side", ""] + body
    open(a.out + ".md", "w").write("\n".join(L) + "\n")
    json.dump(out, open(a.out + ".json", "w"), indent=1)
    print("\n".join(L))


def picks():
    d = load("n3a_s1")
    E, lim = sorted(d["episodes"], key=lambda e: e["id"]), d["limit"]
    falls = [e for e in E if e["reason"] == "fall" and e["steps"] <= lim and abs(e["turn"]) <= 15.0][:4]
    stalls = [(e, stall_step(e, lim)) for e in E if e["steps"] > lim]
    stalls = [(e, x) for e, x in stalls if x is not None][:2]
    return d, falls, stalls


def clips(a):
    from multiprocessing import Pool
    import scaling_setup as S
    import tip_eval as T
    os.chdir(ROOT)
    d, falls, stalls = picks()
    os.makedirs(a.out, exist_ok=True)
    made = []
    jobs = [(e, None, "fall_straight") for e in falls] + [(e, x, "team_stands_still") for e, x in stalls]
    for e, x, kind in jobs:
        ro = roles(e)
        who = ", ".join("%s duck" % ro[j] for j, f in enumerate(e["fell"]) if f)
        stop = None if x is None else min(d["limit"], x + 100)          # a stall clip ends 20 s after the team stops
        name = "l1s1_n3a_%s_start%03d" % (kind, e["id"])
        cap = ["N 3, 14 cm box, l1 seed 1 at 1M, start %d, turn needed %+.0f deg" % (e["id"], e["turn"]),
               ("fall at step %d (%s)" % (e["steps"], who)) if x is None else "whole team stands still from step %d; clip ends at step %d" % (x, stop)]
        w = dict(config=d["config"], set=d["set"], controller="policy", policy=d["policy"], noise_values=S.CLEAN_NOISE,
                 max_steps_override=stop, history_steps=4)
        with Pool(1, initializer=T._init, initargs=(w,)) as p:
            r = p.apply(T._clip, ((e["k"], cap, os.path.join(ROOT, a.out, name), "default"),))
        want = (e["reason"], e["steps"]) if x is None else ("timeout", stop)
        same = (r["reason"], r["steps"]) == want
        made.append({"file": name + ".gif", "kind": kind, "id": e["id"], "turn_deg": round(e["turn"], 1), "replay": {"reason": e["reason"], "steps": e["steps"]},
                     "clip": {"reason": r["reason"], "steps": r["steps"]}, "clip_step_limit": stop, "stall_step": x, "fell_roles": who,
                     "same_as_replay": same, "kb": round(r["gif"]["bytes"] / 1024), "under_limit": r["gif"]["under_limit"]})
        print("clip %s: %s at step %d, %s the replay, %d KB" % (name, r["reason"], r["steps"], "same as" if same else "DIFFERENT FROM", made[-1]["kb"]), flush=True)
    json.dump({"rule": __doc__.split("CLIP RULE")[1].split("\n\n")[0].strip(", ").replace("\n", " "), "case": "n3a_s1", "machine": d["machine"], "clips": made},
              open(os.path.join(a.out, "falls_gifs.json"), "w"), indent=1)
