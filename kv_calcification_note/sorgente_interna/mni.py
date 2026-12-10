"""Caso illustrativo nel MNI152 (obiettivo O3 del design): solo figura, non numeri.

Dati, tutti locali (cache di nilearn, nessuno scaricamento):
- template ICBM 2009a NON lineare SIMMETRICO, priori di GM/WM/CSF a 1 mm
  (Fonov et al. 2011, doi:10.1016/j.neuroimage.2010.07.033);
- atlante Harvard-Oxford maxprob-thr25 1 mm di FSL (corticale e sottocorticale).
L'atlante sta nello spazio MNI152 di FSL, non identico all'ICBM 2009a: per la sola
attribuzione di una regione a un punto lo scarto (pochi mm) è accettato e va dichiarato.

Fantoccio: etichette 0 aria, 1 CSF, 2 GM, 3 WM (come la repo), 4 applicatore PMMA,
5 inserto. Coordinate di Geant4 = coordinate RAS del template in mm (direzione identità,
offset = traslazione dell'affine): la sorgente si mette direttamente nel centro in mm.
"""
from __future__ import annotations

import csv
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Callable

import numpy as np

NILEARN = Path.home() / "nilearn_data"
ICBM = NILEARN / "icbm152_2009" / "mni_icbm152_nlin_sym_09a"
HO = NILEARN / "fsl" / "data" / "atlases"

LABEL_APP = 4
LABEL_CALC = 5
MATERIALI_BASE = [
    (0, "G4_AIR", 0.001205, "aria"),
    (1, "G4_CSF", 1.007, "CSF (Woodard & White)"),
    (2, "G4_GRAY_MATTER", 1.045, "sostanza grigia (Woodard & White)"),
    (3, "G4_WHITE_MATTER", 1.041, "sostanza bianca (Woodard & White)"),
    (LABEL_APP, "G4_PLEXIGLASS", -1, "applicatore PMMA"),
]


def etichette_da_priori(csf, gm, wm, soglia: float = 0.5) -> np.ndarray:
    """Tessuto dominante (1 CSF, 2 GM, 3 WM) dove la somma delle probabilità >= soglia."""
    p = np.stack([csf, gm, wm])
    lab = (np.argmax(p, axis=0) + 1).astype(np.int16)
    lab[p.sum(axis=0) < soglia] = 0
    return lab


def _mm(idx, aff):
    idx = np.atleast_2d(idx).astype(float)
    return idx @ aff[:3, :3].T + aff[:3, 3]


def scegli_centro(lab, aff, profondita_mm: float,
                  vincolo: Callable[[np.ndarray], bool]) -> np.ndarray:
    """Centro (mm) del punto più profondo nel cervello che rispetta il vincolo.

    Profondità = distanza dal voxel non-cervello più vicino (trasformata di distanza).
    """
    from scipy.ndimage import distance_transform_edt
    passo = np.abs(np.diag(aff[:3, :3]))
    dist = distance_transform_edt(lab > 0, sampling=passo)
    idx = np.argwhere(dist >= profondita_mm)
    if idx.size == 0:
        raise ValueError("nessun punto abbastanza profondo")
    xyz = _mm(idx, aff)
    ok = np.array([vincolo(p) for p in xyz])
    if not ok.any():
        raise ValueError("nessun punto profondo rispetta il vincolo")
    idx, xyz = idx[ok], xyz[ok]
    migliore = np.argmax(dist[tuple(idx.T)])
    return xyz[migliore]


def inserisci(lab, aff, centro_mm, d_app_mm, d_calc_mm, distanza_mm, direzione):
    """Applicatore e calcificazione nel cervello; errore se escono dai tessuti."""
    direzione = np.asarray(direzione, float) / np.linalg.norm(direzione)
    c_calc = np.asarray(centro_mm, float) + direzione * (d_app_mm / 2 + distanza_mm + d_calc_mm / 2)
    ii = np.indices(lab.shape).reshape(3, -1).T
    xyz = _mm(ii, aff).reshape(*lab.shape, 3)
    app = np.linalg.norm(xyz - centro_mm, axis=-1) <= d_app_mm / 2
    calc = np.linalg.norm(xyz - c_calc, axis=-1) <= d_calc_mm / 2
    if (lab[app] == 0).any() or (lab[calc] == 0).any():
        raise ValueError("applicatore o calcificazione fuori dal cervello")
    out = lab.copy()
    out[app] = LABEL_APP
    out[calc] = LABEL_CALC
    return out, c_calc


def leggi_nomi_ho(xml_path: Path) -> dict[int, str]:
    """Indice del volume maxprob (label XML + 1) -> nome della regione."""
    root = ET.parse(xml_path).getroot()
    return {int(e.get("index")) + 1: e.text.strip() for e in root.iter("label")}


def nomi_regioni(p_mm, vol, aff, nomi: dict[int, str]) -> str:
    ijk = np.rint(np.linalg.inv(aff) @ np.append(p_mm, 1.0))[:3].astype(int)
    if (ijk < 0).any() or (ijk >= vol.shape).any():
        return "(fuori dall'atlante)"
    v = int(vol[tuple(ijk)])
    return nomi.get(v, "(nessuna regione)")


def costruisci_caso(cartella: Path, inserto_id: str, densita: float,
                    d_app_mm=30.0, d_calc_mm=5.0, distanza_mm=5.0) -> dict:
    import nibabel as nib
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
    from g4brainatlasdose.metaimage_io import write_metaimage

    pr = {k: nib.load(ICBM / f"mni_icbm152_{k}_tal_nlin_sym_09a.nii.gz") for k in ("csf", "gm", "wm")}
    aff = pr["wm"].affine
    lab = etichette_da_priori(*(pr[k].get_fdata() for k in ("csf", "gm", "wm")))

    # Sostanza bianca frontale destra (RAS: x > 10 mm a destra, y > 10 mm anteriore),
    # profonda abbastanza per applicatore + distanza + calcificazione + 5 mm di margine.
    prof = d_app_mm / 2 + distanza_mm + d_calc_mm + 5.0
    centro = np.round(scegli_centro(lab, aff, prof, lambda p: p[0] > 10 and p[1] > 10))
    out, c_calc = inserisci(lab, aff, centro, d_app_mm, d_calc_mm, distanza_mm, [1.0, 0.0, 0.0])

    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    passo = tuple(float(s) for s in np.abs(np.diag(aff[:3, :3])))
    write_metaimage(cartella / "tissue_labels.mha", out, passo, tuple(aff[:3, 3]), np.eye(3))
    with open(cartella / "material_map.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label", "material_id", "density_g_cm3", "description"])
        w.writerows(MATERIALI_BASE + [(LABEL_CALC, inserto_id, densita, f"inserto: {inserto_id}")])

    regioni = {}
    for nome, p in (("applicatore", centro), ("calcificazione", c_calc)):
        r = []
        for parte in ("cort", "sub"):
            vol = nib.load(HO / "HarvardOxford" / f"HarvardOxford-{parte}-maxprob-thr25-1mm.nii.gz")
            xml = HO / ("HarvardOxford-Cortical.xml" if parte == "cort" else "HarvardOxford-Subcortical.xml")
            r.append(nomi_regioni(p, vol.get_fdata(), vol.affine, leggi_nomi_ho(xml)))
        regioni[nome] = r
    info = {"centro_applicatore_mm_RAS": centro.tolist(), "centro_calcificazione_mm_RAS": c_calc.tolist(),
            "d_applicatore_mm": d_app_mm, "d_calcificazione_mm": d_calc_mm, "distanza_mm": distanza_mm,
            "inserto_id": inserto_id, "densita": densita, "passo_mm": passo, "shape": list(out.shape),
            "regioni_harvard_oxford_cort_sub": regioni,
            "template": "ICBM 2009a nlin SIMMETRICO (Fonov 2011)",
            "nota_atlante": "Harvard-Oxford nello spazio MNI152 di FSL: scarto di pochi mm dall'ICBM 2009a"}
    (cartella / "caso_mni.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def centro_g4(p_ras_mm, shape, aff) -> np.ndarray:
    """RAS (mm) -> coordinate di Geant4. Il binario centra la griglia nell'origine e IGNORA
    l'Offset del .mha (scoperto l'08/12: i primi run MNI avevano sorgente e mesh fuori posto)."""
    passo = np.abs(np.diag(aff[:3, :3]))
    idx = (np.asarray(p_ras_mm, float) - aff[:3, 3]) / passo
    return (idx - (np.asarray(shape) - 1) / 2) * passo


def macro_mni(centro_mm, lato_mesh_mm: int = 71, spettro=None) -> str:
    """Sorgente isotropa nel centro dell'applicatore; mesh di 1 mm centrata sul centro
    (centro intero e lato dispari: i bin coincidono con i voxel del template)."""
    cx, cy, cz = (float(v) for v in centro_mm)
    h = lato_mesh_mm / 2
    r = ["/control/getEnv G4BAD_NPRIM", "/control/getEnv G4BAD_OUT",
         "/control/getEnv G4BAD_SEED1", "/control/getEnv G4BAD_SEED2",
         "/random/setSeeds {G4BAD_SEED1} {G4BAD_SEED2}", "/run/initialize",
         "/score/create/boxMesh w", f"/score/mesh/boxSize {h} {h} {h} mm",
         f"/score/mesh/nBin {lato_mesh_mm} {lato_mesh_mm} {lato_mesh_mm}",
         f"/score/mesh/translate/xyz {cx} {cy} {cz} mm",
         "/score/quantity/doseDeposit dose Gy", "/score/close",
         "/gps/particle gamma", "/gps/pos/type Point", f"/gps/pos/centre {cx} {cy} {cz} mm",
         "/gps/ang/type iso", "/gps/ene/type Arb", "/gps/hist/type arb"]
    e, w = spettro
    w = np.asarray(w, float) / np.sum(w)
    r += [f"/gps/hist/point {ei:.6f} {wi:.6e}" for ei, wi in zip(e, w)]
    r += ["/gps/hist/inter Lin", "/run/printProgress 1000000", "/run/beamOn {G4BAD_NPRIM}",
          "/score/dumpQuantityToFile w dose {G4BAD_OUT}", ""]
    return "\n".join(r)
