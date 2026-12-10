"""Stage-2 driver: confirm the Stage-0 analytic scoping with real Monte Carlo.

PENDING VERIFICATION: requires a built g4brainatlasdose binary (see
docker/Dockerfile). Not runnable on the authoring machine.

For each photon energy it runs:
  * one homogeneous water baseline (geometry = water_box), and
  * one run per insert material (geometry = water_with_insert),
then reports the mean dose in the insert voxel region relative to the water
baseline -- the Monte Carlo analogue of docs/DOSE_SENSITIVITY_SCOPING.md. The
MC number additionally captures fluence perturbation and interface effects that
the analytic mu_en/rho ratio cannot (notably the air-cavity case).

Usage (inside the Docker image, from repo root):
  python scripts/run_mc_sensitivity.py --binary ./build/geant4/g4brainatlasdose \
      --macro geant4/macros/run_score.mac --nprim 2000000
"""
from __future__ import annotations

import argparse
import os
import subprocess
import tempfile


from g4score_io import (mean_dose_in_box_with_unc, read_score_dump_full,
                        ratio_with_unc)

# Energies mirror the analytic scoping (kV points + MV). Strings carry the unit
# expected by /gps/ene/mono. Override with --energies.
ENERGIES = ["0.060 MeV", "0.100 MeV", "6 MeV"]

# Insert materials to confirm the three Stage-0 conclusions. Override with
# --materials.
INSERTS = [
    "G4_BONE_CORTICAL_ICRP",  # calcification proxy: big at kV, gone at MV
    "G4_AIR",                 # cavity: geometric effect, MC-only
    "FE_LOADED:1.0",          # aggressive iron: expected ~no effect anywhere
]

# Must match geant4/macros/run_score.mac and run.config below.
MESH_HALF_CM = (5.0, 5.0, 15.0)
MESH_NBIN = (50, 50, 300)
INSERT_SIZE_CM = (4.0, 4.0, 2.0)
INSERT_DEPTH_CM = 10.0


def _axis_span(center_cm, size_cm, half_cm, nbin):
    """Voxel-index [lo, hi) on one mesh axis spanning [-half, +half] cm.

    Physical coord c maps to index (c + half) / d, with d = 2*half/nbin.
    """
    d = 2.0 * half_cm / nbin
    lo = int(round((center_cm - size_cm / 2.0 + half_cm) / d))
    hi = int(round((center_cm + size_cm / 2.0 + half_cm) / d))
    return max(lo, 0), min(hi, nbin)


def insert_voxel_box():
    """Voxel-index bounds of the insert region within the scoring mesh."""
    (nx, ny, nz) = MESH_NBIN
    (hx, hy, hz) = MESH_HALF_CM
    # Lateral inserts are centred at 0; the insert is centred axially at
    # z = -hz + depth (depth measured from the entrance face at z = -hz).
    i0, i1 = _axis_span(0.0, INSERT_SIZE_CM[0], hx, nx)
    j0, j1 = _axis_span(0.0, INSERT_SIZE_CM[1], hy, ny)
    k0, k1 = _axis_span(-hz + INSERT_DEPTH_CM, INSERT_SIZE_CM[2], hz, nz)
    return i0, i1, j0, j1, k0, k1


def write_run_config(path, geometry, insert_material, em_physics="option4",
                     insert_density=-1.0):
    """Emit a run.config. insert_density > 0 overrides the material's default
    density (MaterialFactory applies it), enabling e.g. a calcification density
    sweep; -1 (default) keeps the material's own density -- behaviour unchanged."""
    with open(path, "w") as f:
        f.write("geometry = {}\n".format(geometry))
        f.write("phantom_size_cm = 30 30 30\n")
        f.write("em_physics = {}\n".format(em_physics))
        f.write("production_cut_mm = 0.1\n")
        if geometry == "water_with_insert":
            f.write("insert_material = {}\n".format(insert_material))
            f.write("insert_size_cm = {} {} {}\n".format(*INSERT_SIZE_CM))
            f.write("insert_depth_cm = {}\n".format(INSERT_DEPTH_CM))
            f.write("insert_density_g_cm3 = {:g}\n".format(insert_density))


def run_one(binary, macro, energy, nprim, out_txt, run_config, seed=None):
    env = dict(os.environ)
    env["G4BAD_RUNCONFIG"] = run_config
    env["G4BAD_ENERGY"] = energy
    env["G4BAD_NPRIM"] = str(nprim)
    env["G4BAD_OUT"] = out_txt
    if seed is not None:
        env["G4BAD_SEED"] = str(seed)
    os.makedirs(os.path.dirname(out_txt) or ".", exist_ok=True)
    subprocess.run([binary, macro], check=True, env=env)
    return read_score_dump_full(out_txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", required=True)
    ap.add_argument("--macro", default="geant4/macros/run_score.mac")
    ap.add_argument("--nprim", type=int, default=2_000_000)
    ap.add_argument("--outdir", default="reports/scoping_mc")
    ap.add_argument("--physics", default="option4",
                    help="EM physics list (option4|option3|livermore|penelope)")
    ap.add_argument("--energies", default=None,
                    help="comma-separated, e.g. '0.060 MeV,0.100 MeV,6 MeV'")
    ap.add_argument("--materials", default=None,
                    help="comma-separated MaterialFactory ids")
    ap.add_argument("--seed-base", type=int, default=1,
                    help="base RNG seed; each run gets a distinct offset (independence)")
    args = ap.parse_args()

    energies = ([e.strip() for e in args.energies.split(",")]
                if args.energies else ENERGIES)
    materials = ([m.strip() for m in args.materials.split(",")]
                 if args.materials else INSERTS)

    box = insert_voxel_box()
    os.makedirs(args.outdir, exist_ok=True)
    tmp = tempfile.mkdtemp()
    rows = []
    seed = args.seed_base

    for energy in energies:
        tag = energy.replace(" ", "")
        cfg_water = os.path.join(tmp, "water.config")
        write_run_config(cfg_water, "water_box", "", args.physics)
        base = run_one(args.binary, args.macro, energy, args.nprim,
                       os.path.join(args.outdir, "dose_{}_water.txt".format(tag)),
                       cfg_water, seed=seed)
        seed += 1
        base_mean, base_sig = mean_dose_in_box_with_unc(base, *box)

        for mat in materials:
            cfg_ins = os.path.join(tmp, "insert.config")
            write_run_config(cfg_ins, "water_with_insert", mat, args.physics)
            safe = mat.replace(":", "_").replace(".", "p")
            ins = run_one(args.binary, args.macro, energy, args.nprim,
                          os.path.join(args.outdir,
                                       "dose_{}_{}.txt".format(tag, safe)),
                          cfg_ins, seed=seed)
            seed += 1
            ins_mean, ins_sig = mean_dose_in_box_with_unc(ins, *box)
            ratio, rsig = ratio_with_unc(ins_mean, ins_sig, base_mean, base_sig)
            rows.append((energy, mat, ratio, rsig))
            print("{:>10s}  {:<22s}  D_insert/D_water = {:.3f} +/- {:.3f}  [{}]".format(
                energy, mat, ratio, rsig, args.physics))

    csv_path = os.path.join(args.outdir, "mc_sensitivity.csv")
    with open(csv_path, "w") as f:
        f.write("energy,insert_material,dose_ratio_vs_water,mc_sigma,physics\n")
        for e, m, r, s in rows:
            f.write("{},{},{:.4f},{:.4f},{}\n".format(e, m, r, s, args.physics))
    print("\nWrote", csv_path)


if __name__ == "__main__":
    main()
