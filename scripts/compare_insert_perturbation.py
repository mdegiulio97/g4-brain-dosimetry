"""Passo 1 (Strada A): quantify the dose perturbation of a heterogeneity insert
placed inside the REAL MNI152 anatomy.

Compares a with-insert dose dump against the no-insert baseline
(reports/mni152_mc/dose.txt), on the identical 65x77x63 grid. Reports:

  * mean dose ratio D_insert / D_baseline INSIDE the insert voxels (the local
    heterogeneity effect -- compare to the Stage-2 water-box sweep: air ~0.90,
    calcification ~0.96 at 6 MeV);
  * the central-axis depth profile through the insert column (baseline vs
    insert), showing the local change AND the downstream shadow / rebuild-up;
  * the downstream shell effect (voxels just past the insert along the beam).

This is the anatomical closure of Track B: the Stage-2 sweep proved the effect in
a controlled water box; here it is reproduced inside a real brain, with the real
surrounding scatter and heterogeneity.

Usage:
  python scripts/compare_insert_perturbation.py \
      --insert-dump reports/mni152_insert_air/dose.txt \
      --insert-mha  data/derived/mni152_insert_air/tissue_labels.mha \
      --label 4 --tag air --out-dir reports/mni152_insert_air
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from g4brainatlasdose.metaimage_io import read_metaimage  # noqa: E402
from g4score_io import (read_score_dump_full, mean_dose_in_mask_with_unc,  # noqa: E402
                        ratio_with_unc)


def load_matched(baseline, insert, ref_shape):
    b = read_score_dump_full(baseline)
    i = read_score_dump_full(insert)
    if tuple(b.shape) != tuple(ref_shape) or tuple(i.shape) != tuple(ref_shape):
        raise SystemExit("grid mismatch: baseline {}, insert {}, ref {}".format(
            b.shape, i.shape, ref_shape))
    return b, i


def ratio(a, b):
    return float(a / b) if b else float("nan")


def shell_ratio(base, ins, mask):
    """Ratio D_insert/D_baseline over a voxel mask, with MC uncertainty from two
    independent runs. Returns (ratio, sigma_ratio)."""
    bm, bs = mean_dose_in_mask_with_unc(base, mask)
    im, isg = mean_dose_in_mask_with_unc(ins, mask)
    return ratio_with_unc(im, isg, bm, bs)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline-dump", default="reports/mni152_mc/dose.txt")
    ap.add_argument("--insert-dump", required=True)
    ap.add_argument("--insert-mha", required=True)
    ap.add_argument("--label", type=int, default=4, help="insert label in the .mha")
    ap.add_argument("--tag", required=True, help="air | calc (report label)")
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args(argv)

    labels, hdr = read_metaimage(args.insert_mha)
    shape = labels.shape
    sz = float(hdr["ElementSpacing"].split()[2])
    base, ins = load_matched(args.baseline_dump, args.insert_dump, shape)

    ins_mask = labels == args.label
    n_ins = int(ins_mask.sum())
    if n_ins == 0:
        raise SystemExit("no voxels with label {} in {}".format(args.label, args.insert_mha))

    # 1) Local effect: mean dose ratio inside the insert (with MC uncertainty).
    local_ratio, local_sig = shell_ratio(base, ins, ins_mask)

    # Insert extent along each axis (for the axial column + up/down shells).
    ii, jj, kk = np.where(ins_mask)
    i0, i1, j0, j1, k0, k1 = ii.min(), ii.max(), jj.min(), jj.max(), kk.min(), kk.max()

    def shell_mask(kslice):
        m = np.zeros(shape, dtype=bool)
        m[i0:i1 + 1, j0:j1 + 1, kslice] = True
        return m

    # 2) Central-axis profile through the insert column (avg over insert i,j).
    col_base = base.dose[i0:i1 + 1, j0:j1 + 1, :].mean(axis=(0, 1))
    col_ins = ins.dose[i0:i1 + 1, j0:j1 + 1, :].mean(axis=(0, 1))
    depth_mm = (np.arange(shape[2]) + 0.5) * sz

    # 3) Downstream shell: the 3 voxel planes just past the insert along beam (+k).
    down_ratio, down_sig = shell_ratio(base, ins, shell_mask(
        slice(k1 + 1, min(k1 + 4, shape[2]))))
    # Upstream shell (control: should be ~1.0, no change before the insert).
    up_ratio, up_sig = shell_ratio(base, ins, shell_mask(slice(max(k0 - 3, 0), k0)))

    os.makedirs(args.out_dir, exist_ok=True)
    prof_csv = os.path.join(args.out_dir, "axial_profile_{}.csv".format(args.tag))
    with open(prof_csv, "w", encoding="utf-8") as fh:
        fh.write("depth_mm,dose_baseline_Gy,dose_insert_Gy,ratio\n")
        for d, b, s in zip(depth_mm, col_base, col_ins):
            fh.write("{:.1f},{:.6e},{:.6e},{:.4f}\n".format(d, b, s, ratio(s, b)))

    print("=== insert '{}' (label {}, {} voxels) ===".format(args.tag, args.label, n_ins))
    print("  insert voxel span  i[{}-{}] j[{}-{}] k[{}-{}] (depth {:.0f}-{:.0f} mm)".format(
        i0, i1, j0, j1, k0, k1, k0 * sz, k1 * sz))
    print("  LOCAL   D_insert/D_baseline in insert : {:.3f} +/- {:.3f}  ({:+.1f}%)".format(
        local_ratio, local_sig, 100 * (local_ratio - 1)))
    print("  UPSTREAM shell (control, expect ~1.0) : {:.3f} +/- {:.3f}  ({:+.1f}%)".format(
        up_ratio, up_sig, 100 * (up_ratio - 1)))
    print("  DOWNSTREAM shell (shadow/rebuild)     : {:.3f} +/- {:.3f}  ({:+.1f}%)".format(
        down_ratio, down_sig, 100 * (down_ratio - 1)))
    print("  wrote {}".format(prof_csv))

    result = dict(tag=args.tag, label=args.label, n_voxels=n_ins,
                  local_ratio=local_ratio, local_sig=local_sig,
                  up_ratio=up_ratio, up_sig=up_sig,
                  down_ratio=down_ratio, down_sig=down_sig,
                  span=(int(i0), int(i1), int(j0), int(j1), int(k0), int(k1)),
                  depth_mm=(float(k0 * sz), float(k1 * sz)))
    return result


if __name__ == "__main__":
    raise SystemExit(0 if main() else 0)
