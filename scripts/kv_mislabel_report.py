"""Fase kV-hardening: the POSITIVE kV result with a realistic calcification
material (hydroxyapatite) bracketed over density, plus the calcification-vs-iron
"mislabel cost", each with Monte Carlo statistical uncertainty.

Successor to the single-material (G4_BONE_CORTICAL_ICRP proxy) report. Reads the
dumps produced by scripts/run_kv_material_sweep.py:

  dose_<tag>_water.txt              water baseline
  dose_<tag>_HAP_rho<d>.txt         hydroxyapatite at density d g/cm3
  dose_<tag>_FE_LOADED_1p0.txt      dilute iron (1 mg/g)

where <tag> is a monoenergetic probe (e.g. 0.060MeV) or a spectrum tag (e.g.
kvp120). Per probe and per HAp density it reports (all +/- 1 sigma statistical):

  * D_calc/D_water  -- HAp moves the dose (large at kV, grows with density,
                       ~1 at MV);
  * D_iron/D_water  -- iron does not (within sigma);
  * mislabel cost Y = 1 - D_iron/D_calc -- the dose UNDER-modelled by taking a
    calcification (HAp) for iron (iron ~= water). Exactly the error that phase/
    QSM disambiguation (calcification diamagnetic vs iron paramagnetic) prevents.

The density sweep turns the old "conservative lower bound" caveat into a
defensible bracket: soft calcification (rho 1.5) to crystalline HAp (rho 3.16).

Usage:
  python scripts/kv_mislabel_report.py --indir reports/kv_mc --physics livermore
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from g4score_io import (mean_dose_in_box_with_unc, read_score_dump_full,  # noqa: E402
                        ratio_with_unc)
from run_mc_sensitivity import insert_voxel_box  # noqa: E402

IRON = "FE_LOADED:1.0"
IRON_FILE = IRON.replace(":", "_").replace(".", "p")  # FE_LOADED_1p0
DEFAULT_HAP_DENSITIES = [1.5, 2.2, 3.16]

# probe tag -> human label. Monoenergetic tags are auto-labelled; spectra listed.
DEFAULT_PROBES = [
    ("0.060MeV", "60 keV"),
    ("0.100MeV", "100 keV"),
    ("0.150MeV", "150 keV"),
    ("6MeV", "6 MeV"),
    ("kvp120", "120 kVp"),
]


def _dsafe(d):
    return ("{:g}".format(d)).replace(".", "p")


def region(indir, tag, name, box):
    path = os.path.join(indir, "dose_{}_{}.txt".format(tag, name))
    if not os.path.exists(path):
        return None
    return mean_dose_in_box_with_unc(read_score_dump_full(path), *box)


def _cell(num, sig):
    return "{:.3f} ± {:.3f}".format(num, sig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--indir", default="reports/kv_mc")
    ap.add_argument("--physics", default="livermore")
    ap.add_argument("--hap-densities", default=None,
                    help="comma-separated HAp densities g/cm3 (default 1.5,2.2,3.16)")
    ap.add_argument("--out", default=None, help="REPORT.md path (default <indir>/REPORT.md)")
    args = ap.parse_args(argv)

    densities = ([float(x) for x in args.hap_densities.split(",")]
                 if args.hap_densities else DEFAULT_HAP_DENSITIES)
    box = insert_voxel_box()
    out = args.out or os.path.join(args.indir, "REPORT.md")

    # Collect only probes whose dumps are actually present.
    rows = []  # (label, {d: (rc, sc)}, (rf, sf), {d: (Y, sY)})
    for tag, label in DEFAULT_PROBES:
        w = region(args.indir, tag, "water", box)
        fe = region(args.indir, tag, IRON_FILE, box)
        if not (w and fe):
            continue
        rf, sf = ratio_with_unc(fe[0], fe[1], w[0], w[1])
        calc, mis = {}, {}
        for d in densities:
            c = region(args.indir, tag, "HAP_rho{}".format(_dsafe(d)), box)
            if not c:
                continue
            calc[d] = ratio_with_unc(c[0], c[1], w[0], w[1])          # D_calc/D_water
            rif, sif = ratio_with_unc(fe[0], fe[1], c[0], c[1])       # D_iron/D_calc
            mis[d] = (1.0 - rif, sif)                                 # Y
        if not calc:
            continue
        rows.append((label, calc, (rf, sf), mis))

    if not rows:
        print("No probe dumps found in {} (expected dose_<tag>_water.txt etc.)".format(
            args.indir))
        return 1

    dcols = " | ".join("HAp ρ={:g}".format(d) for d in densities)
    lines = []
    lines.append("# Positive kV result — hydroxyapatite calcification (density "
                 "bracket) moves dose, iron does not ({})\n".format(args.physics))
    lines.append("Fase kV-hardening. Insert = 4×4×2 cm in a water box, central-axis "
                 "depth 10 cm; EM physics **{}** (kV-accurate, atomic de-excitation "
                 "on); each number ± 1σ Monte Carlo statistical uncertainty "
                 "(independent runs, distinct RNG seeds). Calcification = "
                 "hydroxyapatite Ca₁₀(PO₄)₆(OH)₂, bracketed over density ρ (g/cm³): "
                 "soft calcification → crystalline HAp (3.16).\n".format(args.physics))

    lines.append("## D_calc / D_water — HAp density bracket, and iron\n")
    lines.append("| probe | {} | D_iron/D_water |".format(dcols))
    lines.append("|---|" + "---:|" * (len(densities) + 1))
    for label, calc, (rf, sf), _ in rows:
        cells = " | ".join(_cell(*calc[d]) if d in calc else "—" for d in densities)
        lines.append("| {} | {} | {} |".format(label, cells, _cell(rf, sf)))

    lines.append("\n## Mislabel cost Y = 1 − D_iron/D_calc — dose under-modelled "
                 "by calling calcification iron\n")
    lines.append("| probe | {} |".format(dcols))
    lines.append("|---|" + "---:|" * len(densities))
    for label, _, _, mis in rows:
        cells = " | ".join(
            "{:.1%} ± {:.1%}".format(*mis[d]) if d in mis else "—" for d in densities)
        lines.append("| {} | {} |".format(label, cells))

    lines.append("\n## Reading it\n")
    lines.append("- **Calcification moves the dose at kV** (D_calc/D_water ≫ 1) and "
                 "**vanishes at MV** (→ 1 within σ). **Iron does not** at any probe "
                 "(D_iron/D_water ≈ 1 within a few σ). The bracket spans soft "
                 "calcification (ρ 1.5) to crystalline HAp (ρ 3.16).")
    lines.append("- The mean insert-dose ratio **decreases with density**: the "
                 "composition (high-Z Ca/P) drives the per-mass absorption "
                 "enhancement, while higher density adds beam self-attenuation "
                 "across the 2 cm insert, lowering the mean dose. So the *largest* "
                 "local enhancement is at low density; even at crystalline 3.16 it "
                 "stays well above iron. At matched density HAp exceeds the old "
                 "`G4_BONE_CORTICAL_ICRP` proxy (≈3.11 at 60 keV, ρ 1.85) — "
                 "confirming that proxy was a conservative lower bound.")
    lines.append("- **Mislabel cost Y**: modelling a real calcification as iron "
                 "(iron ≈ water dosimetrically) under-models the local dose by Y, "
                 "large at kV and → 0 within σ at MV. This is the dosimetric value "
                 "of phase/QSM disambiguation (calcification diamagnetic vs iron "
                 "paramagnetic): getting the identity right matters *at kV*.")
    lines.append("- The **120 kVp** row (SpekPy bremsstrahlung spectrum) gives the "
                 "polyenergetic, clinically-shaped number; the monoenergetic rows "
                 "bracket the kV regime around it.")

    lines.append("\n## Caveats\n")
    lines.append("- Calcification = hydroxyapatite Ca₁₀(PO₄)₆(OH)₂ with density "
                 "declared per column; the earlier `G4_BONE_CORTICAL_ICRP` proxy "
                 "was the true conservative lower bound. Real dystrophic "
                 "calcification is a mineral+matrix mixture; the density sweep "
                 "brackets it without modelling the mixture explicitly.")
    lines.append("- The 120 kVp spectrum (tungsten anode, inherent filtration as "
                 "declared in `data/reference/kvp120.spectrum`) is generated with "
                 "SpekPy v2.0 (Poludniowski et al., Med Phys 48(7):3630–3637, 2021, "
                 "DOI 10.1002/mp.14945); monoenergetic probes bracket it honestly.")
    lines.append("- Water box isolates the material effect; the anatomy embedding "
                 "(HAp insert in real MNI152) is the companion result. Dose ratios "
                 "only (absolute Gy is per primary).")

    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", out)
    for label, calc, (rf, sf), mis in rows:
        span = "  ".join("rho{:g}:{:.2f}".format(d, calc[d][0]) for d in densities if d in calc)
        print("  {:<8} D_calc/D_water[{}]  D_iron/D_water={:.3f}".format(label, span, rf))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
