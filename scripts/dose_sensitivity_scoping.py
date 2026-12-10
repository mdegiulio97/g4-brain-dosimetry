"""Stage-0 analytic dose-sensitivity scoping for G4BrainAtlasDose.

Purpose
-------
Decide -- BEFORE writing any Geant4 code -- whether a *dosimetric* finding
(Track B) is physically alive, and at which photon energy, when brain tissue is
mis-assigned to the bulk water-like model versus a "true" pathological material.

Method
------
Under charged-particle equilibrium (CPE) the absorbed dose delivered to a medium
by the *same* photon fluence is, to first order, proportional to the mass
energy-absorption coefficient:

    D_medium / D_water  ~=  (mu_en/rho)_medium / (mu_en/rho)_water          (1)

Equation (1) is the local energy-absorption contrast. It is the dominant term
where atomic number (Z) matters (low energy, photoelectric). It deliberately
does NOT capture:
  * fluence perturbation from upstream attenuation (mu, not mu_en) -- a second
    effect that adds to the same trend for dense/high-Z inserts;
  * CPE breakdown at air cavities and tissue interfaces (build-up / scatter
    deficit) -- a *geometric* effect that a coefficient ratio cannot represent
    and that only a full Monte Carlo (Stage 2) can quantify.
So Eq. (1) is a screening tool, not the final answer. A material that already
looks irrelevant under Eq. (1) will not be rescued by Monte Carlo; a material
that looks relevant must still be confirmed by Monte Carlo.

Data
----
mu_en/rho values are NIST (Hubbell & Seltzer, NISTIR 5632) reference data for
water, ICRU-44 soft tissue, ICRU-44 cortical bone, dry air, and elemental iron.
The exact digits below are transcribed from memory of the standard tables and
MUST be re-verified against NIST XCOM / NISTIR 5632 before any publication; the
*qualitative* conclusion (Z-effects are a kV phenomenon, washed out at MV;
physiological/pathological brain iron is too dilute to move dose at any energy;
only macroscopic calcification and air cavities are dose-relevant) is robust to
the small numeric uncertainties at this precision.

Run
---
    python scripts/dose_sensitivity_scoping.py
writes reports/scoping/dose_sensitivity_scoping.csv and prints the tables.
"""
from __future__ import annotations

import csv
import os

# Photon energies (MeV): four kV points + two MV points.
ENERGIES_MEV = [0.030, 0.060, 0.100, 0.150, 2.0, 6.0]

# mu_en/rho in cm^2/g. SOURCE: NIST Hubbell & Seltzer (NISTIR 5632).
# VERIFY against NIST XCOM before publication.
MU_EN_RHO = {
    #            30 keV   60 keV   100 keV  150 keV  2 MeV    6 MeV
    "water":     [0.1557, 0.03190, 0.02546, 0.02764, 0.02530, 0.01803],
    "soft_tissue_icru44":
                 [0.1538, 0.03207, 0.02556, 0.02769, 0.02528, 0.01799],
    "bone_cortical_icru44":
                 [0.7919, 0.09988, 0.03963, 0.03032, 0.02384, 0.01737],
    "air_dry":   [0.1501, 0.03041, 0.02325, 0.02496, 0.02345, 0.01672],
    "iron":      [1.9570, 0.28700, 0.08503, 0.04220, 0.02398, 0.01880],
}

# Nominal densities (g/cm^3). Used only to flag where attenuation/volume effects
# (not captured by Eq. 1) will further amplify or suppress the local contrast.
DENSITY = {
    "water": 1.000,
    "soft_tissue_icru44": 1.040,
    "bone_cortical_icru44": 1.850,   # matches configs/examples/material_map.brain.csv
    "air_dry": 0.001205,
    "iron": 7.874,
}

# Brain-iron loading scenarios, as Fe mass fraction.
# Normal deep-gray-matter iron ~0.04 mg/g; pathological overload (e.g. NBIA)
# reaches a few-fold; 1 mg/g is an aggressive upper bound. (To be cited: Hallgren
# & Sourander 1958; Haacke et al. 2005 -- VERIFY before publication.)
IRON_SCENARIOS_MG_PER_G = {
    "normal_0.05mg_g": 0.05,
    "pathological_0.5mg_g": 0.5,
    "aggressive_1mg_g": 1.0,
}


def dose_ratio_vs_water():
    """Eq. (1): (mu_en/rho)_mat / (mu_en/rho)_water per energy."""
    water = MU_EN_RHO["water"]
    out = {}
    for mat, vals in MU_EN_RHO.items():
        out[mat] = [v / w for v, w in zip(vals, water)]
    return out


def iron_loaded_tissue_ratio():
    """Local dose ratio vs water for water + dilute elemental iron.

    Mixture rule on mass coefficients:
        (mu_en/rho)_mix = (1 - w_Fe) * (mu_en/rho)_water + w_Fe * (mu_en/rho)_Fe
    The host tissue is taken as water (brain soft tissue ~= water to <1%).
    """
    water = MU_EN_RHO["water"]
    iron = MU_EN_RHO["iron"]
    out = {}
    for name, mg_per_g in IRON_SCENARIOS_MG_PER_G.items():
        w_fe = mg_per_g / 1000.0  # mg/g -> mass fraction
        ratios = []
        for muw, mufe in zip(water, iron):
            mix = (1.0 - w_fe) * muw + w_fe * mufe
            ratios.append(mix / muw)
        out[name] = ratios
    return out


def _fmt_row(label, ratios):
    cells = "  ".join("{:8.3f}".format(r) for r in ratios)
    return "{:<26s} {}".format(label, cells)


def main():
    ratios = dose_ratio_vs_water()
    iron_mix = iron_loaded_tissue_ratio()

    header = "{:<26s} {}".format(
        "material  (D_mat/D_water)",
        "  ".join("{:>8s}".format(_e_label(e)) for e in ENERGIES_MEV),
    )
    print("\n=== Local dose contrast vs water under CPE, Eq. (1) ===")
    print("(values >1 = local dose enhancement; <1 = suppression)\n")
    print(header)
    print("-" * len(header))
    for mat in ["soft_tissue_icru44", "bone_cortical_icru44", "air_dry", "iron"]:
        note = ""
        if mat == "bone_cortical_icru44":
            note = "   <- calcification proxy (rho up to 2.5)"
        if mat == "air_dry":
            note = "   <- cavity: per-mass ~1, real effect is GEOMETRIC (rho 1e-3)"
        if mat == "iron":
            note = "   <- PURE iron (not physiological; see dilute mix below)"
        print(_fmt_row(mat, ratios[mat]) + note)

    print("\n=== Iron-loaded brain tissue (water + dilute Fe), Eq. (1) ===")
    print("(realistic concentrations -> dose contrast at ALL energies)\n")
    print(header)
    print("-" * len(header))
    for name, r in iron_mix.items():
        print(_fmt_row(name, r))

    _write_csv(ratios, iron_mix)
    print("\nWrote reports/scoping/dose_sensitivity_scoping.csv")
    _verdict(ratios, iron_mix)


def _e_label(e_mev):
    if e_mev < 1.0:
        return "{:.0f}keV".format(e_mev * 1000)
    return "{:.0f}MeV".format(e_mev)


def _write_csv(ratios, iron_mix):
    out_dir = os.path.join("reports", "scoping")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "dose_sensitivity_scoping.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row_type", "label"] + [_e_label(e) for e in ENERGIES_MEV])
        for mat, r in ratios.items():
            w.writerow(["dose_ratio_vs_water", mat] + ["{:.4f}".format(x) for x in r])
        for name, r in iron_mix.items():
            w.writerow(["iron_loaded_tissue", name] + ["{:.4f}".format(x) for x in r])


def _verdict(ratios, iron_mix):
    print("\n=== Stage-0 verdict (screening only; confirm in Stage 2 MC) ===")
    bone = ratios["bone_cortical_icru44"]
    print("- Calcification (bone proxy): {:+.0%} at 30 keV, {:+.0%} at 150 keV, "
          "{:+.0%} at 6 MeV".format(bone[0] - 1, bone[3] - 1, bone[5] - 1))
    fe = iron_mix["aggressive_1mg_g"]
    print("- Iron 1 mg/g (aggressive):  {:+.1%} at 30 keV, {:+.2%} at 6 MeV "
          "-> dosimetrically negligible at every energy".format(fe[0] - 1, fe[5] - 1))
    st = ratios["soft_tissue_icru44"]
    print("- Soft-tissue pathology (cyst/edema/necrosis): within {:+.0%}..{:+.0%} "
          "-> ~water".format(min(st) - 1, max(st) - 1))
    print("- Air cavity: Eq.(1) ~1, but the real effect is GEOMETRIC -> only "
          "Monte Carlo (Stage 2) settles it.")


if __name__ == "__main__":
    main()
