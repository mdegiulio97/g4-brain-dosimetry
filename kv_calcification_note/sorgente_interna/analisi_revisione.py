"""Analisi dei run di revisione (08-10/12), sempre con tutti i lotti disponibili (fino a 8).

Grandezze per lotto (stessi semi fra i materiali dello stesso lotto, quindi rapporti appaiati):
- E_ombra(X) = D_ombra(X) / D_ombra(HAp) - 1: errore sulla dose a valle se la calcificazione
  (HAp) viene pianificata come X (tessuto o ferro).
- Y(X)       = 1 - D_sfera(X) / D_sfera(HAp): errore sulla dose locale.
Valore = media dei lotti, incertezza = deviazione standard della media (ddof=1).

Blocchi:
- scenario a 50 kV (B_s*_d*): E_ombra del tessuto e del ferro 1 mg/g;
- materiali (E_*): ferro 0,2 e 10 mg/g, HAp a 1,2 g/cm3, confrontati con B_s5_d5_hap/_tes;
- spettro (F_*): energia media -20% e +20%, confrontati con lo spettro nominale (B_s5_d5);
- soglie della curva in energia con bootstrap sui lotti (ricampionamento con reinserimento).
"""
from __future__ import annotations

import math

import numpy as np

from .analisi import LOTTI, RADICE, RISULTATI, scrivi_csv, soglia_energia, trova_dump
from .caso import leggi


def dosi(cartella: str) -> dict[int, dict]:
    c = RADICE / cartella
    out = {}
    for l in LOTTI:
        p = trova_dump(c, l) if c.exists() else None
        if p is not None:
            out[l] = leggi(c, p)
    return out


def ms(v) -> tuple[float, float, int]:
    a = np.asarray(v, float)
    return float(a.mean()), float(a.std(ddof=1) / math.sqrt(a.size)) if a.size > 1 else float("nan"), int(a.size)


def confronto(rif: str, alt: str) -> dict:
    """E_ombra e Y di `alt` rispetto a `rif` (HAp), sui lotti comuni."""
    a, b = dosi(rif), dosi(alt)
    comuni = sorted(set(a) & set(b))
    eo = [b[l]["ombra"] / a[l]["ombra"] - 1 for l in comuni]
    y = [1 - b[l]["sfera"] / a[l]["sfera"] for l in comuni]
    mo = [b[l]["monte"] / a[l]["monte"] - 1 for l in comuni]
    r = {}
    for k, v in (("E_ombra", eo), ("Y", y), ("monte", mo)):
        r[k], r[k + "_sigma"], r["n_lotti"] = ms(v)
    return r


def tabella_50kv() -> list[dict]:
    righe = []
    for s in (2, 5, 10):
        for d in (2, 5, 10):
            for mat in ("tes", "fe"):
                r = confronto(f"B_s{s}_d{d}_hap", f"B_s{s}_d{d}_{mat}")
                righe.append({"sfera_mm": s, "distanza_mm": d, "pianificato_come": mat, **r})
    return righe


def tabella_materiali() -> list[dict]:
    casi = [("ferro 1 mg/g (nominale)", "B_s5_d5_hap", "B_s5_d5_fe"),
            ("ferro 0,2 mg/g", "B_s5_d5_hap", "E_fe0.2"),
            ("ferro 10 mg/g", "B_s5_d5_hap", "E_fe10"),
            ("tessuto (nominale)", "B_s5_d5_hap", "B_s5_d5_tes"),
            ("tessuto vs HAp 1,2 g/cm3", "E_rho1.2_hap", "B_s5_d5_tes")]
    return [{"caso": n, "rif": a, "alt": b, **confronto(a, b)} for n, a, b in casi]


def tabella_spettro() -> list[dict]:
    casi = [("nominale", "B_s5_d5"), ("energia media -20%", "F_meno20"),
            ("energia media +20%", "F_piu20")]
    return [{"spettro": n, **confronto(f"{p}_hap", f"{p}_tes")} for n, p in casi]


def bootstrap_soglie(n_boot: int = 2000, seme: int = 12345) -> list[dict]:
    from .coda import ENERGIE_BASSE_KEV, ENERGIE_ALTE_KEV
    energie = ENERGIE_BASSE_KEV + ENERGIE_ALTE_KEV
    # matrice energie x lotti di D_fe/D_hap (sfera), solo lotti presenti per entrambi
    tab = []
    for e in energie:
        h, f = dosi(f"A_{e}keV_hap"), dosi(f"A_{e}keV_fe")
        tab.append({l: f[l]["sfera"] / h[l]["sfera"] for l in sorted(set(h) & set(f))})
    rng = np.random.default_rng(seme)
    out = []
    for liv in (0.05, 0.02, 0.0):
        vals = []
        for _ in range(n_boot):
            y = []
            for t in tab:
                k = list(t.values())
                y.append(1 - float(np.mean(rng.choice(k, size=len(k), replace=True))))
            s = soglia_energia(energie, y, liv)
            if s is not None:
                vals.append(s)
        y0 = [1 - float(np.mean(list(t.values()))) for t in tab]
        v = np.array(vals)
        out.append({"livello_Y": liv, "soglia_kev": soglia_energia(energie, y0, liv),
                    "p2.5": float(np.percentile(v, 2.5)), "p97.5": float(np.percentile(v, 97.5)),
                    "frazione_trovata": len(vals) / n_boot,
                    "lotti_min": min(len(t) for t in tab)})
    return out


def main() -> int:
    for nome, righe in (("revisione_50kv_ombra.csv", tabella_50kv()),
                        ("revisione_materiali.csv", tabella_materiali()),
                        ("revisione_spettro.csv", tabella_spettro()),
                        ("revisione_soglie_bootstrap.csv", bootstrap_soglie())):
        print(scrivi_csv(righe, RISULTATI / nome))
        for r in righe:
            print("  ", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
