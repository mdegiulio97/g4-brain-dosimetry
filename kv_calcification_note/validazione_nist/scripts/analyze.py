"""Analisi della validazione NIST.

Per ogni simulazione legge, nel voxel centrale dell'inserto (in equilibrio delle
particelle cariche), la dose D_MC e lo spettro di fluenza dei fotoni Phi(E), e
calcola la dose che i coefficienti NIST predicono da quello stesso spettro:

    D_NIST = sum_k Phi_k * E_k * (mu_en/rho)_mezzo(E_k)

Il rapporto R = D_MC / D_NIST verifica l'assorbimento di energia del codice contro
NIST indipendentemente dallo scattering (lo spettro e' quello simulato). Per le
coppie inserto/acqua alla stessa sonda scompone il rapporto di dose:

    D_ins/D_acqua = M * F
    M = sum Phi_acqua E mu_en,ins / sum Phi_acqua E mu_en,acqua   (fattore di materiale)
    F = D_ins / sum Phi_acqua E mu_en,ins                         (fattore di fluenza:
                                                                  l'inserto modifica lo spettro)

Nomi delle simulazioni: <sonda>_<mezzo>_<fisica>_b<lotto>, per esempio p060_hap22_liv_b1.

Uso:  python -I analyze.py <cartella runs/dumps> <cartella nist/raw> <cartella risultati>
"""
from __future__ import annotations

import csv
import math
import os
import re
import statistics as st
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nist_muen import Nist  # noqa: E402

GY_PER_MEV_PER_G = 1.602176634e-10
TAG = re.compile(r"^(?P<probe>p060|p100|p150|kvp)_(?P<med>water|hap15|hap22|hap316|fe1)"
                 r"_(?P<phys>liv|pen)_b(?P<batch>\d+)$")
NIST_MEDIUM = {"water": "water", "hap15": "hap", "hap22": "hap", "hap316": "hap", "fe1": "fe1"}
PROBE_LABEL = {"p060": "60 keV", "p100": "100 keV", "p150": "150 keV", "kvp": "120 kVp"}
MED_LABEL = {"water": "acqua", "hap15": "HAp 1.5", "hap22": "HAp 2.2", "hap316": "HAp 3.16",
             "fe1": "Fe 1 mg/g"}
# Primari per simulazione (da scripts/run_validation.sh): i dump sono somme, non medie,
# quindi i rapporti fra simulazioni diverse vanno normalizzati per primario.
NPRIM = {("water", "liv"): 6e6, ("fe1", "liv"): 6e6, ("hap15", "liv"): 3e6, ("hap22", "liv"): 3e6,
         ("hap316", "liv"): 3e6, ("water", "pen"): 3e6, ("hap22", "pen"): 1.5e6}
# Rapporti dell'inserto intero gia' riportati in G4BrainAtlasDose reports/kv_mc/REPORT.md.
REPORTED = {("p060", "hap15"): 4.456, ("p060", "hap22"): 3.620, ("p060", "hap316"): 2.850,
            ("p060", "fe1"): 1.030, ("p100", "hap15"): 3.102, ("p100", "hap22"): 2.795,
            ("p100", "hap316"): 2.473, ("p100", "fe1"): 1.008, ("p150", "hap15"): 1.923,
            ("p150", "hap22"): 1.822, ("p150", "hap316"): 1.722, ("p150", "fe1"): 1.007,
            ("kvp", "hap15"): 3.896, ("kvp", "hap22"): 3.141, ("kvp", "hap316"): 2.507,
            ("kvp", "fe1"): 1.043}


def read_dump(path):
    """{quantita': (somma, somma dei quadrati, ingressi)} da un dumpAllQuantitiesToFile."""
    out, name = {}, None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("# primitive scorer name:"):
                name = line.split(":", 1)[1].strip()
            elif line and not line.startswith("#") and name:
                p = line.split(",")
                out[name] = (float(p[3]), float(p[4]), int(float(p[5])))
    return out


def rel_err(s, s2, n):
    if n < 2 or s <= 0:
        return float("nan")
    return math.sqrt(max(n * s2 - s * s, 0.0) / (n - 1)) / s


def nist_dose(q, nist, medium, muen_cache):
    tot = 0.0
    for k in range(1, 151):
        phi = q[f"phi{k:03d}"][0]
        if phi:
            if (medium, k) not in muen_cache:
                muen_cache[(medium, k)] = nist.muen(medium, k * 1e-3)
            tot += phi * (k * 1e-3) * muen_cache[(medium, k)]
    return tot * GY_PER_MEV_PER_G


def main(dumps, raw, outdir):
    nist, cache = Nist(raw), {}
    runs = {}
    for fn in sorted(os.listdir(dumps)):
        if not fn.endswith("_v.txt"):
            continue
        tag = fn[:-6]
        m = TAG.match(tag)
        if not m:
            continue
        v = read_dump(os.path.join(dumps, fn))
        ins = read_dump(os.path.join(dumps, tag + "_ins.txt"))
        med = NIST_MEDIUM[m["med"]]
        n = NPRIM[(m["med"], m["phys"])]
        d_mc = v["dose"][0] / n
        d_nist = nist_dose(v, nist, med, cache) / n
        runs[tag] = dict(m.groupdict(), d_mc=d_mc, d_nist=d_nist, R=d_mc / d_nist,
                         rel=rel_err(*v["dose"]), d_ins=ins["dose"][0] / n, v=v, n=n,
                         over=v["phiover"][0])

    # 1) R = D_MC / D_NIST per sonda, mezzo e fisica (media sui lotti +- errore standard).
    groups = defaultdict(list)
    for r in runs.values():
        groups[(r["probe"], r["med"], r["phys"])].append(r)
    rows = []
    for (probe, med, phys), lst in sorted(groups.items()):
        Rs = [r["R"] for r in lst]
        sem = st.stdev(Rs) / math.sqrt(len(Rs)) if len(Rs) > 1 else lst[0]["R"] * lst[0]["rel"]
        rows.append(dict(sonda=PROBE_LABEL[probe], mezzo=MED_LABEL[med], fisica=phys,
                         lotti=len(Rs), R=st.mean(Rs), R_sem=sem,
                         fluenza_oltre_150keV=sum(r["over"] for r in lst)))

    # 2) Rapporti inserto/acqua per lotto: inserto intero (confronto con il report) e
    #    scomposizione M x F nel voxel centrale.
    ratio_rows = []
    for (probe, med, phys), lst in sorted(groups.items()):
        if med == "water":
            continue
        pairs = []
        for r in lst:
            w = runs.get(f"{probe}_water_{phys}_b{r['batch']}")
            if not w:
                continue
            medium = NIST_MEDIUM[med]
            num_w = nist_dose(w["v"], nist, medium, cache) / w["n"]  # Phi_acqua x mu_en,ins, per primario
            M = num_w / w["d_nist"]
            F = r["d_mc"] / num_w
            pairs.append((r["d_ins"] / w["d_ins"], r["d_mc"] / w["d_mc"], M, F))
        if not pairs:
            continue
        cols = list(zip(*pairs))

        def ms(x):
            return st.mean(x), (st.stdev(x) / math.sqrt(len(x)) if len(x) > 1 else float("nan"))
        ins_m, ins_s = ms(cols[0]); vox_m, vox_s = ms(cols[1]); M_m, _ = ms(cols[2]); F_m, _ = ms(cols[3])
        rep = REPORTED.get((probe, med))
        ratio_rows.append(dict(sonda=PROBE_LABEL[probe], mezzo=MED_LABEL[med], fisica=phys,
                               lotti=len(pairs), rapporto_inserto=ins_m, rapporto_inserto_sem=ins_s,
                               riportato=rep if rep else "",
                               scarto_vs_riportato_pct=(100 * (ins_m / rep - 1)) if rep else "",
                               rapporto_voxel=vox_m, rapporto_voxel_sem=vox_s,
                               fattore_materiale_M=M_m, fattore_fluenza_F=F_m))

    os.makedirs(outdir, exist_ok=True)
    for name, data in (("validazione_R.csv", rows), ("rapporti_inserto.csv", ratio_rows)):
        if data:
            with open(os.path.join(outdir, name), "w", newline="", encoding="utf-8") as fh:
                wr = csv.DictWriter(fh, fieldnames=list(data[0]))
                wr.writeheader()
                wr.writerows(data)

    print("R = D_MC / D_NIST nel voxel centrale (atteso 1)")
    for r in rows:
        print(f"  {r['sonda']:>8} {r['mezzo']:>10} {r['fisica']}  n={r['lotti']}  "
              f"R = {r['R']:.4f} +- {r['R_sem']:.4f}   fluenza >150 keV: {r['fluenza_oltre_150keV']:.3g}")
    print("\nRapporto di dose inserto/acqua (inserto intero) e scomposizione nel voxel centrale")
    for r in ratio_rows:
        rep = f"riportato {r['riportato']:.3f} ({r['scarto_vs_riportato_pct']:+.1f}%)" if r["riportato"] else ""
        print(f"  {r['sonda']:>8} {r['mezzo']:>10} {r['fisica']}  inserto {r['rapporto_inserto']:.3f}"
              f" +- {r['rapporto_inserto_sem']:.3f}  {rep}  | voxel {r['rapporto_voxel']:.3f} = "
              f"M {r['fattore_materiale_M']:.3f} x F {r['fattore_fluenza_F']:.3f}")
    return runs


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
