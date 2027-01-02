"""The box-ends test's box at N = 3 (variant E: ducks 20 cm apart on a 0.68 m long, 14 cm deep box): its model check,
check set, speed and turn rate, and step limit, by the existing box-variant tooling (scripts/rl/box_variants.py).

This only points that tooling at variant E, and at this
test's own output files. The commands and options are box_variants.py's:

    scripts/rl.sh scripts/rl/ends_variant.py model --variants e
    scripts/rl.sh scripts/rl/ends_variant.py sets --variants e --workers 2
    scripts/rl.sh scripts/rl/ends_variant.py size --variants e --workers 2 --tag mac
"""
import sys

import box_variants as V

RESULTS = f"{V.S.E}/decentralized/s2-box-ends/results"
V.VARIANTS = ("a", "e")
V.NEW = ("e",)
V.CONFIG["e"] = f"{V.S.E}/configs/variants/n3-e.yaml"
V.CHECK_SET["e"] = "experiments/test_sets/variants/stage3_n3e_checks.json"
V.WHAT["e"] = "14 cm deep, 0.68 m long, ducks 20 cm apart"
V.DEFAULT_OUT = f"{RESULTS}/sizing.json"
V.SETS_OUT = f"{RESULTS}/sets.json"

if __name__ == "__main__":
    sys.exit(V.main())
