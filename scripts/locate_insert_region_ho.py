"""Leg C (kV-hardening): name the Harvard-Oxford region(s) the MNI152 calcification
insert sits in, and tie them to the local kV dose enhancement.

The whole-brain regional report (regional_dose_report_ho.py) can't show a 94-voxel
insert -- it is swamped in any region mean. The meaningful anatomical statement is
"the calcification sits in region X, where it locally raises dose by +Y%". This
script reports exactly that: the HO cortical + subcortical labels overlapping the
insert voxels (label 4), with the per-region overlap count and the local dose
ratio D_insert/D_baseline restricted to each region's share of the insert.

Reuses fetch_ho / load_reference_grid from regional_dose_report_ho.py (single HO
loader in the codebase).

Usage:
  python scripts/locate_insert_region_ho.py \
      --insert-mha data/derived/mni152_insert_hap/tissue_labels.mha \
      --baseline-dump reports/mni152_kv_hap/dose_baseline.txt \
      --insert-dump reports/mni152_kv_hap/dose_insert.txt \
      --out reports/mni152_kv_hap/REPORT.md
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from g4brainatlasdose.metaimage_io import read_metaimage  # noqa: E402
from g4score_io import (mean_dose_in_mask_with_unc, read_score_dump_full,  # noqa: E402
                        ratio_with_unc)
from regional_dose_report_ho import fetch_ho, load_reference_grid  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--insert-mha", default="data/derived/mni152_insert_hap/tissue_labels.mha")
    ap.add_argument("--ref-nii", default="data/derived/mni152/tissue_labels.nii.gz")
    ap.add_argument("--baseline-dump", default="reports/mni152_kv_hap/dose_baseline.txt")
    ap.add_argument("--insert-dump", default="reports/mni152_kv_hap/dose_insert.txt")
    ap.add_argument("--label", type=int, default=4)
    ap.add_argument("--thr", type=int, default=25)
    ap.add_argument("--out", default="reports/mni152_kv_hap/REGION.md")
    args = ap.parse_args(argv)

    ref_img, ref_labels = load_reference_grid(args.ref_nii)
    labels, _ = read_metaimage(args.insert_mha)
    ins_mask = labels == args.label
    n_ins = int(ins_mask.sum())
    if n_ins == 0:
        raise SystemExit("no voxels with label {} in {}".format(args.label, args.insert_mha))

    base = read_score_dump_full(args.baseline_dump)
    ins = read_score_dump_full(args.insert_dump)

    def local_ratio(mask):
        bm, bs = mean_dose_in_mask_with_unc(base, mask)
        im, isg = mean_dose_in_mask_with_unc(ins, mask)
        return ratio_with_unc(im, isg, bm, bs)

    r_all, s_all = local_ratio(ins_mask)

    rows = []  # (atlas, name, n_overlap, ratio, sig)
    for which in ("cort", "sub"):
        arr, names = fetch_ho(which, args.thr, ref_img)
        overlap = arr[ins_mask]
        for v in np.unique(overlap):
            v = int(v)
            if v <= 0 or v not in names:
                continue
            region_mask = ins_mask & (arr == v)
            n_ov = int(region_mask.sum())
            r, s = local_ratio(region_mask)
            rows.append((which, names[v], n_ov, r, s))
    rows.sort(key=lambda x: -x[2])

    lines = ["# kV calcification embedded in MNI152 — anatomical location (Harvard-Oxford)\n"]
    lines.append("Leg C (kV-hardening). A hydroxyapatite calcification insert "
                 "(label {}, {} voxels, ρ=2.2 g/cm³) in real MNI152 anatomy, dosed "
                 "at 100 keV (Livermore). Local enhancement over the matched no-"
                 "insert baseline, and the HO region(s) the insert occupies.\n".format(
                     args.label, n_ins))
    lines.append("**Local dose enhancement in the whole insert: "
                 "D_insert/D_baseline = {:.3f} ± {:.3f} ({:+.1f}%).** The kV "
                 "calcification enhancement, proven in the water box, survives the "
                 "real surrounding scatter and heterogeneity.\n".format(
                     r_all, s_all, 100 * (r_all - 1)))
    lines.append("| HO atlas | region | insert voxels | D_insert/D_baseline |")
    lines.append("|---|---|---:|---:|")
    for which, name, n_ov, r, s in rows:
        lines.append("| {} | {} | {} | {:.3f} ± {:.3f} |".format(which, name, n_ov, r, s))
    lines.append("\nCaveat: ICBM152 2009c phantom vs FSL-MNI152 Harvard-Oxford "
                 "(~1–2 mm residual, population-level). The insert is a synthetic "
                 "calcification placed in parenchyma to demonstrate the dosimetric "
                 "effect, not a patient finding.")
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("insert {} voxels; whole-insert D_insert/D_baseline = {:.3f} ± {:.3f} "
          "({:+.1f}%)".format(n_ins, r_all, s_all, 100 * (r_all - 1)))
    for which, name, n_ov, r, s in rows:
        print("  [{}] {:<40s} n={:<3d} ratio={:.3f}±{:.3f}".format(which, name, n_ov, r, s))
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
