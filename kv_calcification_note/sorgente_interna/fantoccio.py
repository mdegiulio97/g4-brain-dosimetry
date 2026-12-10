"""Fantoccio a voxel per la sorgente kV interna (design del 19/10/2026, approvato il 04/12).

Un cubo di sostanza bianca con al centro un applicatore sferico di PMMA (la sorgente
puntiforme sta nel suo centro, cioè nell'origine) e una sfera-inserto lungo +x.
La sfera è a `distanza_mm` dalla superficie dell'applicatore, misurata fino al bordo
vicino della sfera.

Convenzioni (le stesse del repository G4BrainAtlasDose, usato in sola lettura):
- etichette indicizzate [ix, iy, iz], .mha X-fastest, scritto con
  `g4brainatlasdose.metaimage_io.write_metaimage`;
- direzione identità: l'asse x del volume coincide con l'asse x di Geant4;
- griglia di passo uniforme, centrata nell'origine.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "python"))
from g4brainatlasdose.metaimage_io import write_metaimage  # noqa: E402

LABEL_TESSUTO = 1
LABEL_APPLICATORE = 2
LABEL_SFERA = 3

TESSUTO_ID = "G4_WHITE_MATTER"      # Woodard & White, densità di default 1,041
APPLICATORE_ID = "G4_PLEXIGLASS"    # PMMA NIST, 1,19 g/cm3

SPESSORE_GUSCIO_MM = 2.0            # ombra a valle e controllo a monte


@dataclass(frozen=True)
class Geometria:
    lato_mm: float
    voxel_mm: float
    d_applicatore_mm: float
    d_sfera_mm: float
    distanza_mm: float

    def __post_init__(self):
        if self.d_sfera_mm / self.voxel_mm < 3:
            raise ValueError("la sfera deve valere almeno 3 voxel di diametro")
        estremo = (self.d_applicatore_mm / 2 + self.distanza_mm + self.d_sfera_mm
                   + SPESSORE_GUSCIO_MM)
        if estremo >= self.lato_mm / 2:
            raise ValueError("sfera o guscio d'ombra fuori dal fantoccio")

    @property
    def n(self) -> int:
        return int(round(self.lato_mm / self.voxel_mm))

    @property
    def x_centro_sfera_mm(self) -> float:
        return self.d_applicatore_mm / 2 + self.distanza_mm + self.d_sfera_mm / 2

    @property
    def offset_mm(self) -> float:
        """Coordinata del centro del voxel 0 (uguale sui tre assi)."""
        return -(self.n - 1) / 2 * self.voxel_mm

    def centri_mm(self, idx: np.ndarray) -> np.ndarray:
        """Indici (N,3) -> coordinate dei centri dei voxel in mm."""
        return self.offset_mm + np.asarray(idx, dtype=float) * self.voxel_mm


def _coordinate(g: Geometria):
    c = g.offset_mm + np.arange(g.n) * g.voxel_mm
    return np.meshgrid(c, c, c, indexing="ij", sparse=True)


def costruisci_etichette(g: Geometria) -> np.ndarray:
    x, y, z = _coordinate(g)
    lab = np.full((g.n, g.n, g.n), LABEL_TESSUTO, dtype=np.int16)
    lab[x ** 2 + y ** 2 + z ** 2 <= (g.d_applicatore_mm / 2) ** 2] = LABEL_APPLICATORE
    lab[(x - g.x_centro_sfera_mm) ** 2 + y ** 2 + z ** 2
        <= (g.d_sfera_mm / 2) ** 2] = LABEL_SFERA
    return lab


def maschere_analisi(g: Geometria) -> dict[str, np.ndarray]:
    """Sfera, ombra a valle e controllo a monte.

    Ombra e monte sono gusci di `SPESSORE_GUSCIO_MM` lungo x, dentro il cilindro
    del raggio della sfera: subito dietro il bordo lontano e subito prima del
    bordo vicino, nel tessuto.
    """
    x, y, z = _coordinate(g)
    r = g.d_sfera_mm / 2
    xc = g.x_centro_sfera_mm
    rho2 = y ** 2 + z ** 2
    sfera = (x - xc) ** 2 + rho2 <= r ** 2
    nel_cilindro = np.broadcast_to(rho2 <= r ** 2, sfera.shape)
    xx = np.broadcast_to(x, sfera.shape)
    ombra = nel_cilindro & ~sfera & (xx > xc) & (xx <= xc + r + SPESSORE_GUSCIO_MM)
    monte = (nel_cilindro & ~sfera & (xx < xc)
             & (xx >= xc - r - SPESSORE_GUSCIO_MM)
             & (xx ** 2 + rho2 > (g.d_applicatore_mm / 2) ** 2))
    return {"sfera": sfera, "ombra": ombra, "monte": monte}


def mappa_materiali(inserto_id: str, densita_inserto: float):
    """Righe (label, material_id, densità, descrizione).

    Densità <= 0 lascia quella di default del materiale: per il tessuto si usa
    così lo stesso G4Material anche quando l'inserto è tessuto.
    """
    return [
        (LABEL_TESSUTO, TESSUTO_ID, -1, "sostanza bianca (Woodard & White)"),
        (LABEL_APPLICATORE, APPLICATORE_ID, -1, "applicatore PMMA"),
        (LABEL_SFERA, inserto_id, densita_inserto, f"inserto: {inserto_id}"),
    ]


def scrivi(g: Geometria, inserto_id: str, densita_inserto: float, cartella: Path) -> dict:
    """Scrive tissue_labels.mha, material_map.csv e geometria.json; ritorna i percorsi."""
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    lab = costruisci_etichette(g)
    s = g.voxel_mm
    mha = cartella / "tissue_labels.mha"
    write_metaimage(mha, lab, (s, s, s), (g.offset_mm,) * 3, np.eye(3))
    csv_path = cartella / "material_map.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label", "material_id", "density_g_cm3", "description"])
        w.writerows(mappa_materiali(inserto_id, densita_inserto))
    meta = asdict(g) | {"inserto_id": inserto_id, "densita_inserto": densita_inserto,
                        "n": g.n, "n_voxel_sfera": int((lab == LABEL_SFERA).sum())}
    (cartella / "geometria.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return {"mha": mha, "csv": csv_path}


def finestra_scoring(g: Geometria, margine_mm: float = 1.0):
    """Mesh di scoring allineata ai voxel attorno a sfera, ombra e monte.

    Ritorna (centro_mm (3,), n_bin (3,), slice di indici del fantoccio).
    """
    r = g.d_sfera_mm / 2
    xc = g.x_centro_sfera_mm
    lo = np.array([xc - r - SPESSORE_GUSCIO_MM - margine_mm, -r - margine_mm, -r - margine_mm])
    hi = np.array([xc + r + SPESSORE_GUSCIO_MM + margine_mm, r + margine_mm, r + margine_mm])
    i0 = np.floor((lo - g.offset_mm) / g.voxel_mm + 0.5).astype(int)
    i1 = np.ceil((hi - g.offset_mm) / g.voxel_mm - 0.5).astype(int) + 1
    i0 = np.clip(i0, 0, g.n)
    i1 = np.clip(i1, 0, g.n)
    nbin = i1 - i0
    centro = g.offset_mm + (i0 + i1 - 1) / 2 * g.voxel_mm
    return centro, nbin, tuple(slice(a, b) for a, b in zip(i0, i1))


def rapporto_voxel(g: Geometria) -> float:
    return g.d_sfera_mm / g.voxel_mm


if __name__ == "__main__":  # pragma: no cover
    g = Geometria(80.0, 0.5, 30.0, 5.0, 5.0)
    print(g.n, rapporto_voxel(g), math.isclose(g.x_centro_sfera_mm, 22.5))
