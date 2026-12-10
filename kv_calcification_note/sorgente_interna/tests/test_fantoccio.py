"""Test del generatore di fantoccio per la sorgente interna (Fase 1)."""
import math

import numpy as np
import pytest

from sorgente_interna.fantoccio import (
    LABEL_APPLICATORE,
    LABEL_SFERA,
    LABEL_TESSUTO,
    Geometria,
    costruisci_etichette,
    maschere_analisi,
    mappa_materiali,
)


def geo(d_sfera=5.0, distanza=5.0, voxel=0.5):
    return Geometria(lato_mm=80.0, voxel_mm=voxel, d_applicatore_mm=30.0,
                     d_sfera_mm=d_sfera, distanza_mm=distanza)


def test_volume_sfera_entro_1_per_cento():
    g = geo(d_sfera=5.0, voxel=0.25)
    lab = costruisci_etichette(g)
    v_voxel = (lab == LABEL_SFERA).sum() * g.voxel_mm ** 3
    v_teorico = 4 / 3 * math.pi * (g.d_sfera_mm / 2) ** 3
    assert abs(v_voxel / v_teorico - 1) < 0.01


def test_centro_sfera_alla_distanza_giusta():
    g = geo(d_sfera=5.0, distanza=5.0)
    lab = costruisci_etichette(g)
    idx = np.argwhere(lab == LABEL_SFERA)
    centro_mm = g.centri_mm(idx).mean(axis=0)
    atteso = g.d_applicatore_mm / 2 + g.distanza_mm + g.d_sfera_mm / 2
    assert centro_mm[0] == pytest.approx(atteso, abs=g.voxel_mm / 2)
    assert abs(centro_mm[1]) < g.voxel_mm / 2 and abs(centro_mm[2]) < g.voxel_mm / 2


def test_etichette_presenti_e_applicatore_centrato():
    g = geo()
    lab = costruisci_etichette(g)
    assert set(np.unique(lab)) == {LABEL_TESSUTO, LABEL_APPLICATORE, LABEL_SFERA}
    idx = np.argwhere(lab == LABEL_APPLICATORE)
    assert np.abs(g.centri_mm(idx).mean(axis=0)).max() < g.voxel_mm / 2


def test_sfera_e_applicatore_non_si_toccano():
    g = geo(distanza=2.0, voxel=0.5)
    lab = costruisci_etichette(g)
    r = np.linalg.norm(g.centri_mm(np.argwhere(lab == LABEL_SFERA)), axis=1)
    assert r.min() >= g.d_applicatore_mm / 2 + g.distanza_mm - g.voxel_mm


def test_risoluzione_minima_tre_voxel_per_diametro():
    with pytest.raises(ValueError):
        Geometria(lato_mm=80.0, voxel_mm=1.0, d_applicatore_mm=30.0,
                  d_sfera_mm=2.0, distanza_mm=5.0)


def test_sfera_dentro_il_fantoccio():
    with pytest.raises(ValueError):
        Geometria(lato_mm=40.0, voxel_mm=0.5, d_applicatore_mm=30.0,
                  d_sfera_mm=10.0, distanza_mm=10.0)


def test_mappa_materiali_un_id_per_riga():
    righe = mappa_materiali("HYDROXYAPATITE", 2.2)
    ids = [r[1] for r in righe]
    assert len(ids) == len(set(ids))
    assert righe[2] == (LABEL_SFERA, "HYDROXYAPATITE", 2.2,
                        "inserto: HYDROXYAPATITE")


def test_mappa_materiali_inserto_uguale_al_tessuto_non_duplica_id():
    righe = mappa_materiali("G4_WHITE_MATTER", 1.041)
    assert [r[0] for r in righe] == [LABEL_TESSUTO, LABEL_APPLICATORE, LABEL_SFERA]


def test_maschere_ombra_e_monte_fuori_dalla_sfera():
    g = geo()
    lab = costruisci_etichette(g)
    m = maschere_analisi(g)
    assert m["sfera"].sum() == (lab == LABEL_SFERA).sum()
    for nome in ("ombra", "monte"):
        assert m[nome].sum() > 0
        assert not (m[nome] & m["sfera"]).any()
        assert (lab[m[nome]] == LABEL_TESSUTO).all()
    x_ombra = g.centri_mm(np.argwhere(m["ombra"]))[:, 0]
    x_monte = g.centri_mm(np.argwhere(m["monte"]))[:, 0]
    assert x_ombra.min() > x_monte.max()
