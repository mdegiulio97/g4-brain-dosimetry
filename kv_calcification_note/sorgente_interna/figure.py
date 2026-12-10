"""Figure della nota (PNG 300 dpi in figure/, spiegate in figure/INDICE.md).

Lavora con i run disponibili: ciò che manca viene omesso e l'INDICE lo dice.
Colori: palette categoriale validata (blu, arancio, acqua) + marker diversi e
etichette dirette, perché arancio e acqua sono sotto 3:1 sul bianco.
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .analisi import RISULTATI, y_nist  # noqa: E402
from .caso import NOTA  # noqa: E402

FIG = NOTA / "figure"
COL = ["#257de0", "#f47230", "#00b894"]
MARK = ["o", "s", "^"]
TESTO = "#222222"
GRIGIO = "#9a9a9a"
TECNICHE = [(0.028, "INTRABEAM 50 kV\n(media ≈28 keV)", 72), (0.38, "Ir-192\n(media ≈0,38 MeV)", 60),
            (1.25, "Co-60", 60), (2.0, "6 MV\n(media ≈2 MeV)", 40)]

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GRIGIO, "axes.labelcolor": TESTO,
                     "xtick.color": TESTO, "ytick.color": TESTO, "savefig.dpi": 300})


def _leggi_csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        return [{k: (float(v) if _num(v) else v) for k, v in r.items()} for r in csv.DictReader(f)]


def _num(v) -> bool:
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def fig_curva_energia(righe: list[dict], out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(6.3, 3.6))
    e = np.geomspace(0.015, 6.0, 300)
    ax.plot(e * 1000, [y_nist(x) * 100 for x in e], color=GRIGIO, lw=2,
            label="NIST μ_en/ρ (sola energia primaria)")
    mc = [r for r in righe if r.get("n_lotti") and r["n_lotti"] > 0 and _num(r.get("Y"))]
    if mc:
        x = np.array([r["energia_kev"] for r in mc])
        y = np.array([r["Y"] for r in mc]) * 100
        s = np.array([r.get("Y_sigma", np.nan) for r in mc], float) * 100
        ax.errorbar(x, y, yerr=np.nan_to_num(s), fmt="o", ms=5, color=COL[0], ecolor=COL[0],
                    capsize=2, lw=1.2, label="Monte Carlo (sfera 5 mm a 5 mm, ±σ da 2 lotti)")
    ax.axhline(0, color=GRIGIO, lw=0.8)
    for y0 in (5, -5):
        ax.axhline(y0, color=GRIGIO, lw=0.6, ls=":")
    for et, nome, yt in TECNICHE:
        ax.axvline(et * 1000, color="#cccccc", lw=0.8, zorder=0)
        ax.text(et * 1000 * 1.05, yt, nome, fontsize=7, color=TESTO, ha="left", va="top")
    ax.set_xscale("log")
    ax.set_xlabel("Energia del fotone (keV)")
    ax.set_ylabel("Y = 1 − D_ferro / D_HAp (%)")
    ax.set_ylim(-20, 100)
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_scenario_50kv(righe: list[dict], out: Path) -> Path | None:
    if not righe:
        return None
    grandezze = [("Y", "Y = 1 − D_ferro/D_HAp (%)", 100), ("aumento", "D_HAp / D_tessuto", 1),
                 ("ombra", "Ombra: D_HAp/D_tessuto a valle", 1)]
    fig, axs = plt.subplots(1, 3, figsize=(7.5, 2.8))
    for ax, (k, lab, f) in zip(axs, grandezze):
        for i, s in enumerate((2, 5, 10)):
            rr = sorted([r for r in righe if r["sfera_mm"] == s and _num(r.get(k))],
                        key=lambda r: r["distanza_mm"])
            if not rr:
                continue
            x = [r["distanza_mm"] for r in rr]
            y = [r[k] * f for r in rr]
            sg = [np.nan_to_num(r.get(k + "_sigma", 0)) * f for r in rr]
            ax.errorbar(x, y, yerr=sg, marker=MARK[i], ms=6, color=COL[i], lw=2, capsize=2,
                        label=f"sfera {s} mm")
            ax.annotate(f"{s} mm", (x[-1], y[-1]), xytext=(4, 0), textcoords="offset points",
                        fontsize=7, color=TESTO, va="center")
        ax.set_xlabel("Distanza dall'applicatore (mm)")
        ax.set_title(lab, fontsize=8.5, color=TESTO)
        ax.set_xticks([2, 5, 10])
    # niente legenda: etichette dirette a fine linea (la legenda copriva i dati)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_geometria(out: Path) -> Path:
    from .fantoccio import Geometria, costruisci_etichette
    g = Geometria(80.0, 0.5, 30.0, 5.0, 5.0)
    lab = costruisci_etichette(g)
    k = lab.shape[2] // 2
    fig, ax = plt.subplots(figsize=(4.2, 3.6))
    from matplotlib.colors import ListedColormap
    cm = ListedColormap(["#eeeeee", "#c9c9c9", "#257de0", "#f47230"][: int(lab.max()) + 1])
    ext = [-g.lato_mm / 2, g.lato_mm / 2] * 2
    ax.imshow(lab[:, :, k].T, origin="lower", cmap=cm, extent=ext, interpolation="nearest")
    ax.plot(0, 0, "k*", ms=8)
    freccia = dict(arrowstyle="-", color=TESTO, lw=0.6)
    ax.annotate("sorgente puntiforme\nisotropa", (0, 0), xytext=(-35, -32), fontsize=7, arrowprops=freccia)
    ax.annotate("applicatore PMMA\nØ 30 mm", (-10, 10), xytext=(-38, 28), fontsize=7, arrowprops=freccia)
    ax.annotate("inserto Ø 5 mm\n(HAp / ferro / tessuto / acqua)", (g.x_centro_sfera_mm, 0),
                xytext=(5, 22), fontsize=7, arrowprops=dict(arrowstyle="-", color=TESTO, lw=0.6))
    ax.text(38, -37, "sostanza bianca", fontsize=7, ha="right")
    ax.set_xlabel("x (mm)")
    ax.set_ylabel("y (mm)")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def _dose_mni(cartella: Path) -> np.ndarray | None:
    from .analisi import trova_dump
    from .caso import read_score_dump_full
    dd = [read_score_dump_full(p).dose for l in (1, 2) if (p := trova_dump(cartella, l))]
    return np.mean(dd, axis=0) if dd else None


def fig_mni(out: Path, radice: Path = NOTA / "runs" / "mni") -> Path | None:
    """Sezione assiale per il centro: anatomia, dose (HAp) e Y locale = 1 − D_ferro/D_HAp."""
    import json
    import sys
    dh, df = _dose_mni(radice / "hap"), _dose_mni(radice / "fe")
    if dh is None or df is None:
        return None
    sys.path.insert(0, str(NOTA.parent / "python"))
    from g4brainatlasdose.metaimage_io import read_metaimage
    info = json.loads((radice / "hap" / "caso_mni.json").read_text(encoding="utf-8"))
    lab, meta = read_metaimage(radice / "hap" / "tissue_labels.mha")
    off = np.asarray(str(meta["Offset"]).split(), float)
    c = np.asarray(info["centro_applicatore_mm_RAS"], float)
    n = dh.shape[0]
    h = (n - 1) // 2
    i0 = np.rint(c - h - off).astype(int)            # primo voxel del template coperto dalla mesh
    lab_w = lab[i0[0]:i0[0] + n, i0[1]:i0[1] + n, i0[2]:i0[2] + n]
    k = h
    ext = [c[0] - h - 0.5, c[0] + h + 0.5, c[1] - h - 0.5, c[1] + h + 0.5]
    fig, axs = plt.subplots(1, 3, figsize=(8.4, 2.9))
    from matplotlib.colors import ListedColormap, LogNorm
    cm_lab = ListedColormap(["#ffffff", "#d8e6f3", "#bdbdbd", "#ececec", "#257de0", "#f47230"])
    axs[0].imshow(lab_w[:, :, k].T, origin="lower", cmap=cm_lab, vmin=0, vmax=5, extent=ext,
                  interpolation="nearest")
    axs[0].set_title("Anatomia: applicatore (blu), calcificazione (arancio)", fontsize=7.5)
    dpos = np.where(dh[:, :, k] > 0, dh[:, :, k], np.nan)
    im = axs[1].imshow(dpos.T, origin="lower", cmap="Blues", extent=ext,
                       norm=LogNorm(np.nanpercentile(dpos, 5), np.nanmax(dpos)))
    fig.colorbar(im, ax=axs[1], fraction=0.046, label="Gy per primario")
    axs[1].set_title("Dose, calcificazione di HAp", fontsize=7.5)
    with np.errstate(divide="ignore", invalid="ignore"):
        y = 1 - df[:, :, k] / dh[:, :, k]
    soglia = 0.1 * dh[lab_w == 5].mean()            # nasconde i voxel lontani, solo rumore
    y[(dh[:, :, k] < soglia) | (lab_w[:, :, k] == 0)] = np.nan
    im = axs[2].imshow(y.T * 100, origin="lower", cmap="RdBu_r", vmin=-100, vmax=100, extent=ext)
    fig.colorbar(im, ax=axs[2], fraction=0.046, label="Y (%)")
    axs[2].set_title("Y = 1 − D_ferro/D_HAp\n(rosso: dose persa; blu: ombra a valle)", fontsize=7.5)
    for ax in axs:
        ax.set_xlabel("x RAS (mm)")
    axs[0].set_ylabel("y RAS (mm)")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


INDICE = """# Indice delle figure (generato da `sorgente_interna/figure.py`)

Rigenerare con `python -m sorgente_interna.figure` dopo `python -m sorgente_interna.analisi`.

- **fig1_geometria.png**: sezione assiale del fantoccio di riferimento (blocco di sostanza
  bianca 80 mm, applicatore sferico PMMA Ø 30 mm, sorgente puntiforme al centro, inserto
  Ø 5 mm a 5 mm dalla superficie). Le stesse geometrie con sfere 2/10 mm e distanze 2/10 mm
  formano lo scenario a 50 kV.
- **fig2_curva_energia.png**: costo dello scambio calcio→ferro, Y = 1 − D_ferro/D_HAp, contro
  l'energia. Curva grigia: rapporto dei μ_en/ρ NIST alla sola energia primaria (riferimento,
  ignora autoschermatura e indurimento). Punti blu: Monte Carlo con barre ±σ dai due lotti.
  Y positivo = etichettare il calcio come ferro sottostima la dose; sopra ~200–300 keV Y
  diventa leggermente negativo (Compton, Z/A dell'HAp minore). 2 e 6 MeV solo NIST (tagliati
  dal Monte Carlo, vedi REGISTRO). Linee verticali: energie tipiche delle tecniche cliniche.
  {stato2}
- **fig3_scenario_50kv.png**: spettro INTRABEAM-simile 50 kV; per sfera 2/5/10 mm contro
  distanza 2/5/10 mm: Y, aumento di dose HAp/tessuto e dose nell'ombra a valle. {stato3}
- **fig4_mni152.png**: caso illustrativo nel MNI152 a 1 mm. {stato4}
"""


def main() -> int:
    FIG.mkdir(exist_ok=True)
    curva = _leggi_csv(RISULTATI / "curva_energia.csv")
    b = _leggi_csv(RISULTATI / "scenario_50kv.csv")
    fig_geometria(FIG / "fig1_geometria.png")
    fig_curva_energia(curva, FIG / "fig2_curva_energia.png")
    n_mc = sum(1 for r in curva if r.get("n_lotti"))
    s3 = fig_scenario_50kv(b, FIG / "fig3_scenario_50kv.png")
    s4 = fig_mni(FIG / "fig4_mni152.png")
    (FIG / "INDICE.md").write_text(INDICE.format(
        stato2=f"Stato: {n_mc} energie Monte Carlo disponibili.",
        stato3="Stato: " + (f"{len(b)} configurazioni su 9." if s3 else "dati non ancora disponibili."),
        stato4=("Sezione assiale per il centro dell'applicatore (sostanza bianca frontale destra, "
                "ICBM 2009a simmetrico 1 mm): anatomia, dose con la calcificazione di HAp (Ø 5 mm a "
                "5 mm, spettro 50 kV) e Y locale. Solo illustrativa." if s4 else
                "Stato: in attesa dei run MNI (partono a fine coda).")), encoding="utf-8")
    print("figure in", FIG)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
