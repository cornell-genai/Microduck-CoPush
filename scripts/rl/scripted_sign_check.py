"""Sign check for the scripted push baseline (copush/scripted_push.py): which turn sign rotates the box toward the
needed direction? A mechanics check of the sign only: 6 starts per team size, 25 env steps (5 s), no success rate.

    MEMGUARD=off scripts/rl.sh scripts/rl/scripted_sign_check.py > runs/scripted_sign_check.log 2>&1

The first 6 starts of the check set at N = 2 and N = 3, ducks exactly on their spots (clean start noise), three
variants: steer "cart" (the ducks turn opposite to the rotation the box needs), steer "toward" (the ducks turn the way
the box has to turn) and no turn command (full forward speed only). Measured at env steps 10 and 25: the box's
rotation since the start, counted positive when it is in the direction of the turn needed at the start (degrees), and
the change in the size of the turn needed. One simulator per N, in this process, reused for every episode. Writes
experiments/stage3-scaling/scripted-baseline/results/sign_check.json and sign_check.md.
"""
from __future__ import annotations

import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

import scaling_setup as S  # noqa: E402
from copush.scripted_push import action_for, params, turn_needed_now  # noqa: E402
from copush.state import wrap_angle  # noqa: E402
from run_z1_zeroshot import sha256  # noqa: E402

RES = "experiments/stage3-scaling/scripted-baseline/results"
NS, STARTS, STEPS, AT = (2, 3), 6, 25, (10, 25)
VARIANTS = ("cart", "toward", "no turn")
HEADER = ("What this measures: the box's rotation in the first 5 s of a push under the scripted push baseline with each turn "
          "sign, counted positive when the box rotates in the direction of the turn needed at the start. It covers the first "
          f"{STARTS} starts of the check set at N = 2 and N = 3, with the ducks exactly on their spots (clean start noise), for "
          f"{STEPS} env steps. It is a mechanics check of the sign only: {STARTS} starts per team size say nothing about "
          "performance, and no success rate was looked at to choose the sign. \"cart\" (the ducks turn opposite to the rotation "
          "the box needs) is the primary variant of the baseline; \"toward\" (the ducks turn the way the box has to turn) is the "
          "other variant; \"no turn\" is full forward speed with no turn command, for reference.")


def act_of(variant: str, n: int):
    """turn needed now (degrees) -> the action of n ducks, for "cart", "toward" or "no turn"."""
    if variant == "no turn":
        return lambda e: action_for(0.0, n)
    return lambda e: action_for(e, n, variant)


def rotation_toward_deg(box_yaw: float, box_yaw0: float, turn_needed0_deg: float) -> float:
    """The box's rotation since the start (yaws in radians), in degrees, positive when it is in the direction of the
    turn needed at the start (turn needed is clockwise positive; a clockwise rotation is a decreasing yaw)."""
    clockwise = -math.degrees(wrap_angle(box_yaw - box_yaw0))
    return clockwise * math.copysign(1.0, turn_needed0_deg)


def main() -> int:
    from copush.env import CoPushEnv
    out = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "what": HEADER, "set": "checks", "noise": "clean", "starts": STARTS,
           "steps": STEPS, "measured_at_steps": list(AT), "variants": list(VARIANTS),
           "controller": {v: params(v) for v in ("cart", "toward")}, "machine": S.machine(), "set_files": {}, "n": {}}
    for n in NS:
        path = S.SETS["checks"].format(n=n)
        doc = S.read_json(path)
        out["set_files"][str(n)] = {"file": path, "sha256": sha256(path)}
        env = CoPushEnv(S.n_cfg(n, noise=S.CLEAN_NOISE), split="eval")
        out["n"][str(n)] = {}
        for variant in VARIANTS:
            act, rows = act_of(variant, n), []
            for s in doc["starts"][:STARTS]:
                env.reset(seed=doc["episode_seed0"] + s["id"], options={"box": s})
                tn0, yaw0 = turn_needed_now(env.state), env.state["box"]["yaw"]
                row = {"id": s["id"], "turn_needed_start_deg": round(tn0, 2), "at": {}, "ended_at_step": None}
                for k in range(1, STEPS + 1):
                    _, _, te, tr, _ = env.step(act(turn_needed_now(env.state)))
                    if k in AT:
                        row["at"][str(k)] = {"rotation_toward_deg": round(rotation_toward_deg(env.state["box"]["yaw"], yaw0, tn0), 2),
                                             "change_in_size_of_turn_needed_deg": round(abs(turn_needed_now(env.state)) - abs(tn0), 2)}
                    if te or tr:
                        row["ended_at_step"] = k
                        break
                rows.append(row)
            summ = {}
            for k in AT:
                v = [r["at"][str(k)]["rotation_toward_deg"] for r in rows if str(k) in r["at"]]
                summ[str(k)] = {"starts": len(v), "mean_rotation_toward_deg": round(sum(v) / len(v), 2) if v else None,
                                "starts_rotating_toward": sum(x > 0 for x in v)}
            out["n"][str(n)][variant] = {"summary": summ, "starts": rows}
            print(f"N={n} {variant}: " + "; ".join(f"step {k}: mean {summ[str(k)]['mean_rotation_toward_deg']:+.1f} deg, toward on "
                                                    f"{summ[str(k)]['starts_rotating_toward']} of {summ[str(k)]['starts']}" for k in AT), flush=True)
        env.close()
    S.write_json(f"{RES}/sign_check.json", out)
    L = ["# Scripted push baseline: sign check", "", HEADER, "",
         f"Made by `scripts/rl/scripted_sign_check.py` on {out['created']}. Rotation toward: the box's rotation since the start, "
         "positive in the direction of the turn needed at the start, mean over the starts; in brackets, how many starts rotate toward.", "",
         "| N | variant | step 10 (2 s) | step 25 (5 s) |", "|---|---|---|---|"]
    for n in NS:
        for variant in VARIANTS:
            sm = out["n"][str(n)][variant]["summary"]
            L.append(f"| {n} | {variant} | " + " | ".join(f"{sm[str(k)]['mean_rotation_toward_deg']:+.1f} deg ({sm[str(k)]['starts_rotating_toward']} of "
                                                           f"{sm[str(k)]['starts']})" for k in AT) + " |")
    L += ["", "## Per start", "", "| N | variant | start id | turn needed at the start | rotation toward at step 10 | at step 25 | "
          "change in the size of the turn needed at step 10 | at step 25 |", "|---|---|---|---|---|---|---|---|"]
    for n in NS:
        for variant in VARIANTS:
            for r in out["n"][str(n)][variant]["starts"]:
                g = lambda k, f: f"{r['at'][str(k)][f]:+.1f}" if str(k) in r["at"] else f"ended at step {r['ended_at_step']}"   # noqa: E731
                L.append(f"| {n} | {variant} | {r['id']} | {r['turn_needed_start_deg']:+.1f} | {g(10, 'rotation_toward_deg')} | "
                         f"{g(25, 'rotation_toward_deg')} | {g(10, 'change_in_size_of_turn_needed_deg')} | "
                         f"{g(25, 'change_in_size_of_turn_needed_deg')} |")
    with open(S.rp(f"{RES}/sign_check.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print(f"wrote {RES}/sign_check.json and sign_check.md", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
