"""Figure v2 (impostazione sull'ombra, 8 lotti). PNG 300 dpi in figure/v2/ con INDICE.md.

Le figure v1 (figure.py, figure/*.png) restano com'erano.
"""
from __future__ import annotations

import numpy as np

from .analisi import RISULTATI, y_nist
from .figure import COL, FIG, GRIGIO, MARK, TECNICHE, TESTO, _leggi_csv, fig_geometria, fig_mni, plt

OUT = FIG / "v2"


def fig_curva(curva: list[dict], soglie: list[dict], out):
    mc = [r for r in curva if r.get("n_lotti") and isinstance(r.get("ombra"), float)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.6, 3.2))
    # (a) errore a valle
    x = np.array([r["energia_kev"] for r in mc])
    o = np.array([r["ombra"] for r in mc]); so = np.array([r["ombra_sigma"] for r in mc])
    a.errorbar(x, (1 / o - 1) * 100, yerr=so / o**2 * 100, fmt="o-", ms=5, lw=2, color=COL[0],
               capsize=2)
    a.axhline(0, color=GRIGIO, lw=0.8)
    a.set_xscale("log"); a.set_xlabel("Energia del fotone (keV)")
    a.set_ylabel("E_ombra (%)")
    a.set_title("a) Sovrastima a valle se l'HAp è tessuto", fontsize=8.5, color=TESTO)
    # (b) dose locale persa, ferro
    e = np.geomspace(0.015, 2.0, 300)
    b.plot(e * 1000, [y_nist(v) * 100 for v in e], color=GRIGIO, lw=2, label="NIST, sola primaria")
    my = [r for r in curva if r.get("n_lotti") and isinstance(r.get("Y"), float)]
    b.errorbar([r["energia_kev"] for r in my], [r["Y"] * 100 for r in my],
               yerr=[r["Y_sigma"] * 100 for r in my], fmt="o", ms=5, color=COL[0], capsize=2,
               label="Monte Carlo")
    s5 = next(s for s in soglie if s["livello_Y"] == 0.05)
    b.axvspan(s5["p2.5"], s5["p97.5"], color=COL[1], alpha=0.25, lw=0)
    b.text(s5["soglia_kev"] * 1.08, 70, f"Y < 5%:\n{s5['soglia_kev']:.0f} keV", fontsize=7, color=TESTO)
    for et, nome, _ in TECNICHE[:3]:
        b.axvline(et * 1000, color="#cccccc", lw=0.8, zorder=0)
    b.axhline(0, color=GRIGIO, lw=0.8)
    b.set_xscale("log"); b.set_ylim(-20, 100); b.set_xlabel("Energia del fotone (keV)")
    b.set_ylabel("Y = 1 − D_ferro / D_HAp (%)")
    b.set_title("b) Dose persa nella calcificazione", fontsize=8.5, color=TESTO)
    b.legend(frameon=False, fontsize=7, loc="lower left")
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def fig_50kv(righe: list[dict], out):
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    for i, s in enumerate((2, 5, 10)):
        rr = sorted([r for r in righe if r["sfera_mm"] == s and r["pianificato_come"] == "tes"],
                    key=lambda r: r["distanza_mm"])
        x = [r["distanza_mm"] for r in rr]; y = [r["E_ombra"] * 100 for r in rr]
        ax.errorbar(x, y, yerr=[r["E_ombra_sigma"] * 100 for r in rr], marker=MARK[i], ms=7,
                    color=COL[i], lw=2, capsize=2)
        ax.annotate(f"Ø {s} mm", (x[-1], y[-1]), xytext=(6, 0), textcoords="offset points",
                    fontsize=7.5, color=TESTO, va="center")
    ax.set_xticks([2, 5, 10]); ax.set_xlim(1, 12.5); ax.set_ylim(0, None)
    ax.set_xlabel("Distanza dall'applicatore (mm)"); ax.set_ylabel("E_ombra (%)")
    ax.set_title("Spettro 50 kV: sovrastima a valle", fontsize=8.5, color=TESTO)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def fig_sensibilita(mat: list[dict], spe: list[dict], out):
    righe = ([(r["caso"], r) for r in mat] +
             [("spettro: " + r["spettro"], r) for r in spe if r["spettro"] != "nominale"])
    fig, axs = plt.subplots(1, 2, figsize=(7.6, 2.9), sharey=True)
    yy = np.arange(len(righe))[::-1]
    for ax, k, tit in ((axs[0], "Y", "Y, dose locale persa (%)"), (axs[1], "E_ombra", "E_ombra (%)")):
        v = [r[k] * 100 for _, r in righe]; s = [r[k + "_sigma"] * 100 for _, r in righe]
        ax.errorbar(v, yy, xerr=s, fmt="o", ms=6, color=COL[0], capsize=2)
        ax.axvline(righe[3][1][k] * 100, color=GRIGIO, lw=0.8, ls=":")   # tessuto nominale
        ax.set_xlabel(tit); ax.set_xlim(0, 100 if k == "Y" else None)
    axs[0].set_yticks(yy, [n for n, _ in righe], fontsize=7.5)
    fig.suptitle("Caso Ø 5 mm a 5 mm, 50 kV: HAp pianificata come…", fontsize=8.5, color=TESTO)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


INDICE = """# Indice delle figure v2 (generato da `sorgente_interna/figure_v2.py`, 10/12/2026)

Impostazione sull'ombra, 8 lotti per HAp e tessuto (2 per il ferro 1 mg/g). Barre: ±1 deviazione
standard della media sui lotti. Rigenerare con `python -m sorgente_interna.analisi`,
`python -m sorgente_interna.analisi_revisione`, poi `python -m sorgente_interna.figure_v2`.

- **fig1_geometria.png**: fantoccio di riferimento (sostanza bianca, applicatore PMMA Ø 30 mm con
  sorgente puntiforme al centro, inserto Ø 5 mm a 5 mm). Uguale alla v1.
- **fig2_energia.png**: (a) E_ombra = D_ombra(tessuto)/D_ombra(HAp) − 1 contro l'energia
  monoenergetica: quanto una mappa che chiama tessuto la calcificazione sovrastima la dose al
  tessuto dietro di essa. +504% a 20 keV, +131% a 30, +57% a 40, +19% a 50, entro +5% da 80 keV.
  (b) Y = 1 − D_ferro/D_HAp nella calcificazione, Monte Carlo contro NIST alla sola primaria;
  banda arancio = intervallo bootstrap al 95% della soglia Y < 5% (268 keV, 260–279). Il Monte
  Carlo sta sopra la curva NIST perché la sfera vede anche fotoni diffusi più molli.
- **fig3_50kv_ombra.png**: scenario a 50 kV, E_ombra per Ø 2/5/10 mm contro la distanza
  2/5/10 mm. Conta la dimensione (≈ +70–100%, +160–215%, +320–380%), la distanza poco.
- **fig4_sensibilita.png**: caso Ø 5 mm a 5 mm: Y ed E_ombra se l'HAp è pianificata come tessuto,
  ferro 0,2/1/10 mg/g, con HAp meno densa (1,2 g/cm³) e con spettro a energia media ±20%. La
  linea punteggiata è il caso nominale (tessuto). Il ferro cambia poco; lo spettro sposta E_ombra
  da +118% a +348%: è l'incertezza più grande.
- **fig5_mni152.png**: caso illustrativo nel MNI152 (uguale alla fig4 v1, solo supplemento).
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    fig_geometria(OUT / "fig1_geometria.png")
    fig_curva(_leggi_csv(RISULTATI / "curva_energia.csv"),
              _leggi_csv(RISULTATI / "revisione_soglie_bootstrap.csv"), OUT / "fig2_energia.png")
    fig_50kv(_leggi_csv(RISULTATI / "revisione_50kv_ombra.csv"), OUT / "fig3_50kv_ombra.png")
    fig_sensibilita(_leggi_csv(RISULTATI / "revisione_materiali.csv"),
                    _leggi_csv(RISULTATI / "revisione_spettro.csv"), OUT / "fig4_sensibilita.png")
    fig_mni(OUT / "fig5_mni152.png")
    (OUT / "INDICE.md").write_text(INDICE, encoding="utf-8")
    print("figure in", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
