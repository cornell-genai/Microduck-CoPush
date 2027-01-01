"""Extra check: after the -15 crossing, how long after the clockwise drive goes off does the box stop turning clockwise?"""
import sys
sys.argv = sys.argv[:1]
import json
import importlib.util, io, contextlib
spec = importlib.util.spec_from_file_location("ol", __file__.replace("z1_overshoot_lag_post.py", "z1_overshoot_lag.py"))
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    ol = importlib.util.module_from_spec(spec); spec.loader.exec_module(ol)
rows = []
for key, f in ol.FILES.items():
    for e in json.load(open(ol.D + f))["episodes"]:
        r = ol.analyse(e, key); r["_err"] = [x["yaw_error_deg"] for x in e["push_log"]]; rows.append(r)
ov = [r for r in rows if r["overshoot"] is not None]
for name, g in (("overshoot all", ov), ("overshoot fail", [r for r in ov if not r["success"]]), ("overshoot success", [r for r in ov if r["success"]])):
    d, rot, rot_cross = [], [], []
    for r in g:
        im = r["im"]; off = im + r["cross_to_driveoff_steps"]; z = im + r["cross_to_ratezero_steps"]
        d.append(z - off); rot.append(r["_err"][off] - r["_err"][z] if z >= off else 0.0)
        rot_cross.append(r["_err"][im] - r["_err"][off])
    print(name)
    print("  steps from first drive-off after the crossing to first 1 s rate >= 0 (negative = rate reached 0 first):", ol.mq(d, 0))
    print("  clockwise rotation in that interval (deg, 0 when rate reached 0 first):", ol.mq(rot))
    print("  clockwise rotation from the crossing to that drive-off, drive on throughout (deg):", ol.mq(rot_cross))
