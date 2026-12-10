"""Matrice dei run della Fase 2 e preparazione della coda.

Blocchi (in ordine di esecuzione, prima i risultati principali):
- A_bassa: curva in energia, caso di riferimento (HAp 2,2 g/cm3, sfera 5 mm a 5 mm),
  griglia 1 mm, energie <= 200 keV, 4 materiali, 5e6 primari per lotto.
- B_50kV: spettro 50 kV, sfere 2/5/10 mm a 2/5/10 mm, 4 materiali, 5e6 primari;
  griglia 0,5 mm, 0,25 mm (lato 64 mm) per le sfere da 2 mm.
- C_densita: HAp 1,5 e 3,16 g/cm3 sul caso di riferimento con lo spettro (tessuto e
  ferro sono quelli del blocco B).
- A_alta: 300, 400, 662, 1250 keV, solo HAp e ferro, 2,5e7 primari per il 2%.
  2 e 6 MeV TAGLIATI (decisione del 04/12/2026, motivazione nel REGISTRO): si usano i
  valori NIST.
- D_penelope: controllo con Penelope sul caso di riferimento con lo spettro, 4 materiali.

Ogni configurazione ha 2 lotti. Nello stesso lotto i semi sono identici per tutti i
materiali (campionamento correlato), così il rapporto HAp/ferro converge prima.
"""
from __future__ import annotations

import json
from pathlib import Path

from .caso import NOTA, percorso_wsl, prepara
from .fantoccio import Geometria

ENERGIE_BASSE_KEV = [20, 30, 40, 50, 60, 80, 100, 150, 200]
ENERGIE_ALTE_KEV = [300, 400, 662, 1250]

HAP = ("HYDROXYAPATITE", 2.2)
MATERIALI = {
    "hap": HAP,
    "fe": ("FE_LOADED:1.0", -1),
    "tes": ("G4_WHITE_MATTER", -1),
    "acq": ("G4_WATER", -1),
}
SEMI = {l: (1000 + l, 2000 + l) for l in range(1, 9)}
LOTTI_BASE = (1, 2)
LOTTI_EXTRA = tuple(range(3, 9))   # revisione interna 08/12/2026
LOTTI_TUTTI = LOTTI_BASE + LOTTI_EXTRA
NPRIM_BASSA = 5_000_000
NPRIM_ALTA = 25_000_000
SPETTRO = NOTA / "dati" / "spettro_50kv.csv"


def _geo(sfera: float, distanza: float, voxel: float | None = None):
    if voxel is None:
        voxel = 0.25 if sfera == 2.0 else 0.5
    lato = 64.0 if voxel == 0.25 else 80.0
    return voxel, lato


def _job(blocco, tag, mat, sfera, distanza, voxel, lato, lotto, nprim,
         energia_kev=None, spettro=False, densita=None, fisica="livermore",
         inserto=None, spettro_csv=None):
    ins, dens = MATERIALI[mat] if inserto is None else (inserto, -1)
    return {
        "blocco": blocco, "tag": tag, "materiale": mat, "inserto": ins,
        "densita": dens if densita is None else densita,
        "sfera": sfera, "distanza": distanza, "voxel": voxel, "lato": lato,
        "energia_kev": energia_kev, "spettro": spettro, "fisica": fisica,
        "lotto": lotto, "semi": SEMI[lotto], "nprim": nprim,
        "dump": f"dose_l{lotto}.txt", "spettro_csv": spettro_csv,
    }


def matrice() -> list[dict]:
    j: list[dict] = []
    for e in ENERGIE_BASSE_KEV:
        for mat in MATERIALI:
            for l in LOTTI_BASE:
                j.append(_job("A_bassa", f"A_{e}keV_{mat}", mat, 5.0, 5.0, 1.0, 80.0,
                              l, NPRIM_BASSA, energia_kev=e))
    for s in (2.0, 5.0, 10.0):
        for d in (2.0, 5.0, 10.0):
            v, lato = _geo(s, d)
            for mat in MATERIALI:
                for l in LOTTI_BASE:
                    j.append(_job("B_50kV", f"B_s{s:g}_d{d:g}_{mat}", mat, s, d, v, lato,
                                  l, NPRIM_BASSA, spettro=True))
    for rho in (1.5, 3.16):
        for l in LOTTI_BASE:
            j.append(_job("C_densita", f"C_rho{rho:g}_hap", "hap", 5.0, 5.0, 0.5, 80.0,
                          l, NPRIM_BASSA, spettro=True, densita=rho))
    for e in ENERGIE_ALTE_KEV:
        for mat in ("hap", "fe"):
            for l in LOTTI_BASE:
                j.append(_job("A_alta", f"A_{e}keV_{mat}", mat, 5.0, 5.0, 1.0, 80.0,
                              l, NPRIM_ALTA, energia_kev=e))
    for mat in MATERIALI:
        for l in LOTTI_BASE:
            j.append(_job("D_penelope", f"D_pen_{mat}", mat, 5.0, 5.0, 0.5, 80.0,
                          l, NPRIM_BASSA, spettro=True, fisica="penelope"))
    return j


def matrice_revisione() -> list[dict]:
    """Run chiesti dalle revisioni interne del 08/12/2026 (vedi REGISTRO).

    - A_extra: lotti 3-8 della curva <= 200 keV, solo HAp e tessuto (il ferro a 1 mg/g
      coincide col tessuto entro l'1%, misurato sui lotti 1-2).
    - B_extra: lotti 3-8 dello scenario a 50 kV, HAp e tessuto.
    - E_materiali: caso di riferimento a 50 kV (5 mm a 5 mm), lotti 1-8: ferro 0,2 e
      10 mg/g, HAp 1,2 g/cm3.
    - F_spettro: stesso caso con spettri a energia media -20% e +20%, HAp e tessuto.
    """
    j: list[dict] = []
    for e in ENERGIE_BASSE_KEV:
        for mat in ("hap", "tes"):
            for l in LOTTI_EXTRA:
                j.append(_job("A_extra", f"A_{e}keV_{mat}", mat, 5.0, 5.0, 1.0, 80.0,
                              l, NPRIM_BASSA, energia_kev=e))
    for s in (2.0, 5.0, 10.0):
        for d in (2.0, 5.0, 10.0):
            v, lato = _geo(s, d)
            for mat in ("hap", "tes"):
                for l in LOTTI_EXTRA:
                    j.append(_job("B_extra", f"B_s{s:g}_d{d:g}_{mat}", mat, s, d, v, lato,
                                  l, NPRIM_BASSA, spettro=True))
    for tag, ins in (("E_fe0.2", "FE_LOADED:0.2"), ("E_fe10", "FE_LOADED:10")):
        for l in LOTTI_TUTTI:
            j.append(_job("E_materiali", tag, "fe", 5.0, 5.0, 0.5, 80.0, l, NPRIM_BASSA,
                          spettro=True, inserto=ins))
    for l in LOTTI_TUTTI:
        j.append(_job("E_materiali", "E_rho1.2_hap", "hap", 5.0, 5.0, 0.5, 80.0, l,
                      NPRIM_BASSA, spettro=True, densita=1.2))
    for nome in ("meno20", "piu20"):
        for mat in ("hap", "tes"):
            for l in LOTTI_TUTTI:
                j.append(_job("F_spettro", f"F_{nome}_{mat}", mat, 5.0, 5.0, 0.5, 80.0, l,
                              NPRIM_BASSA, spettro=True,
                              spettro_csv=NOTA / "dati" / f"spettro_{nome}.csv"))
    return j


def prepara_coda_revisione(radice: Path = NOTA / "runs" / "fase2") -> Path:
    """Come prepara_coda ma per matrice_revisione(); non ricrea le cartelle esistenti."""
    radice = Path(radice)
    righe = []
    for job in matrice_revisione():
        cartella = radice / job["tag"]
        if not (cartella / "run.mac").exists():
            g = Geometria(job["lato"], job["voxel"], 30.0, job["sfera"], job["distanza"])
            sp = job["spettro_csv"] or SPETTRO
            prepara(job["tag"], g, job["inserto"], job["densita"], energia_mev=None,
                    spettro_csv=sp, fisica=job["fisica"], radice=radice)
        righe.append("\t".join([percorso_wsl(cartella), str(job["nprim"]),
                                str(job["semi"][0]), str(job["semi"][1]), job["dump"]]))
    (radice / "coda_revisione.tsv").write_text("\n".join(righe) + "\n", encoding="utf-8",
                                               newline="\n")
    (radice / "matrice_revisione.json").write_text(
        json.dumps(matrice_revisione(), indent=1, default=str), encoding="utf-8")
    return radice / "coda_revisione.tsv"


def prepara_coda(radice: Path = NOTA / "runs" / "fase2") -> Path:
    """Prepara le cartelle dei casi (una per tag) e scrive coda.tsv per WSL."""
    radice = Path(radice)
    fatti = set()
    righe = []
    for job in matrice():
        cartella = radice / job["tag"]
        if job["tag"] not in fatti:
            g = Geometria(job["lato"], job["voxel"], 30.0, job["sfera"], job["distanza"])
            prepara(job["tag"], g, job["inserto"], job["densita"],
                    energia_mev=None if job["spettro"] else job["energia_kev"] / 1000.0,
                    spettro_csv=SPETTRO if job["spettro"] else None,
                    fisica=job["fisica"], radice=radice)
            fatti.add(job["tag"])
        righe.append("\t".join([percorso_wsl(cartella), str(job["nprim"]),
                                str(job["semi"][0]), str(job["semi"][1]), job["dump"]]))
    # newline="\n": su Windows write_text scriverebbe \r\n e in WSL i nomi dei dump
    # finirebbero con \r (successo il 04/12, run della prima coda).
    (radice / "coda.tsv").write_text("\n".join(righe) + "\n", encoding="utf-8", newline="\n")
    (radice / "matrice.json").write_text(json.dumps(matrice(), indent=1), encoding="utf-8")
    return radice / "coda.tsv"


if __name__ == "__main__":
    import sys
    print(prepara_coda_revisione() if sys.argv[1:] == ["revisione"] else prepara_coda())
