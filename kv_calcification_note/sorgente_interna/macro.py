"""Macro Geant4 e configurazione di run per la sorgente interna.

Sorgente: fotoni da un punto nell'origine (centro dell'applicatore), emissione isotropa,
monoenergetica o con uno spettro a istogramma. Scoring: mesh della dose allineata ai voxel
del fantoccio, nella finestra di `fantoccio.finestra_scoring`. Il dump scrive somma,
somma dei quadrati ed eventi per cella (formato letto da `scripts/g4score_io.py`).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .fantoccio import Geometria, finestra_scoring


def macro_sorgente(g: Geometria, energia_mev: float | None = None,
                spettro: tuple[np.ndarray, np.ndarray] | None = None) -> str:
    if (energia_mev is None) == (spettro is None):
        raise ValueError("serve un'energia oppure uno spettro, non entrambi")
    centro, nbin, _ = finestra_scoring(g)
    meta = nbin * g.voxel_mm / 2
    r = [
        "# Sorgente kV interna: macro generata da sorgente_interna/macro.py.",
        "/control/getEnv G4BAD_NPRIM",
        "/control/getEnv G4BAD_OUT",
        "/control/getEnv G4BAD_SEED1",
        "/control/getEnv G4BAD_SEED2",
        "/random/setSeeds {G4BAD_SEED1} {G4BAD_SEED2}",
        "",
        "/run/initialize",
        "",
        "/score/create/boxMesh w",
        f"/score/mesh/boxSize {meta[0]:.4f} {meta[1]:.4f} {meta[2]:.4f} mm",
        f"/score/mesh/nBin {nbin[0]} {nbin[1]} {nbin[2]}",
        f"/score/mesh/translate/xyz {centro[0]:.4f} {centro[1]:.4f} {centro[2]:.4f} mm",
        "/score/quantity/doseDeposit dose Gy",
        "/score/close",
        "",
        "/gps/particle gamma",
        "/gps/pos/type Point",
        "/gps/pos/centre 0 0 0 mm",
        "/gps/ang/type iso",
    ]
    if energia_mev is not None:
        r += ["/gps/ene/type Mono", f"/gps/ene/mono {energia_mev:g} MeV"]
    else:
        e, w = (np.asarray(a, dtype=float) for a in spettro)
        w = w / w.sum()
        r += ["/gps/ene/type Arb", "/gps/hist/type arb"]
        r += [f"/gps/hist/point {ei:.6f} {wi:.6e}" for ei, wi in zip(e, w)]
        r += ["/gps/hist/inter Lin"]
    r += [
        "",
        "/run/printProgress 1000000",
        "/run/beamOn {G4BAD_NPRIM}",
        "",
        "/score/dumpQuantityToFile w dose {G4BAD_OUT}",
        "",
    ]
    return "\n".join(r)


def scrivi_config(percorso: Path, mha: Path, csv_path: Path,
                  fisica: str = "livermore", cut_mm: float = 0.1) -> Path:
    percorso = Path(percorso)
    percorso.parent.mkdir(parents=True, exist_ok=True)
    percorso.write_text(
        "geometry = voxel_phantom\n"
        f"tissue_labels_mha = {mha}\n"
        f"material_map_csv = {csv_path}\n"
        f"em_physics = {fisica}\n"
        f"production_cut_mm = {cut_mm}\n",
        encoding="utf-8",
    )
    return percorso
