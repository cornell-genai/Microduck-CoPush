"""The shared look of the Stage 3 figures: the colours of scripts/viz/z1_zeroshot.py, plus the ones f1 needs.

Colours were checked for colour-blind readers (deutan, protan, tritan) with a palette validator on a white background:
  - blue against orange (fine-tune against specialist, cooperative against task success): passes.
  - the three blues of the fine-tune budgets: one hue, light to dark (an ordered ramp): passes.
  - purple, green, orange (the aim categories): passes, every pair.
  - amber against orange (two kinds of timeout, as in z1's figure) is too close on its own, so the amber one is also
    hatched wherever the two touch.
  - blue, orange, green (one colour per seed, SEEDS): passes, every pair; at most three seeds get their own colour.
    Orange and green are light against white (contrast under 3:1), so a seed is always also told apart by its marker
    and named in the legend.
Grey is kept for context (the starting policy, "no approach", "other").
"""
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
COOP, TASK = "#257de0", "#f47230"                               # cooperative success, task success (as z1)
COOP_LIGHT = "#9cc4f2"                                          # task success with a duck under 1/(2N) (as z1)
ENDS = {"timeout, angle off": "#f47230", "timeout, angle fine": "#f2a600", "fall": "#6a4ce2", "other": "#9a9a9a"}   # as z1
HATCH = {"timeout, angle fine": "////"}                         # amber is close to orange: hatched as well
POS = ["#0b3d91", "#257de0", "#6aa9ee", "#a8cdf5", "#d6e7fb"]  # position along the box: outer end (dark) to inner end (light), as z1
START, SPECIALIST = "#8a8a8a", "#f47230"                        # the starting policy (context), the specialist
FINETUNE = ["#7fb2ee", "#257de0", "#0b3d91"]                    # fine-tune budgets, smallest (light) to largest (dark)
AIM = {"short": "#6a4ce2", "reached": "#00b894", "overshoot": "#f47230", "no approach": "#c9c9c9"}
HEAD = "#257de0"                                                # box heading against the target's heading (as overshoot_label.py)
DRY = "#b3261e"
SEED_MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*", "h"]    # one marker per seed, in the plan's seed order
SEEDS = ["#257de0", "#f47230", "#00b894"]                       # one colour per seed when the seeds are the series, in the plan's seed order


def setup() -> None:
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
                         "figure.dpi": 130, "savefig.bbox": "tight", "legend.frameon": False, "axes.titlesize": 10, "axes.titlecolor": INK,
                         "hatch.linewidth": 0.6, "hatch.color": "#ffffff"})


def finetune_ramp(k: int) -> list:
    """k blues, light to dark: the checked three when k is 3 or fewer, else evenly spaced between the same two ends."""
    if k <= 1:
        return [FINETUNE[1]][:k]
    if k == 2:
        return [FINETUNE[0], FINETUNE[2]]
    if k == 3:
        return list(FINETUNE)
    lo, hi = [int(FINETUNE[0][i:i + 2], 16) for i in (1, 3, 5)], [int(FINETUNE[2][i:i + 2], 16) for i in (1, 3, 5)]
    return ["#%02x%02x%02x" % tuple(round(a + (b - a) * j / (k - 1)) for a, b in zip(lo, hi)) for j in range(k)]


def wilson(k: int, n: int) -> tuple:
    """95% Wilson interval for k of n (the one the result tables use, copush.cooperation.wilson); (nan, nan) for n = 0."""
    from copush.cooperation import wilson as w
    return w(k, n)


def nan_to(v, d=0.0):
    return d if v is None or (isinstance(v, float) and math.isnan(v)) else v


def err(y: float, lo, hi) -> list:
    """Error-bar lengths [[down], [up]] for one value and its interval ends (same unit); none for a missing interval."""
    if lo is None or hi is None or lo != lo or hi != hi:
        return [[0.0], [0.0]]
    return [[max(0.0, y - lo)], [max(0.0, hi - y)]]


DRY_STAMP = "DRY RUN\nthe numbers mean nothing"


def save(fig, path: str, stamp: str = None) -> str:
    """Write the figure. `stamp` (for example DRY_STAMP) is written across it, so a picture of a dry run or of invented
    test data cannot be taken for a result."""
    if stamp:
        fig.text(0.5, 0.5, stamp, ha="center", va="center", color=DRY, alpha=0.16, fontsize=34, fontweight="bold", rotation=18,
                 linespacing=1.1, zorder=50)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    print("%s: %.0f KB" % (path, os.path.getsize(path) / 1024))
    return path
