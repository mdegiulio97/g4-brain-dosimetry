"""Esporta le dosi regionali per lotto (sfera, ombra, monte) di tutti i run della fase 2.

Serve al deposito Zenodo: con questo CSV le tabelle e le soglie della nota si ricalcolano
senza i dump Geant4 (3,7 GB). Uso: python -m sorgente_interna.esporta_lotti
"""
from __future__ import annotations

from .analisi import LOTTI, RADICE, RISULTATI, scrivi_csv, trova_dump
from .caso import leggi


def righe() -> list[dict]:
    out = []
    for c in sorted(p for p in RADICE.iterdir() if p.is_dir() and p.name not in ("coda", "matrice")):
        for l in LOTTI:
            d = trova_dump(c, l)
            if d is None:
                continue
            try:
                r = leggi(c, d)
            except ValueError:   # marcatore "SALTATO" (acqua tolta da B e D il 07/12, vedi REGISTRO)
                continue
            out.append({"configurazione": c.name, "lotto": l, "seme1": 1000 + l, "seme2": 2000 + l,
                        "D_sfera": r["sfera"], "D_ombra": r["ombra"], "D_monte": r["monte"]})
    return out


if __name__ == "__main__":
    rr = righe()
    scrivi_csv(rr, RISULTATI / "dosi_per_lotto.csv")
    print(len(rr), "righe,", len({r["configurazione"] for r in rr}), "configurazioni")
