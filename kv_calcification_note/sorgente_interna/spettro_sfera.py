"""Verifica dello spostamento della soglia (REPORT, punto 1.2): spettro dei fotoni nella sfera.

Riusa i casi della curva in energia (runs/fase2/A_<E>keV_<mat>) senza toccarli: copia
fantoccio e mappa in runs/spettro/<E>_<mat>/ e scrive una macro con un solo bin che copre
la sfera (cubo di lato pari al diametro) e un cellFlux di fotoni per ogni banda di energia.

Uso:
  python -m sorgente_interna.spettro_sfera prepara   -> casi + runs/spettro/coda.tsv
  python -m sorgente_interna.spettro_sfera analizza  -> risultati/spettro_sfera.csv

Analisi: kerma pesato sullo spettro, Y_spettro = 1 - sum(phi E muen_fe) / sum(phi E muen_hap),
con lo spettro misurato nel tessuto (sfera assente) e nella sfera di HAp. Se Y_spettro
riproduce Y_MC, lo spostamento della soglia viene dall'energia dei fotoni che arrivano.
"""
from __future__ import annotations

import csv
import json
import shutil
import sys
from pathlib import Path

import numpy as np

from .analisi import _nist
from .caso import NOTA

FASE2 = NOTA / "runs" / "fase2"
RADICE = NOTA / "runs" / "spettro"
ENERGIE_KEV = (100, 150, 200)
MATERIALI = ("tes", "hap")
PASSO_KEV = 4
NPRIM = 5_000_000


def bande(e0_kev: int) -> list[tuple[float, float]]:
    """Bande da 1 keV a E0; l'ultima contiene il picco primario (E0 esatta)."""
    lim = list(range(0, e0_kev, PASSO_KEV)) + [e0_kev + 1]
    lim[0] = 1
    return list(zip(lim[:-1], lim[1:]))


def macro(e0_kev: int, centro_x: float, mezzo_lato: float) -> str:
    r = ["/control/getEnv G4BAD_NPRIM", "/control/getEnv G4BAD_OUT",
         "/control/getEnv G4BAD_SEED1", "/control/getEnv G4BAD_SEED2",
         "/random/setSeeds {G4BAD_SEED1} {G4BAD_SEED2}", "/run/initialize",
         "/score/create/boxMesh w", f"/score/mesh/boxSize {mezzo_lato} {mezzo_lato} {mezzo_lato} mm",
         "/score/mesh/nBin 1 1 1", f"/score/mesh/translate/xyz {centro_x} 0 0 mm"]
    for i, (a, b) in enumerate(bande(e0_kev)):
        r += [f"/score/quantity/cellFlux f{i:03d} percm2",
              f"/score/filter/particleWithKineticEnergy g{i:03d} {a} {b} keV gamma"]
    r += ["/score/close", "/gps/particle gamma", "/gps/pos/type Point", "/gps/pos/centre 0 0 0 mm",
          "/gps/ang/type iso", "/gps/ene/type Mono", f"/gps/ene/mono {e0_kev} keV",
          "/run/printProgress 1000000", "/run/beamOn {G4BAD_NPRIM}",
          "/score/dumpAllQuantitiesToFile w {G4BAD_OUT}", ""]
    return "\n".join(r)


def prepara() -> Path:
    righe = []
    for e in ENERGIE_KEV:
        for m in MATERIALI:
            src = FASE2 / f"A_{e}keV_{m}"
            geo = json.loads((src / "geometria.json").read_text(encoding="utf-8"))
            dst = RADICE / f"{e}_{m}"
            dst.mkdir(parents=True, exist_ok=True)
            for f in ("tissue_labels.mha", "material_map.csv", "geometria.json"):
                shutil.copy2(src / f, dst / f)
            wsl = "/mnt/c" + dst.as_posix()[2:]
            cfg = (src / "run.config").read_text(encoding="utf-8").replace(
                "/mnt/c" + src.as_posix()[2:], wsl)
            (dst / "run.config").write_text(cfg, encoding="utf-8", newline="\n")
            cx = geo["d_applicatore_mm"] / 2 + geo["distanza_mm"] + geo["d_sfera_mm"] / 2
            (dst / "run.mac").write_text(macro(e, cx, geo["d_sfera_mm"] / 2), encoding="utf-8", newline="\n")
            righe.append(f"{wsl}\t{NPRIM}\t7001\t8001\tspettro.txt")
    coda = RADICE / "coda.tsv"
    coda.write_text("\n".join(righe) + "\n", encoding="utf-8", newline="\n")
    return coda


def leggi_flussi(path: Path) -> dict[str, float]:
    """dumpAllQuantitiesToFile: blocchi '# primitive scorer: fNNN' seguiti da 'i,j,k,valore[,...]'."""
    out, nome = {}, None
    for riga in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if riga.startswith("# primitive scorer"):
            nome = riga.split(":")[-1].strip()
        elif riga and not riga.startswith("#") and nome:
            out[nome] = float(riga.split(",")[3])
    return out


def analizza() -> Path:
    n = _nist()
    righe = []
    for e in ENERGIE_KEV:
        b = bande(e)
        centri = np.array([e if i == len(b) - 1 else (a + c) / 2 for i, (a, c) in enumerate(b)], float)
        muen = {k: np.array([n.muen(k, x / 1000) for x in centri]) for k in ("hap", "fe1")}
        riga = {"energia_kev": e, "Y_nist_primaria": 1 - n.muen("fe1", e / 1000) / n.muen("hap", e / 1000)}
        for m in MATERIALI:
            fl = leggi_flussi(RADICE / f"{e}_{m}" / "spettro.txt")
            phi = np.array([fl.get(f"f{i:03d}", 0.0) for i in range(len(b))])
            psi = phi * centri
            riga[f"frazione_primari_{m}"] = phi[-1] / phi.sum()
            riga[f"E_media_kev_{m}"] = psi.sum() / phi.sum()
            riga[f"Y_spettro_{m}"] = 1 - (psi * muen["fe1"]).sum() / (psi * muen["hap"]).sum()
            np.savetxt(RADICE / f"{e}_{m}" / "spettro.csv", np.c_[centri, phi], delimiter=",",
                       header="energia_kev,fluenza_cm-2", comments="")
        righe.append(riga)
    out = NOTA / "sorgente_interna" / "risultati" / "spettro_sfera.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(righe[0]))
        w.writeheader()
        w.writerows(righe)
    return out


if __name__ == "__main__":
    print({"prepara": prepara, "analizza": analizza}[sys.argv[1]]())
