"""Analisi della Fase 3: metriche per configurazione, confronto con NIST, soglie in energia.

Per ogni configurazione e lotto si legge la dose media in sfera, ombra e monte per ciascun
materiale dell'inserto. Le metriche del lotto sono:
- aumento    = D_sfera(HAp) / D_sfera(tessuto)        aumento locale di dose
- Y          = 1 - D_sfera(ferro) / D_sfera(HAp)       costo dello scambio con il ferro
- Y_tessuto  = 1 - D_sfera(tessuto) / D_sfera(HAp)     costo dello scambio con il tessuto
- ombra      = D_ombra(HAp) / D_ombra(tessuto)         dose a valle
- monte      = D_monte(HAp) / D_monte(tessuto)         controllo, atteso circa 1
Due lotti con semi diversi (uguali fra i materiali nello stesso lotto): valore = media dei
lotti, incertezza = semi-differenza (deviazione standard della media stimata da 2 lotti,
quindi grezza: va dichiarata così).

Y_NIST(E) = 1 - (mu_en/rho)_ferro / (mu_en/rho)_HAp alla sola energia primaria: ignora
l'indurimento dello spettro in PMMA e tessuto e l'autoschermatura della sfera, quindi è un
riferimento, non una previsione esatta.
"""
from __future__ import annotations

import csv
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from .caso import NOTA, leggi

sys.path.insert(0, str(NOTA / "validazione_nist" / "scripts"))
from nist_muen import Nist  # noqa: E402

RADICE = NOTA / "runs" / "fase2"
RISULTATI = NOTA / "sorgente_interna" / "risultati"
LOTTI = tuple(range(1, 9))   # 1-2 originali, 3-8 dalla revisione del 08/12


def trova_dump(cartella: Path, lotto: int) -> Path | None:
    """Il dump finale del lotto; tollera il CR finale nei nomi della prima coda."""
    pref = f"dose_l{lotto}.txt"
    for p in sorted(Path(cartella).iterdir()):
        if p.name.startswith(pref) and not p.name.endswith(".log") and p.stat().st_size > 0:
            return p
    return None


def media_e_sigma(valori) -> tuple[float, float]:
    v = np.asarray(valori, dtype=float)
    if v.size < 2:
        return float(v.mean()), float("nan")
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(v.size))


def metriche_lotto(d: dict) -> dict:
    """d[materiale][regione] -> metriche del lotto (solo quelle calcolabili)."""
    hap = d["hap"]
    m = {"Y": 1 - d["fe"]["sfera"] / hap["sfera"]} if "fe" in d else {}
    if "tes" in d:
        t = d["tes"]
        m |= {"aumento": hap["sfera"] / t["sfera"],
              "Y_tessuto": 1 - t["sfera"] / hap["sfera"],
              "ombra": hap["ombra"] / t["ombra"],
              "monte": hap["monte"] / t["monte"]}
    return m


def soglia_energia(e_kev, y, livello: float) -> float | None:
    """Prima energia (interpolata in log E) in cui Y, CON SEGNO, scende sotto `livello`.

    Sopra questa energia lo scambio calcio->ferro non sottostima più la dose di oltre
    `livello`. Non è un'energia oltre la quale |Y| resta piccolo: nel regime Compton Y
    diventa negativo (HAp ha Z/A minore), e va riportato a parte.
    """
    e = np.asarray(e_kev, dtype=float)
    a = np.asarray(y, dtype=float)
    for i in range(len(e) - 1):
        if a[i] >= livello > a[i + 1]:
            t = (a[i] - livello) / (a[i] - a[i + 1])
            return float(math.exp(math.log(e[i]) + t * (math.log(e[i + 1]) - math.log(e[i]))))
    return None


def incrocio_zero(e_kev, y) -> float | None:
    """Energia in cui Y cambia segno (da positivo a negativo)."""
    return soglia_energia(e_kev, y, 0.0)


@lru_cache(maxsize=1)
def _nist() -> Nist:
    return Nist(str(NOTA / "validazione_nist" / "nist" / "raw"))


def y_nist(e_mev: float) -> float:
    n = _nist()
    return 1 - n.muen("fe1", e_mev) / n.muen("hap", e_mev)


def dosi_configurazione(prefisso: str, materiali, radice: Path = RADICE) -> dict:
    """{lotto: {materiale: {regione: dose}}} per i lotti completi in tutti i materiali."""
    out = {}
    for l in LOTTI:
        dl = {}
        for mat in materiali:
            c = radice / f"{prefisso}_{mat}"
            p = trova_dump(c, l) if c.exists() else None
            if p is not None:
                dl[mat] = leggi(c, p)
        # dal 08/12 i lotti 3-8 non hanno il ferro: basta l'HAp più un altro materiale
        if "hap" in dl and len(dl) > 1:
            out[l] = dl
    return out


def riassumi(prefisso: str, materiali, radice: Path = RADICE) -> dict | None:
    lotti = dosi_configurazione(prefisso, materiali, radice)
    if not lotti:
        return None
    per_lotto = [metriche_lotto(d) for d in lotti.values()]
    r = {"configurazione": prefisso, "n_lotti": len(per_lotto)}
    chiavi = list(dict.fromkeys(k for m in per_lotto for k in m))
    for k in chiavi:
        r[k], r[k + "_sigma"] = media_e_sigma([m[k] for m in per_lotto if k in m])
        r[k + "_n"] = sum(k in m for m in per_lotto)
    return r


def scrivi_csv(righe: list[dict], percorso: Path) -> Path:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    chiavi = list(dict.fromkeys(k for r in righe for k in r))
    with open(percorso, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=chiavi)
        w.writeheader()
        w.writerows(righe)
    return percorso


def tabella_curva_energia(radice: Path = RADICE) -> list[dict]:
    from .coda import ENERGIE_ALTE_KEV, ENERGIE_BASSE_KEV, MATERIALI
    righe = []
    for e in ENERGIE_BASSE_KEV + ENERGIE_ALTE_KEV:
        mats = list(MATERIALI) if e in ENERGIE_BASSE_KEV else ["hap", "fe"]
        r = riassumi(f"A_{e}keV", mats, radice)
        if r:
            righe.append({"energia_kev": e, **r, "Y_nist": y_nist(e / 1000.0)})
    for e in (2000, 6000):   # tagliate dal Monte Carlo il 04/12: solo NIST
        righe.append({"energia_kev": e, "configurazione": "solo NIST", "n_lotti": 0,
                      "Y_nist": y_nist(e / 1000.0)})
    return righe


def tabella_50kv(radice: Path = RADICE) -> list[dict]:
    righe = []
    for s in (2, 5, 10):
        for d in (2, 5, 10):
            r = riassumi(f"B_s{s}_d{d}", ["hap", "fe", "tes"], radice)   # acqua tolta il 07/12
            if r:
                righe.append({"sfera_mm": s, "distanza_mm": d, **r})
    return righe


def main() -> int:
    curva = tabella_curva_energia()
    print(scrivi_csv(curva, RISULTATI / "curva_energia.csv"))
    mc = [r for r in curva if r["n_lotti"]]
    if mc:
        e = [r["energia_kev"] for r in mc]
        for liv in (0.05, 0.02):
            print(f"soglia Y<{liv:.0%}: MC {soglia_energia(e, [r['Y'] for r in mc], liv)} keV,"
                  f" NIST {soglia_energia(e, [r['Y_nist'] for r in mc], liv)} keV")
        print(f"incrocio dello zero: MC {incrocio_zero(e, [r['Y'] for r in mc])} keV, "
              f"NIST {incrocio_zero(e, [r['Y_nist'] for r in mc])} keV")
    b = tabella_50kv()
    if b:
        print(scrivi_csv(b, RISULTATI / "scenario_50kv.csv"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
