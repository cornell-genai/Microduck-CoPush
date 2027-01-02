"""r1: does the reward favour stopping for good over pushing on? Analysis of existing 3-duck episodes, no new evaluations.

    scripts/rl.sh scripts/rl/r1_reward_stall.py check     # rebuilt reward terms against the simulator's own, 6 Mac episodes
    scripts/rl.sh scripts/rl/r1_reward_stall.py report    # tables, json and the figure

The plan and the rule are in experiments/stage3-scaling/decentralized/r1-reward-stall/README.md (part 1). The reward terms
of an episode are rebuilt from its per-step record (box distance, angle error, overlap), its length and its ending.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

E = "experiments/stage3-scaling/decentralized/r1-reward-stall"
EVALS = "runs/stage3-scaling/g1/evals"
SET = "experiments/test_sets/variants/stage3_n3a_checks.json"
POLICIES = [("n1s1", "n1 seed 1"), ("l1s1_1M", "l1 seed 1"), ("l1s2_1M", "l1 seed 2"), ("s1_995328", "g1 seed 1"), ("s2_995328", "g1 seed 2")]
LIMIT = 444
W_POS, W_YAW, W_OVER, TIME_TOTAL, FALL, BOX_FAIL, BONUS = 10.0, 1.0, 8.0, 3.0, 10.0, 10.0, 10.0   # the l1 / g1 reward (checked by `check`)
GAMMA = 0.99                                               # PPO's discount in these runs
BAND = 0.05                                                # metres of box distance to the target: the matching band
TERMS = ("progress", "angle", "overlap", "time", "fall", "box_fail", "success")
DIST, YERR, OVER, DUCKS = 0, 1, 2, 5
VX = 0
KINDS = ("team stall", "fall", "success", "other")


def rp(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def start_state(start, doc):
    """Box distance (m), angle error (degrees, modulo 180) and overlap at the start of an episode, from the set."""
    from copush.overlap import overlap_fraction
    t = doc["target"]
    d = math.hypot(start["x"] - t["x"], start["y"] - t["y"])
    e = abs((start["yaw"] - t["yaw"] + 90.0) % 180.0 - 90.0)
    o = overlap_fraction((start["x"], start["y"]), math.radians(start["yaw"]), doc["box"]["size"][:2],
                         (t["x"], t["y"]), math.radians(t["yaw"]), t["size"])
    return d, e, o


def step_rewards(ep, s0, limit=LIMIT):
    """One dict of reward terms per step of the episode. s0 = (distance, angle error deg, overlap) before the first step."""
    out, prev = [], s0
    n = len(ep["trace"])
    for i, r in enumerate(ep["trace"]):
        t = {k: 0.0 for k in TERMS}
        t["progress"] = W_POS * (prev[0] - r[DIST])
        t["angle"] = W_YAW * math.radians(prev[1] - abs(r[YERR]))       # the record keeps the sign; the reward uses the size
        t["overlap"] = W_OVER * (prev[2] - r[OVER]) * -1.0
        t["time"] = -TIME_TOTAL / limit
        if i == n - 1:
            if ep["reason"] == "fall":
                t["fall"] = -FALL
            elif ep["reason"] in ("box_tipped", "box_lost"):
                t["box_fail"] = -BOX_FAIL
            elif ep["reason"] == "success":
                t["success"] = BONUS
        out.append(t)
        prev = (r[DIST], abs(r[YERR]), r[OVER])
    return out


def stall_step(ep, limit=LIMIT):
    """The step at which every duck's commanded forward speed is below 0.02 for 25 steps straight (None if never)."""
    run = 0
    for i, r in enumerate(ep["trace"][:limit]):
        run = run + 1 if all(d[VX] < 0.02 for d in r[DUCKS]) else 0
        if run >= 25:
            return i - 24
    return None


def kind(ep):
    if ep["reason"] == "timeout" and stall_step(ep) is not None:
        return "team stall"
    return ep["reason"] if ep["reason"] in ("fall", "success") else "other"


def togo(rew, s, gamma=1.0):
    """Reward from step s to the end, each step's reward summed over its terms; discounted from step s when gamma < 1."""
    return sum((gamma ** (i - s)) * sum(t.values()) for i, t in enumerate(rew) if i >= s)


def before(ep, s0, i):
    """The state (distance, angle error, overlap) before step i."""
    r = None if i == 0 else ep["trace"][i - 1]
    return s0 if i == 0 else (r[DIST], abs(r[YERR]), r[OVER])


def mean(v):
    return sum(v) / len(v) if v else None


def med(v):
    v = sorted(v)
    return None if not v else (v[len(v) // 2] if len(v) % 2 else 0.5 * (v[len(v) // 2 - 1] + v[len(v) // 2]))


def quart(v):
    v = sorted(v)
    return None if not v else [v[int(0.25 * (len(v) - 1))], med(v), v[int(0.75 * (len(v) - 1) + 0.999)]]


def load():
    doc = json.load(open(rp(SET)))
    s0 = {s["id"]: start_state(s, doc) for s in doc["starts"]}
    out = {}
    for label, _ in POLICIES:
        eps = json.load(open(rp(f"{EVALS}/{label}_n3.json")))["episodes"]
        out[label] = [dict(ep=e, s0=s0[e["id"]], rew=step_rewards(e, s0[e["id"]]), kind=kind(e), stall=stall_step(e)) for e in eps]
    return out


MOVE = 4
SLOW_MM, SLOW_STEPS = 1.0, 10                                # "box nearly stopped": it moved under 1 mm per step over the last 10 steps


def slow_before(ep, i):
    """Mean box movement (mm per step) over the 10 steps before step i (None in the first 10 steps)."""
    return None if i < SLOW_STEPS else sum(r[MOVE] for r in ep["trace"][i - SLOW_STEPS:i]) / SLOW_STEPS


def matched(X, angle_deg=None, slow=False):
    """For every team stall in X (one policy's episodes, or several pooled): its reward from the stall on, and the episodes
    that were in the same 5 cm band of box distance (and, with angle_deg, within that many degrees of angle error) and are
    not team stalls, from their first step in the band."""
    rows = []
    others = [x for x in X if x["kind"] != "team stall"]
    for x in X:
        if x["kind"] != "team stall":
            continue
        d, a, o = before(x["ep"], x["s0"], x["stall"])
        band = int(d / BAND)
        M = []
        for y in others:
            for j in range(len(y["ep"]["trace"])):
                dj, aj, _ = before(y["ep"], y["s0"], j)
                if slow and not ((slow_before(y["ep"], j) or 1e9) <= SLOW_MM and (y["stall"] is None or j < y["stall"])):
                    continue
                if int(dj / BAND) == band and (angle_deg is None or abs(aj - a) <= angle_deg):
                    M.append((y, j))
                    break
        rows.append(dict(id=x["ep"]["id"], dist=d, angle=a, overlap=o, step=x["stall"], speed_before=slow_before(x["ep"], x["stall"]),
                         still_to_end=all(all(c[VX] < 0.02 for c in r[DUCKS]) for r in x["ep"]["trace"][-25:]),
                         own=togo(x["rew"], x["stall"]), own_disc=togo(x["rew"], x["stall"], GAMMA), n=len(M), match_ids=sorted(y["ep"]["id"] for y, j in M),
                         push=mean([togo(y["rew"], j) for y, j in M]), push_disc=mean([togo(y["rew"], j, GAMMA) for y, j in M]),
                         fall=mean([y["kind"] == "fall" for y, j in M]), success=mean([y["kind"] == "success" for y, j in M]),
                         other=mean([y["kind"] == "other" for y, j in M])))
    return rows


def decide(rows):
    R = [r for r in rows if r["n"] > 0]
    if not R:
        return None
    return dict(distinct_matched_episodes=len({(r.get("policy"), i) for r in R for i in r["match_ids"]}), stalls=len(rows), stalls_with_a_match=len(R), matches_per_stall=mean([r["n"] for r in R]),
                stall_disc=mean([r["own_disc"] for r in R]), push_disc=mean([r["push_disc"] for r in R]),
                stall_sum=mean([r["own"] for r in R]), push_sum=mean([r["push"] for r in R]),
                push_fall=mean([r["fall"] for r in R]), push_success=mean([r["success"] for r in R]), push_other=mean([r["other"] for r in R]),
                stopping_scores_higher=mean([r["own_disc"] for r in R]) > mean([r["push_disc"] for r in R]),
                stopping_scores_higher_summed=mean([r["own"] for r in R]) > mean([r["push"] for r in R]))


def f(v, nd=2, sign=False):
    return "n/a" if v is None else (("%+." if sign else "%.") + "%df" % nd) % v


def pct(v):
    return "n/a" if v is None else "%.0f%%" % (100 * v)


def report(a):
    os.chdir(ROOT)
    D = load()
    res = dict(reward=dict(w_pos=W_POS, w_yaw=W_YAW, w_overlap=W_OVER, time_total=TIME_TOTAL, limit=LIMIT, fall=FALL, box_fail=BOX_FAIL,
                           success=BONUS), gamma=GAMMA, band_m=BAND, policies={})
    L = ["# r1 results: reward by ending, and stopping against pushing on", "",
         "Made by `scripts/rl/r1_reward_stall.py report` from the g1 pod evaluations at 3 ducks (200 check starts per policy, "
         "14 cm deep box). Reward terms are rebuilt from each episode's per-step record; `check` compares them with the "
         "simulator's own terms (results/check.json).", ""]
    # 1. whole episodes
    L += ["## 1. Whole episodes: mean return by ending, term by term", ""]
    for label, name in POLICIES:
        X = D[label]
        L += [f"**{name}**", "", "| ending | episodes | mean steps | progress | angle | overlap | time penalty | fall penalty | box lost or tipped | success bonus | **mean return** |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        pr = {}
        for k in KINDS:
            G = [x for x in X if x["kind"] == k]
            tot = {t: mean([sum(s[t] for s in x["rew"]) for x in G]) for t in TERMS}
            ret = mean([togo(x["rew"], 0) for x in G])
            pr[k] = dict(n=len(G), steps=mean([len(x["rew"]) for x in G]), terms=tot, ret=ret,
                         reasons=sorted({x["ep"]["reason"] for x in G}))
            L.append(f"| {k} | {len(G)} | {f(pr[k]['steps'], 0)} | " + " | ".join(f(tot[t], 2, True) for t in TERMS) + f" | **{f(ret, 2, True)}** |")
        L.append("")
        res["policies"][label] = dict(name=name, by_ending=pr)
    # 2. where the box is at a stall
    L += ["## 2. Where the box is when a team stalls", "",
          "At the step the standing still begins. Quartiles: lower, median, upper.", "",
          "| policy | team stalls | still standing at the end | step the stall begins | distance to the target centre (cm) | share of the box in the target | angle error (degrees) | stalls with at least 50% in the target | with at least 80% | box speed over the 10 steps before (mm per step) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for label, name in POLICIES + [("pooled", "all five pooled")]:
        X = [x for lb, _ in POLICIES for x in D[lb]] if label == "pooled" else D[label]
        rows = matched(X) if label != "pooled" else [r for lb, _ in POLICIES for r in matched(D[lb])]
        q = lambda k, m=1.0: quart([m * r[k] for r in rows])
        sp = quart([r["speed_before"] for r in rows if r["speed_before"] is not None])
        w = dict(speed_before_mm_per_step=sp, n=len(rows), still_to_end=sum(r["still_to_end"] for r in rows), step=q("step"), dist_cm=q("dist", 100.0), overlap=q("overlap"),
                 angle=q("angle"), half_in=sum(r["overlap"] >= 0.5 for r in rows), most_in=sum(r["overlap"] >= 0.8 for r in rows))
        res.setdefault("where", {})[label] = w
        fq = lambda v, nd: "n/a" if v is None else ", ".join(f(z, nd) for z in v)
        L.append(f"| {name} | {w['n']} | {w['still_to_end']} | {fq(w['step'], 0)} | {fq(w['dist_cm'], 1)} | {fq(w['overlap'], 2)} | {fq(w['angle'], 1)} | {w['half_in']} | {w['most_in']} | {fq(w['speed_before_mm_per_step'], 1)} |")
    L.append("")
    # 3. the decision
    for title, ang, key in (("## 3. The decision: reward from the stall on, against matched episodes that kept pushing", None, "decision"),
                            ("## 4. The same with a tighter match (extra, not part of the rule): same 5 cm band and angle error within 10 degrees", 10.0, "decision_angle"),
                            ("## 6. A harder match, added after seeing sections 1 to 5 (extra, not part of the rule): same 5 cm band, and the box "
                             "nearly stopped (under 1 mm per step over the last 10 steps, where a box being pushed does about 7) in an episode that "
                             "did not go on to stall", None, "decision_slow")):
        L += [title, "",
              "| policy | team stalls (with a match) | matched episodes per stall | different episodes matched | of the matched: a duck fell | succeeded | other | stall, discounted | pushed on, discounted | stall, summed | pushed on, summed | stopping scores higher (discounted) |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        res[key] = {}
        for label, name in POLICIES + [("pooled", "all five pooled")]:
            sl = key == "decision_slow"
            rows = [dict(r, policy=lb) for lb, _ in POLICIES for r in matched(D[lb], ang, sl)] if label == "pooled" else matched(D[label], ang, sl)
            d = decide(rows)
            res[key][label] = d
            if d is None:
                L.append(f"| {name} | {len(rows)} (0) | | | | | | | | | | n/a |")
                continue
            L.append(f"| {name} | {d['stalls']} ({d['stalls_with_a_match']}) | {f(d['matches_per_stall'], 1)} | {d['distinct_matched_episodes']} | {pct(d['push_fall'])} | {pct(d['push_success'])} | {pct(d['push_other'])} | "
                     f"{f(d['stall_disc'], 2, True)} | {f(d['push_disc'], 2, True)} | {f(d['stall_sum'], 2, True)} | {f(d['push_sum'], 2, True)} | {'yes' if d['stopping_scores_higher'] else 'no'} |")
        L.append("")
        if key == "decision":
            own = [res[key][lb] for lb, _ in POLICIES]
            n_yes = sum(bool(d and d["stopping_scores_higher"]) for d in own)
            pooled = res[key]["pooled"]
            ok = bool(pooled and pooled["stopping_scores_higher"]) and n_yes >= 4
            res["verdict"] = dict(supported=ok, pooled=bool(pooled and pooled["stopping_scores_higher"]), policies_yes=n_yes)
            L += [f"**By the rule: \"the reward favours stopping\" is {'SUPPORTED' if ok else 'NOT SUPPORTED'}** "
                  f"(pooled: {'yes' if res['verdict']['pooled'] else 'no'}; policies on their own: {n_yes} of 5 yes; the rule needs pooled and at least 4).", ""]
    # 5. by distance band, pooled
    L += ["## 5. By distance band, all five policies pooled", "",
          "Every team stall by the band its box was in when the stall began, with the matched episodes of its own policy.", "",
          "| box distance to the target centre | team stalls | of the matched that kept pushing: a duck fell | succeeded | stall, discounted | pushed on, discounted | stall, summed | pushed on, summed |",
          "|---|---|---|---|---|---|---|---|"]
    allrows = [r for lb, _ in POLICIES for r in matched(D[lb]) if r["n"] > 0]
    res["by_band"] = {}
    for b in sorted({int(r["dist"] / BAND) for r in allrows}):
        R = [r for r in allrows if int(r["dist"] / BAND) == b]
        g = dict(n=len(R), fall=mean([r["fall"] for r in R]), success=mean([r["success"] for r in R]), stall_disc=mean([r["own_disc"] for r in R]),
                 push_disc=mean([r["push_disc"] for r in R]), stall_sum=mean([r["own"] for r in R]), push_sum=mean([r["push"] for r in R]))
        res["by_band"]["%d to %d cm" % (5 * b, 5 * b + 5)] = g
        L.append(f"| {5 * b} to {5 * b + 5} cm | {g['n']} | {pct(g['fall'])} | {pct(g['success'])} | {f(g['stall_disc'], 2, True)} | {f(g['push_disc'], 2, True)} | {f(g['stall_sum'], 2, True)} | {f(g['push_sum'], 2, True)} |")
    L.append("")
    # 7. the order of events in a team stall (added after the verifier's pass)
    L += ["## 7. The order of events in a team stall (added after an independent check of sections 1 to 6)", "",
          "For each team stall: the step at which the first duck stops for good (its commanded forward speed stays below 0.02 to "
          "the end), how fast the box was moving over the 10 steps before that, and how long until the whole team stands still. "
          "For scale: box speed over all steps of successful episodes. Quartiles: lower, median, upper.", "",
          "| policy | team stalls | box speed before the first duck stops (mm per step) | stalls where it was under 1 mm | steps from the first duck stopping to the team stall | box speed in successes (mm per step) |",
          "|---|---|---|---|---|---|"]
    res["order"] = {}
    for label, name in POLICIES + [("pooled", "all five pooled")]:
        X = [x for lb, _ in POLICIES for x in D[lb]] if label == "pooled" else D[label]
        sp, gap = [], []
        for x in X:
            if x["kind"] != "team stall":
                continue
            tr = x["ep"]["trace"]
            n = len(tr[0][DUCKS])
            quit_ = min(max([i for i, r in enumerate(tr) if r[DUCKS][j][VX] >= 0.02], default=-1) + 1 for j in range(n))
            gap.append(x["stall"] - quit_)
            v = slow_before(x["ep"], quit_)
            if v is not None:
                sp.append(v)
        succ = [r[MOVE] for x in X if x["kind"] == "success" for r in x["ep"]["trace"]]
        o = dict(stalls=len(gap), speed_before_first_stop=quart(sp), under_1mm=sum(v < 1.0 for v in sp), with_speed=len(sp),
                 steps_first_stop_to_stall=quart(gap), speed_in_successes=quart(succ))
        res["order"][label] = o
        fq = lambda v, nd: "n/a" if v is None else ", ".join(f(z, nd) for z in v)
        L.append(f"| {name} | {o['stalls']} | {fq(o['speed_before_first_stop'], 1)} | {o['under_1mm']} of {o['with_speed']} | {fq(o['steps_first_stop_to_stall'], 0)} | {fq(o['speed_in_successes'], 1)} |")
    L.append("")
    os.makedirs(rp(f"{E}/results"), exist_ok=True)
    json.dump(res, open(rp(f"{E}/results/reward.json"), "w"), indent=1)
    json.dump({lb: matched(D[lb]) for lb, _ in POLICIES}, open(rp(f"{E}/results/stalls.json"), "w"))
    open(rp(f"{E}/results/reward.md"), "w").write("\n".join(L) + "\n")
    figure(res)
    print("\n".join(L))


def figure(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(rp(f"{E}/figures"), exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(14, 4.8))
    ink, grid = "#1f2937", "#e5e7eb"
    cols = {"team stall": "#6b7280", "fall": "#d9622b", "success": "#2a78d6"}
    names = [n for _, n in POLICIES]
    w = 0.26
    for i, k in enumerate(("team stall", "fall", "success")):
        v = [res["policies"][lb]["by_ending"][k]["ret"] or 0.0 for lb, _ in POLICIES]
        bars = ax[0].bar([x + (i - 1) * w for x in range(len(names))], v, w - 0.02, color=cols[k], label=k)
        for b, y in zip(bars, v):
            ax[0].text(b.get_x() + b.get_width() / 2, y + (0.4 if y >= 0 else -1.2), "%+.1f" % y, ha="center", fontsize=8, color=ink)
    ax[0].axhline(0, color=ink, lw=0.8)
    ax[0].set_xticks(range(len(names)), names)
    ax[0].set_ylabel("mean return of the whole episode")
    ax[0].set_title("Mean return by how the episode ended (3 ducks, 200 check starts each)", fontsize=10)
    ax[0].legend(frameon=False, fontsize=9, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.07))
    d = res["decision"]
    labs = names + ["all pooled"]
    keys = [lb for lb, _ in POLICIES] + ["pooled"]
    for i, (kk, c, lab) in enumerate((("stall_disc", "#6b7280", "team stall: reward from the stall on"), ("push_disc", "#2a78d6", "matched episodes that kept pushing"))):
        v = [(d[k] or {}).get(kk) or 0.0 for k in keys]
        bars = ax[1].bar([x + (i - 0.5) * 0.38 for x in range(len(labs))], v, 0.36, color=c, label=lab)
        for b, y in zip(bars, v):
            ax[1].text(b.get_x() + b.get_width() / 2, y + (0.15 if y >= 0 else -0.45), "%+.2f" % y, ha="center", fontsize=8, color=ink)
    ax[1].axhline(0, color=ink, lw=0.8)
    ax[1].set_xticks(range(len(labs)), labs)
    ax[1].set_ylabel("mean reward from there on, discounted at 0.99 per step")
    ax[1].set_title("Stopping against pushing on from the same 5 cm distance band", fontsize=10)
    ax[1].legend(frameon=False, fontsize=9)
    for x in ax:
        x.grid(axis="y", color=grid)
        x.set_axisbelow(True)
        for s in ("top", "right"):
            x.spines[s].set_visible(False)
    fig.suptitle("r1: what the reward paid, from existing episodes (analysis only, check set)", fontsize=11, color=ink)
    fig.tight_layout()
    fig.savefig(rp(f"{E}/figures/r1_reward.png"), dpi=110)


def check(a):
    """Replay a few 3-duck starts on this machine with n1 seed 1 and compare the rebuilt terms with the simulator's own."""
    os.chdir(ROOT)
    import l1_falls as Lf
    import run_g1_neighbours as G
    from stable_baselines3 import PPO
    from copush.decentral import decentral_action
    from copush.env import CoPushEnv
    import torch
    torch.set_num_threads(1)
    env = CoPushEnv(G.eval_cfg(3, False), split="eval")
    rc = env.rcfg
    cfgd = dict(w_pos=rc["w_pos"], w_yaw=rc["w_yaw"], w_overlap=rc["w_overlap"], time_total=rc.get("time_penalty_total"), limit=env.max_steps,
                fall=rc["fall_penalty"], box_fail=rc["box_fail_penalty"], success=rc["success_bonus"], fall_mode=rc["fall_mode"],
                cooperation_mode=rc["cooperation_mode"], contact_penalty=rc.get("contact_penalty", 0.0), both_held_penalty=rc.get("both_held_penalty", 0.0))
    assert (cfgd["w_pos"], cfgd["w_yaw"], cfgd["w_overlap"], cfgd["time_total"], cfgd["limit"], cfgd["fall"], cfgd["box_fail"], cfgd["success"]) == \
        (W_POS, W_YAW, W_OVER, TIME_TOTAL, LIMIT, FALL, BOX_FAIL, BONUS), cfgd
    assert cfgd["fall_mode"] == "terminate" and cfgd["cooperation_mode"] == "none" and not cfgd["contact_penalty"] and not cfgd["both_held_penalty"], cfgd
    model = PPO.load(rp(G.N1), device="cpu")
    act = lambda obs: decentral_action(model, env.state, False)
    doc = json.load(open(rp(SET)))
    name = dict(pos="progress", yaw="angle", overlap="overlap", time="time", fall="fall", box_fail="box_fail", success="success")
    rows, worst = [], 0.0
    for k in a.starts:
        ep = Lf.trace_episode(env, act, doc, k)
        sim = dict(env.stats["terms"])
        mine = step_rewards(ep, start_state(doc["starts"][k], doc))
        tot = {t: sum(s[t] for s in mine) for t in TERMS}
        diff = {name[t]: tot[name[t]] - sim[t] for t in name}
        extra = {t: sim[t] for t in sim if t not in name and abs(sim[t]) > 1e-12}
        worst = max(worst, max(abs(v) for v in diff.values()), abs(sum(tot.values()) - env.ret))
        rows.append(dict(start=ep["id"], reason=ep["reason"], steps=ep["steps"], simulator_return=env.ret, rebuilt_return=sum(tot.values()),
                         difference_by_term=diff, simulator_terms_not_rebuilt=extra))
        print("start %d: %s at step %d, simulator return %+.4f, rebuilt %+.4f, largest term difference %.4f" % (
            ep["id"], ep["reason"], ep["steps"], env.ret, sum(tot.values()), max(abs(v) for v in diff.values())), flush=True)
    os.makedirs(rp(f"{E}/results"), exist_ok=True)
    json.dump(dict(machine=" ".join(os.uname()[i] for i in (0, 2, 4)), policy=G.N1, reward=cfgd, episodes=rows, largest_difference=worst,
                   note="differences come from the rounding of the stored record (distance to 0.1 mm, overlap to 0.001, angle as stored)"),
              open(rp(f"{E}/results/check.json"), "w"), indent=1)
    print("largest difference %.4f" % worst)
    assert worst < 0.05, worst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "report"])
    ap.add_argument("--starts", type=int, nargs="*", default=[0, 6, 28, 59, 144, 199])
    a = ap.parse_args()
    dict(check=check, report=report)[a.cmd](a)


if __name__ == "__main__":
    main()
