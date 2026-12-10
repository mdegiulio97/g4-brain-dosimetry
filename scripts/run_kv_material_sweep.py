"""Fase kV-hardening: kV sensitivity sweep with hydroxyapatite at several
densities (a calcification bracket) vs dilute iron, in the water-box insert
geometry -- the realistic-material successor to the G4_BONE_CORTICAL_ICRP proxy
used in reports/kv_mc/REPORT.md.

Two modes, same dump-naming so scripts/kv_mislabel_report.py reads both:

  * MONOENERGETIC probes (default): geant4/macros/run_score.mac, energy from
    G4BAD_ENERGY. Tag = energy with spaces stripped (e.g. "0.060MeV").
  * SPECTRUM pass (--spectrum-tag): a spectrum macro (e.g. the SpekPy 120 kVp
    macro from scripts/make_kv_spectrum_macro.py) whose Arb histogram sets the
    energy, so no G4BAD_ENERGY is consumed. Tag = the given spectrum tag.

For each probe it runs one water baseline plus one insert run per material:
  HYDROXYAPATITE at each --hap-densities value (density override), and
  FE_LOADED:1.0 (dilute iron). All runs get distinct RNG seeds (+/- 1 sigma MC).

PENDING VERIFICATION: needs a built g4brainatlasdose binary (rebuild after the
MaterialFactory HYDROXYAPATITE addition). Runs in WSL, not on the authoring host.

Usage (from repo root, inside the Geant4 env):
  # monoenergetic bracket
  python scripts/run_kv_material_sweep.py --binary ./build/geant4/g4brainatlasdose \
      --outdir reports/kv_mc --physics livermore \
      --energies "0.060 MeV,0.100 MeV,0.150 MeV,6 MeV" --hap-densities "1.5,2.2,3.16"
  # 120 kVp spectrum pass (after generating the macro)
  python scripts/run_kv_material_sweep.py --binary ./build/geant4/g4brainatlasdose \
      --outdir reports/kv_mc --physics livermore \
      --macro geant4/macros/run_score_spectrum_kvp120.generated.mac \
      --spectrum-tag kvp120 --hap-densities "1.5,2.2,3.16"
"""
from __future__ import annotations

import argparse
import os
import tempfile

from run_mc_sensitivity import insert_voxel_box, run_one, write_run_config

IRON = "FE_LOADED:1.0"
DEFAULT_ENERGIES = ["0.060 MeV", "0.100 MeV", "0.150 MeV", "6 MeV"]
DEFAULT_HAP_DENSITIES = [1.5, 2.2, 3.16]


def _dsafe(d):
    """Density -> filename-safe token, e.g. 3.16 -> '3p16'."""
    return ("{:g}".format(d)).replace(".", "p")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", required=True)
    ap.add_argument("--macro", default="geant4/macros/run_score.mac")
    ap.add_argument("--nprim", type=int, default=2_000_000)
    ap.add_argument("--outdir", default="reports/kv_mc")
    ap.add_argument("--physics", default="livermore",
                    help="EM physics list (livermore is kV-accurate; cross-check penelope)")
    ap.add_argument("--energies", default=None,
                    help="comma-separated monoenergetic probes, e.g. '0.060 MeV,0.100 MeV'")
    ap.add_argument("--hap-densities", default=None,
                    help="comma-separated HAp densities g/cm3, e.g. '1.5,2.2,3.16'")
    ap.add_argument("--spectrum-tag", default=None,
                    help="if set, run a single SPECTRUM pass with this tag (energy comes "
                         "from the macro's Arb histogram; --energies is ignored)")
    ap.add_argument("--seed-base", type=int, default=1000,
                    help="base RNG seed; each run gets a distinct offset (independence)")
    args = ap.parse_args(argv)

    hap_densities = ([float(x) for x in args.hap_densities.split(",")]
                     if args.hap_densities else DEFAULT_HAP_DENSITIES)

    # A "probe" is (tag, energy_env). For the spectrum pass energy_env is a
    # harmless placeholder the spectrum macro never reads.
    if args.spectrum_tag:
        probes = [(args.spectrum_tag, "0.1 MeV")]
    else:
        energies = ([e.strip() for e in args.energies.split(",")]
                    if args.energies else DEFAULT_ENERGIES)
        probes = [(e.replace(" ", ""), e) for e in energies]

    os.makedirs(args.outdir, exist_ok=True)
    tmp = tempfile.mkdtemp()
    seed = args.seed_base

    def out(tag, name):
        return os.path.join(args.outdir, "dose_{}_{}.txt".format(tag, name))

    box = insert_voxel_box()
    for tag, energy in probes:
        # Water baseline.
        cfg = os.path.join(tmp, "water.config")
        write_run_config(cfg, "water_box", "", args.physics)
        run_one(args.binary, args.macro, energy, args.nprim,
                out(tag, "water"), cfg, seed=seed)
        seed += 1
        print("[{}] water baseline -> {}".format(tag, out(tag, "water")))

        # Hydroxyapatite density bracket.
        for d in hap_densities:
            cfg = os.path.join(tmp, "hap.config")
            write_run_config(cfg, "water_with_insert", "HYDROXYAPATITE",
                             args.physics, insert_density=d)
            name = "HAP_rho{}".format(_dsafe(d))
            run_one(args.binary, args.macro, energy, args.nprim,
                    out(tag, name), cfg, seed=seed)
            seed += 1
            print("[{}] HAp rho={:g} -> {}".format(tag, d, out(tag, name)))

        # Dilute iron (control; density from the material itself).
        cfg = os.path.join(tmp, "iron.config")
        write_run_config(cfg, "water_with_insert", IRON, args.physics)
        name = IRON.replace(":", "_").replace(".", "p")
        run_one(args.binary, args.macro, energy, args.nprim,
                out(tag, name), cfg, seed=seed)
        seed += 1
        print("[{}] iron -> {}".format(tag, out(tag, name)))

    print("\nDone. Insert voxel box {}. Now run:".format(box))
    print("  python scripts/kv_mislabel_report.py --indir {} --physics {}".format(
        args.outdir, args.physics))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
