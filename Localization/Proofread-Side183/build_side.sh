#!/usr/bin/env bash
set -euo pipefail
prior=side$1
next=side$2
n=$2
python apply.py > applylog.txt
cat applylog.txt
python qa.py
cp candidate.par layout-base.par
python layout_audit.py > layout.log
PYTHONPATH=b python color_repair.py
PYTHONPATH=b python color_anchor_audit.py candidate.par
PYTHONPATH=b python layout_verify.py candidate.par
python qa.py
PYTHONPATH=b python pixel_width_audit.py candidate.par pixel-width-report.json
python package_side.py "$prior" "$next"
cp "$prior.par" fixture/data/wdr_par_en/wdr.par
python "$next/switch.py" install --game "$PWD/fixture" --work "$PWD/testbackup-$next"
python "$next/switch.py" test --game "$PWD/fixture" --work "$PWD/testbackup-$next"
python "$next/switch.py" restore --game "$PWD/fixture" --work "$PWD/testbackup-$next"
cmp "$prior.par" fixture/data/wdr_par_en/wdr.par
(cd "$next"; zip -q -9 "../Yakuza3_Yui_Proofread_Side${n}_R1.zip" *)
zip -q -9 "Yakuza3_Yui_Proofread_Checkpoint_Side${n}.zip" reconstruct.py extract.py rows.jsonl scene-index.tsv apply.py qa.py package_next.py package_side.py build_side.sh edits.tsv edits-ch01.tsv reviewed-scenes.json reviewed-ch*.json reviewed-layout.json reviewed-side*.json apply-results.json qa-report.json timing-reference.json flow-reference.json layout_audit.py layout_audit_chars.py layout_audit_pixel.py layout_model.py layout_verify.py layout-review.json pixel_width_audit.py pixel-width-report.json color_anchor_audit.py color_repair.py color-repair-report.json color-anchor-report.json gap_audit.py dense_layout_model.py generate_remaining.py *-groups.json subs/apply.py subs/package.py subs/edits.tsv subs/edits-ch01.tsv subs/edits-through-ch*.tsv subs/edits-through-all.tsv subs/review-ch01.json subs/review-report.json "$next/switch.py" "$next/Install-Yui-Yakuza3-Proofread-Side${n}.ps1"
sha256sum Yakuza3_Yui_Proofread*Side${n}*.zip
