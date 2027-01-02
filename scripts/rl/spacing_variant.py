"""The spacing test's box at N = 3 (variant W: ducks 30 cm apart on a 0.68 m long, 14 cm deep box): its model check,
check set, speed and turn rate, and step limit, by the existing box-variant tooling (scripts/rl/box_variants.py).

This only points that tooling at variant W, with variant A beside it as the comparison on the same machine, and at this
test's own output files. The commands and options are box_variants.py's:

    scripts/rl.sh scripts/rl/spacing_variant.py model --variants w
    scripts/rl.sh scripts/rl/spacing_variant.py sets --variants w --workers 2
    scripts/rl.sh scripts/rl/spacing_variant.py size --variants a w --workers 2 --tag mac
    scripts/rl.sh scripts/rl/spacing_variant.py writelimit --variants w
"""
import sys

import box_variants as V

RESULTS = f"{V.S.E}/decentralized/s1-spacing/results"
V.VARIANTS = ("a", "w")
V.NEW = ("w",)
V.CONFIG["w"] = f"{V.S.E}/configs/variants/n3-w.yaml"
V.CHECK_SET["w"] = "experiments/test_sets/variants/stage3_n3w_checks.json"
V.WHAT["w"] = "14 cm deep, ducks 30 cm apart, 0.68 m long"
V.DEFAULT_OUT = f"{RESULTS}/sizing.json"
V.SETS_OUT = f"{RESULTS}/sets.json"

if __name__ == "__main__":
    sys.exit(V.main())
