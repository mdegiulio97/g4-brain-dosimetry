"""Analyse the Stage-2 MC sensitivity sweep and confirm/refute Stage-0.

Reads the dose dumps produced by run_scoping_wsl.sh, computes D_insert/D_water in
the insert voxel region for each (energy, material), and compares against the
Stage-0 analytic scoping (docs/DOSE_SENSITIVITY_SCOPING.md). Then states the
Track B go/no-go per the pre-registered threshold (regional mean Delta D > 2%).
"""
from __future__ import annotations

import os

from g4score_io import (mean_dose_in_box_with_unc, read_score_dump_full,
                        ratio_with_unc)
from run_mc_sensitivity import insert_voxel_box

OUT = "reports/scoping_mc"

# Stage-0 analytic D_insert/D_water at the three swept energies (from
# reports/scoping/dose_sensitivity_scoping.csv).
STAGE0 = {
    "bone": {"0.060MeV": 3.131, "0.100MeV": 1.557, "6MeV": 0.963},
    "air":  {"0.060MeV": 0.953, "0.100MeV": 0.913, "6MeV": 0.927},
    "iron": {"0.060MeV": 1.008, "0.100MeV": 1.002, "6MeV": 1.000},
}
ENERGY_TAGS = ["0.060MeV", "0.100MeV", "6MeV"]
MATERIALS = ["bone", "air", "iron"]


def ratio(tag, mat, box):
    """(D_insert/D_water, sigma) in the insert box, MC uncertainty from two
    independent runs. None if a dump is missing."""
    fw = os.path.join(OUT, "dose_{}_water.txt".format(tag))
    fi = os.path.join(OUT, "dose_{}_{}.txt".format(tag, mat))
    if not (os.path.exists(fw) and os.path.exists(fi)):
        return None
    bw, sw = mean_dose_in_box_with_unc(read_score_dump_full(fw), *box)
    bi, si = mean_dose_in_box_with_unc(read_score_dump_full(fi), *box)
    return ratio_with_unc(bi, si, bw, sw)


def main():
    box = insert_voxel_box()
    print("Insert voxel box (i0,i1,j0,j1,k0,k1):", box)
    print("\nD_insert/D_water -- MC (+/- 1 sigma stat.) vs Stage-0 analytic:")
    print("{:<6} {:<10} {:>16} {:>10} {:>8}".format(
        "mat", "energy", "MC", "Stage0", "diff%"))
    results = {}
    for mat in MATERIALS:
        for tag in ENERGY_TAGS:
            rs = ratio(tag, mat, box)
            r = rs[0] if rs else None
            sig = rs[1] if rs else None
            s0 = STAGE0[mat][tag]
            results[(mat, tag)] = r
            if r is None:
                print("{:<6} {:<10} {:>16} {:>10.3f} {:>8}".format(
                    mat, tag, "(missing)", s0, "-"))
            else:
                d = 100.0 * (r - s0) / s0 if s0 else float("nan")
                print("{:<6} {:<10} {:>10.3f}+/-{:<4.3f} {:>10.3f} {:>+8.1f}".format(
                    mat, tag, r, sig, s0, d))

    print("\n--- Stage-0 confirmation ---")
    rb6 = results.get(("bone", "6MeV"))
    rb60 = results.get(("bone", "0.060MeV"))
    ri6 = results.get(("iron", "6MeV"))
    ra6 = results.get(("air", "6MeV"))
    if rb60 and rb6:
        print("Calcification: x{:.2f} at 60 keV, x{:.2f} at 6 MeV -> {}".format(
            rb60, rb6,
            "STRONG kV enhancement, ~none at MV (confirms Stage-0)"
            if rb60 > 1.5 and abs(rb6 - 1) < 0.1 else "CHECK"))
    if ri6 is not None:
        print("Iron-loaded 1 mg/g: x{:.3f} at 6 MeV -> {}".format(
            ri6, "negligible (confirms Stage-0)" if abs(ri6 - 1) < 0.02 else "CHECK"))
    if ra6 is not None:
        print("Air cavity: x{:.3f} at 6 MeV -> MC-only perturbation "
              "(|1-ratio| = {:.1%})".format(ra6, abs(1 - ra6)))

    print("\n--- Track B go/no-go (threshold: regional mean |Delta D| > 2%) ---")
    flagged = []
    for (mat, tag), r in results.items():
        if r is not None and abs(r - 1.0) > 0.02:
            flagged.append((mat, tag, r))
    if flagged:
        print("Energies/materials exceeding 2% at the insert:")
        for mat, tag, r in sorted(flagged):
            print("  {:<6} {:<10} x{:.3f}  (Delta {:+.1%})".format(
                mat, tag, r, r - 1))
        mv = [f for f in flagged if f[1] == "6MeV" and abs(f[2] - 1) > 0.02]
        print("\nAt 6 MeV (MV therapy energy): {}".format(
            "effects > 2% present -> Track B WORTH pursuing at MV"
            if mv else "no material clears 2% at MV -> at MV the heterogeneity "
            "effect is sub-threshold; Track B at MV is NOT justified (kV-only effect)"))
    else:
        print("No (energy, material) exceeds 2% -- Track B closes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
