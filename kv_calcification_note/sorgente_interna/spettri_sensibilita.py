"""Spettri per la sensibilità allo spettro (revisione interna del 08/12/2026).

Energia media dopo 15 mm di PMMA spostata di circa -20% e +20% rispetto allo spettro
di riferimento (28,0 keV):
- basso: bersaglio W, kVp ridotto finché l'energia media dopo il PMMA scende a ~22,4 keV;
- alto:  W 50 kV con filtro di Al finché sale a ~33,6 keV.
Sono spettri di prova, non modelli della sonda. Lanciare in WSL (`g4bad`, SpekPy):
    python -I -m sorgente_interna.spettri_sensibilita <cartella dati>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import spekpy as sp

RIF_KEV = 28.0
PASSO = 0.5


def _emedia(kvp, al):
    s = sp.Spek(kvp=kvp, th=12.0, targ="W", dk=PASSO)
    if al > 0:
        s.filter("Al", al)
    t = sp.Spek(kvp=kvp, th=12.0, targ="W", dk=PASSO)
    if al > 0:
        t.filter("Al", al)
    t.filter("Perspex", 15.0)
    return s, float(t.get_emean())


def _bisezione(f, a, b, obiettivo, n=40):
    for _ in range(n):
        m = (a + b) / 2
        if (f(m) - obiettivo) * (f(a) - obiettivo) <= 0:
            b = m
        else:
            a = m
    return (a + b) / 2


def scrivi(cartella: Path, nome: str, kvp: float, al: float):
    s, e_dopo = _emedia(kvp, al)
    k, phi = s.get_spectrum(edges=False)
    k, phi = np.asarray(k), np.asarray(phi)
    tieni = phi > 0
    e, w = k[tieni] / 1000.0, phi[tieni] / phi[tieni].sum()
    p = cartella / f"spettro_{nome}.csv"
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"# W {kvp:.2f} kV, Al {al:.3f} mm; E media dopo 15 mm PMMA {e_dopo:.2f} keV "
                f"(riferimento {RIF_KEV} keV); spettro di sensibilita'\n")
        f.write("energia_mev,peso\n")
        for ei, wi in zip(e, w):
            f.write(f"{ei:.6f},{wi:.6e}\n")
    print(nome, f"kVp {kvp:.2f} Al {al:.3f} -> {e_dopo:.2f} keV", p)


def main(argv=None) -> int:
    cartella = Path((sys.argv[1:] if argv is None else argv)[0])
    kvp = _bisezione(lambda v: _emedia(v, 0.0)[1], 25.0, 50.0, 0.8 * RIF_KEV, n=20)
    scrivi(cartella, "meno20", kvp, 0.0)
    al = _bisezione(lambda a: _emedia(50.0, a)[1], 0.0, 5.0, 1.2 * RIF_KEV, n=20)
    scrivi(cartella, "piu20", 50.0, al)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
