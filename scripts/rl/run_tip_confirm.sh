#!/bin/sh
# Pod job for TIPPING part 2 (2027-01-01): Step 1 (is tipping the main failure at N = 3?) then Step 2 (box shapes A, B, C
# with the scripted controller). One run at a time. Each tip_eval run caches its batches, so a rerun skips finished work.
#   scripts/rl/run_tip_confirm.sh [WORKERS=14]
set -eu
W="${1:-14}"
R=runs/stage3-scaling/tip-eval
C=experiments/stage3-scaling/configs
T=experiments/test_sets
run() {   # run NAME CONFIG SET CONTROLLER [extra flags]
  name="$1"; cfg="$2"; set_="$3"; ctl="$4"; shift 4
  scripts/rl.sh scripts/rl/tip_eval.py run --config "$cfg" --set "$set_" --controller "$ctl" --out "$R/$name" --workers "$W" "$@"
}
echo "STEP 1 $(date -u +%H:%M:%S)"
run n2_policy            $C/n2.yaml $T/stage3_n2_checks.json policy
run n3_policy            $C/n3.yaml $T/stage3_n3_checks.json policy
run n2_scripted_toward   $C/n2.yaml $T/stage3_n2_checks.json scripted_toward
run n2_scripted_toward_365 $C/n2.yaml $T/stage3_n2_checks.json scripted_toward --max-steps 365
run n3_scripted_toward   $C/n3.yaml $T/stage3_n3_checks.json scripted_toward
python3 scripts/rl/tip_eval.py report --runs $R/n2_policy $R/n3_policy $R/n2_scripted_toward $R/n2_scripted_toward_365 $R/n3_scripted_toward \
  --pair $R/n3_policy $R/n3_scripted_toward --pair $R/n2_policy $R/n2_scripted_toward --out $R/step1_report.md --json $R/step1_report.json
scripts/rl.sh scripts/rl/tip_eval.py gifs --runs $R/n3_policy --rule first_tipped --count 4 --out $R/gifs_n3_policy
scripts/rl.sh scripts/rl/tip_eval.py gifs --runs $R/n2_policy --rule first_tipped --count 2 --out $R/gifs_n2_policy || \
  scripts/rl.sh scripts/rl/tip_eval.py gifs --runs $R/n2_policy --rule first_any --count 2 --out $R/gifs_n2_policy
echo "STEP 1 DONE $(date -u +%H:%M:%S)"
echo "STEP 2 $(date -u +%H:%M:%S)"
scripts/rl.sh scripts/rl/box_variants.py size --workers "$W" --tag pod
run n3_scripted_cart     $C/n3.yaml $T/stage3_n3_checks.json scripted_cart
for v in a b c; do
  for ctl in scripted_toward scripted_cart policy; do
    run "n3${v}_${ctl}" $C/variants/n3-$v.yaml $T/variants/stage3_n3${v}_checks.json "$ctl" --max-steps 365
  done
done
scripts/rl.sh scripts/rl/tip_eval.py physics --config $C/n2.yaml --config $C/n3.yaml --config $C/variants/n3-a.yaml --config $C/variants/n3-b.yaml \
  --config $C/variants/n3-c.yaml --measured $R/step1_report.json --out $R/physics.md --json $R/physics.json
echo "STEP 2 DONE $(date -u +%H:%M:%S)"
