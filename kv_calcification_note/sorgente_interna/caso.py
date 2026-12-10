"""Prepara e legge un caso della sorgente interna.

Preparazione (su Windows, `~/.venv`): scrive in `runs/<tag>/` il fantoccio (.mha + mappa
dei materiali), `run.config` con percorsi WSL e `run.mac`. Il lancio avviene in WSL con
`lancia_caso.sh`. Lettura: dose media nella sfera, nell'ombra e a monte; l'incertezza
si ricava dal confronto fra lotti con semi diversi.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


from .fantoccio import Geometria, finestra_scoring, maschere_analisi, scrivi
from .macro import macro_sorgente, scrivi_config
from .spettro_50kv import leggi as leggi_spettro

NOTA = Path(__file__).resolve().parents[1]
REPO = NOTA.parent
sys.path.insert(0, str(REPO / "scripts"))
from g4score_io import read_score_dump_full  # noqa: E402


def percorso_wsl(p: Path) -> str:
    p = Path(p).resolve()
    s = p.as_posix()
    if len(s) > 1 and s[1] == ":":
        return f"/mnt/{s[0].lower()}{s[2:]}"
    return s


def prepara(tag: str, g: Geometria, inserto_id: str, densita: float,
            energia_mev: float | None = None, spettro_csv: Path | None = None,
            fisica: str = "livermore", radice: Path = NOTA / "runs") -> Path:
    cartella = Path(radice) / tag
    f = scrivi(g, inserto_id, densita, cartella)
    cfg = cartella / "run.config"
    cfg.write_text("", encoding="utf-8")
    scrivi_config(cfg, percorso_wsl(f["mha"]), percorso_wsl(f["csv"]), fisica=fisica)
    spettro = leggi_spettro(spettro_csv) if spettro_csv else None
    (cartella / "run.mac").write_text(
        macro_sorgente(g, energia_mev=energia_mev, spettro=spettro), encoding="utf-8")
    info = json.loads((cartella / "geometria.json").read_text(encoding="utf-8"))
    info |= {"tag": tag, "energia_mev": energia_mev,
             "spettro": str(spettro_csv) if spettro_csv else None, "fisica": fisica}
    (cartella / "geometria.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return cartella


def leggi(cartella: Path, dump: Path | None = None) -> dict:
    cartella = Path(cartella)
    info = json.loads((cartella / "geometria.json").read_text(encoding="utf-8"))
    g = Geometria(info["lato_mm"], info["voxel_mm"], info["d_applicatore_mm"],
                  info["d_sfera_mm"], info["distanza_mm"])
    _, nbin, sl = finestra_scoring(g)
    m = {k: v[sl] for k, v in maschere_analisi(g).items()}
    d = read_score_dump_full(dump or cartella / "dose.txt")
    if tuple(d.shape) != tuple(nbin):
        raise ValueError(f"dump {d.shape} diverso dalla finestra {tuple(nbin)}")
    return {k: float(d.dose[v].mean()) for k, v in m.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--voxel", type=float, default=0.5)
    ap.add_argument("--lato", type=float, default=80.0)
    ap.add_argument("--applicatore", type=float, default=30.0)
    ap.add_argument("--sfera", type=float, default=5.0)
    ap.add_argument("--distanza", type=float, default=5.0)
    ap.add_argument("--inserto", default="HYDROXYAPATITE")
    ap.add_argument("--densita", type=float, default=2.2)
    ap.add_argument("--energia", type=float)
    ap.add_argument("--spettro", type=Path)
    ap.add_argument("--fisica", default="livermore")
    a = ap.parse_args(argv)
    g = Geometria(a.lato, a.voxel, a.applicatore, a.sfera, a.distanza)
    c = prepara(a.tag, g, a.inserto, a.densita, a.energia, a.spettro, a.fisica)
    print(c)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
