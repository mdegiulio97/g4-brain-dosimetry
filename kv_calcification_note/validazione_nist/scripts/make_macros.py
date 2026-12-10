"""Genera le macro Geant4 della validazione NIST.

Due mesh di scoring nella geometria dell'articolo (blocco d'acqua 30 cm, inserto
4x4x2 cm centrato a 10 cm di profondita', cioe' z = -5 cm):

* ``v``   voxel centrale 2x2x1 cm, a >= 0.5 cm dalle facce dell'inserto (equilibrio
          delle particelle cariche): dose + fluenza dei fotoni in 150 bin da 1 keV
          (centri 1..150 keV) + un bin oltre 150.5 keV;
* ``ins`` l'intero inserto 4x4x2 cm: solo dose, per il confronto con i rapporti gia'
          riportati in reports/kv_mc/REPORT.md.

Il fascio e' lo stesso di run_score.mac (campo parallelo 10x10 cm). La macro
spettrale copia l'istogramma SpekPy 120 kVp dal repository (sola lettura).

Uso:  python -I make_macros.py <repo G4BrainAtlasDose> <cartella macros di uscita>
"""
from __future__ import annotations

import os
import sys

NBIN_KEV = 150


def scoring_block():
    lines = [
        "/run/initialize",
        "",
        "# Voxel centrale (equilibrio): dose + spettro di fluenza dei fotoni.",
        "/score/create/boxMesh v",
        "/score/mesh/boxSize 1. 1. 0.5 cm",
        "/score/mesh/nBin 1 1 1",
        "/score/mesh/translate/xyz 0 0 -5 cm",
        "/score/quantity/doseDeposit dose Gy",
    ]
    for k in range(1, NBIN_KEV + 1):
        lines += [f"/score/quantity/cellFlux phi{k:03d} percm2",
                  f"/score/filter/particleWithKineticEnergy f{k:03d} {k - 0.5:.1f} {k + 0.5:.1f} keV gamma"]
    lines += ["/score/quantity/cellFlux phiover percm2",
              f"/score/filter/particleWithKineticEnergy fover {NBIN_KEV + 0.5:.1f} 7000 keV gamma",
              "/score/close",
              "",
              "# Inserto intero: solo dose.",
              "/score/create/boxMesh ins",
              "/score/mesh/boxSize 2. 2. 1. cm",
              "/score/mesh/nBin 1 1 1",
              "/score/mesh/translate/xyz 0 0 -5 cm",
              "/score/quantity/doseDeposit dose Gy",
              "/score/close",
              ""]
    return lines


BEAM_GEOM = ["/gps/pos/type Plane",
             "/gps/pos/shape Square",
             "/gps/pos/halfx 5 cm",
             "/gps/pos/halfy 5 cm",
             "/gps/pos/centre 0 0 -15.5 cm",
             "/gps/direction 0 0 1",
             ""]

TAIL = ["/run/printProgress 1000000",
        "/run/beamOn {G4BAD_NPRIM}",
        "",
        "/score/dumpAllQuantitiesToFile v {G4BAD_OUT}",
        "/score/dumpAllQuantitiesToFile ins {G4BAD_OUT_INS}",
        ""]


def mono_macro():
    head = ["# Validazione NIST, fascio monoenergetico (energia da G4BAD_ENERGY).",
            "/control/getEnv G4BAD_ENERGY",
            "/control/getEnv G4BAD_NPRIM",
            "/control/getEnv G4BAD_OUT",
            "/control/getEnv G4BAD_OUT_INS",
            ""]
    beam = ["/gps/particle gamma", "/gps/ene/type Mono", "/gps/ene/mono {G4BAD_ENERGY}"]
    return head + scoring_block() + beam + BEAM_GEOM + TAIL


def spectrum_macro(repo):
    src = os.path.join(repo, "geant4", "macros", "run_score_spectrum_kvp120.generated.mac")
    with open(src, encoding="utf-8") as fh:
        src_lines = [ln.rstrip("\n") for ln in fh]
    spec = [ln for ln in src_lines
            if ln.startswith(("/gps/ene/type", "/gps/hist/type", "/gps/hist/point", "/gps/hist/inter"))]
    if not any(ln.startswith("/gps/hist/point") for ln in spec):
        raise SystemExit(f"istogramma non trovato in {src}")
    note = [ln for ln in src_lines if "SpekPy" in ln][:1]
    head = ["# Validazione NIST, spettro 120 kVp copiato da " + os.path.basename(src)] + note + [
        "/control/getEnv G4BAD_NPRIM",
        "/control/getEnv G4BAD_OUT",
        "/control/getEnv G4BAD_OUT_INS",
        ""]
    return head + scoring_block() + ["/gps/particle gamma"] + spec + BEAM_GEOM + TAIL


def main(repo, outdir):
    os.makedirs(outdir, exist_ok=True)
    for name, lines in (("val_mono.mac", mono_macro()), ("val_kvp120.mac", spectrum_macro(repo))):
        path = os.path.join(outdir, name)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines))
        print(f"scritta {path} ({len(lines)} righe)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
