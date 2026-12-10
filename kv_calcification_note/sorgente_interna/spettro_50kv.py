"""Spettro approssimato di una sorgente kV interna a 50 kV (stile INTRABEAM).

APPROSSIMAZIONE DICHIARATA: SpekPy non ha il bersaglio d'oro né la geometria della sonda.
Si usa un bersaglio di tungsteno a 50 kV senza filtro aggiunto. Dopo 15 mm di PMMA
(il raggio dell'applicatore da 3 cm) l'energia media vale circa 28,0 keV, dentro
l'intervallo 25,6–28,6 keV riportato per gli applicatori sferici da 1,5 a 5 cm
(Shamsabadi et al. 2020, Z Med Phys 30:60, doi:10.1016/j.zemedi.2019.08.002).
Il controllo è che l'energia media dopo il PMMA cada in quell'intervallo; un filtro
in alluminio la sposterebbe fuori, verso l'alto (verificato il 04/12/2026).

Lo spettro scritto è quello emesso dal punto, prima dell'applicatore: il PMMA lo
attraversa il Monte Carlo. Va lanciato nell'ambiente WSL `g4bad` (contiene SpekPy):
    python -I spettro_50kv.py <uscita.csv>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

KVP = 50.0
ANGOLO_ANODO_DEG = 12.0
INTERVALLO_PUBBLICATO_KEV = (25.6, 28.6)
AL_MM = 0.0
PMMA_MM = 15.0
PASSO_KEV = 0.5


def _spek(al_mm: float, pmma_mm: float = 0.0):
    import spekpy as sp
    s = sp.Spek(kvp=KVP, th=ANGOLO_ANODO_DEG, targ="W", dk=PASSO_KEV)
    if al_mm > 0:
        s.filter("Al", al_mm)
    if pmma_mm > 0:
        s.filter("Perspex", pmma_mm)
    return s


def energia_media_dopo_pmma(al_mm: float) -> float:
    return float(_spek(al_mm, PMMA_MM).get_emean())


def controlla_intervallo(al_mm: float = AL_MM) -> float:
    """Energia media dopo il PMMA; errore se fuori dall'intervallo pubblicato."""
    e = energia_media_dopo_pmma(al_mm)
    lo, hi = INTERVALLO_PUBBLICATO_KEV
    if not lo <= e <= hi:
        raise ValueError(f"energia media dopo PMMA {e:.2f} keV fuori da {lo}-{hi} keV")
    return e


def spettro_emesso(al_mm: float) -> tuple[np.ndarray, np.ndarray]:
    """(energie in MeV ai centri dei bin, pesi normalizzati), senza PMMA."""
    k, phi = _spek(al_mm).get_spectrum(edges=False)
    k, phi = np.asarray(k), np.asarray(phi)
    tieni = phi > 0
    return k[tieni] / 1000.0, phi[tieni] / phi[tieni].sum()


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    uscita = Path(argv[0])
    al = AL_MM
    e_dopo = controlla_intervallo(al)
    e, w = spettro_emesso(al)
    emedia_emesso = float((e * w).sum() * 1000)
    uscita.parent.mkdir(parents=True, exist_ok=True)
    with open(uscita, "w", encoding="utf-8") as f:
        f.write(f"# W {KVP:g} kV, anodo {ANGOLO_ANODO_DEG:g} gradi, Al {al:.3f} mm; "
                f"E media emessa {emedia_emesso:.2f} keV, dopo {PMMA_MM:g} mm PMMA "
                f"{e_dopo:.2f} keV (pubblicato {INTERVALLO_PUBBLICATO_KEV[0]}-"
                f"{INTERVALLO_PUBBLICATO_KEV[1]} keV)\n")
        f.write("energia_mev,peso\n")
        for ei, wi in zip(e, w):
            f.write(f"{ei:.6f},{wi:.6e}\n")
    print(f"Al = {al:.3f} mm, E media emessa = {emedia_emesso:.2f} keV -> {uscita}")
    return 0


def leggi(percorso: Path) -> tuple[np.ndarray, np.ndarray]:
    d = np.loadtxt(percorso, delimiter=",", comments="#", skiprows=2)
    return d[:, 0], d[:, 1]


if __name__ == "__main__":
    raise SystemExit(main())
