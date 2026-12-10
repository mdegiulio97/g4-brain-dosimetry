"""Coefficienti NIST (Hubbell & Seltzer, NISTIR 5632) per i mezzi della validazione.

Legge le tabelle HTML scaricate in ``nist/raw/`` (checksum in ``nist/SHA256SUMS``),
interpola in log-log e applica la regola delle miscele

    (mu_en/rho)_mix = sum_i w_i (mu_en/rho)_i

con le stesse frazioni in massa che usa G4BrainAtlasDose (MaterialFactory.cc e il
G4_WATER del database NIST di Geant4). Ai bordi di assorbimento (righe con energia
ripetuta) si usa il ramo sopra il bordo per energie maggiori del bordo.

Uso:  python -I nist_muen.py <cartella nist/raw>
"""
from __future__ import annotations

import math
import os
import re
import sys

# Frazioni in massa. Acqua: G4_WATER (H 0.111894, O 0.888106).
# Idrossiapatite: MaterialFactory.cc, buildHydroxyapatite (stechiometria 1004.61 g/mol).
# FE_LOADED:1.0 = acqua 0.999 + Fe 0.001 (MaterialFactory.cc, buildIronLoaded).
WATER = {"H": 0.111894, "O": 0.888106}
MEDIA = {
    "water": WATER,
    "hap": {"Ca": 0.39894, "P": 0.18499, "O": 0.41406, "H": 0.00201},
    "fe1": {"H": 0.999 * WATER["H"], "O": 0.999 * WATER["O"], "Fe": 0.001},
}
FILES = {"H": "z01.html", "O": "z08.html", "P": "z15.html", "Ca": "z20.html",
         "Fe": "z26.html", "water_table": "water.html"}

_NUM = re.compile(r"\d\.\d+E[-+]\d+")


def parse_table(path):
    """Righe (E [MeV], mu/rho [cm2/g], mu_en/rho [cm2/g]) nell'ordine del file."""
    rows = []
    with open(path, encoding="latin-1") as fh:
        for line in fh:
            nums = _NUM.findall(line)
            if len(nums) >= 3:
                rows.append(tuple(float(x) for x in nums[:3]))
    if not rows:
        raise ValueError(f"nessuna riga numerica in {path}")
    return rows


def interp(rows, e_mev, col):
    """Interpolazione log-log della colonna ``col`` (1 = mu/rho, 2 = mu_en/rho)."""
    for (e0, *v0), (e1, *v1) in zip(rows, rows[1:]):
        if e1 <= e0:          # riga di bordo: energia ripetuta, si salta il segmento nullo
            continue
        if e0 <= e_mev <= e1:
            y0, y1 = v0[col - 1], v1[col - 1]
            t = (math.log(e_mev) - math.log(e0)) / (math.log(e1) - math.log(e0))
            return math.exp(math.log(y0) + t * (math.log(y1) - math.log(y0)))
    raise ValueError(f"energia {e_mev} MeV fuori tabella")


class Nist:
    def __init__(self, raw_dir):
        self.tab = {k: parse_table(os.path.join(raw_dir, f)) for k, f in FILES.items()}

    def coef(self, medium, e_mev, col):
        comp = MEDIA[medium]
        return sum(w * interp(self.tab[el], e_mev, col) for el, w in comp.items())

    def muen(self, medium, e_mev):
        return self.coef(medium, e_mev, 2)

    def mu(self, medium, e_mev):
        return self.coef(medium, e_mev, 1)

    def water_table(self, e_mev, col):
        return interp(self.tab["water_table"], e_mev, col)


def main(raw_dir):
    n = Nist(raw_dir)
    print("Controllo regola delle miscele: acqua dagli elementi vs tabella NIST dell'acqua")
    for e in (0.03, 0.06, 0.08, 0.1, 0.15):
        a, b = n.muen("water", e), n.water_table(e, 2)
        print(f"  {e*1e3:5.0f} keV  mu_en/rho elementi {a:.5f}  tabella {b:.5f}  diff {100*(a/b-1):+.2f}%")
    print("\nmu_en/rho [cm2/g] e rapporto rispetto all'acqua")
    print(" E(keV)    acqua      HAp     HAp/acqua   Fe 1 mg/g   Fe/acqua")
    for e in (0.03, 0.06, 0.08, 0.1, 0.15):
        w, h, f = n.muen("water", e), n.muen("hap", e), n.muen("fe1", e)
        print(f" {e*1e3:5.0f}   {w:.5f}  {h:.5f}   {h/w:7.3f}    {f:.5f}   {f/w:7.4f}")


if __name__ == "__main__":
    main(sys.argv[1])
