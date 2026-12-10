"""Test del caso illustrativo nel MNI152 (su volumi sintetici, senza i dati reali)."""
import numpy as np
import pytest

from sorgente_interna.mni import (
    LABEL_APP,
    LABEL_CALC,
    etichette_da_priori,
    inserisci,
    nomi_regioni,
    scegli_centro,
)

AFF = np.diag([1.0, 1.0, 1.0, 1.0])
AFF[:3, 3] = [-50.0, -50.0, -50.0]


def cervello_sfera(r=40, n=101):
    c = np.arange(n) - (n - 1) / 2
    x, y, z = np.meshgrid(c, c, c, indexing="ij")
    lab = np.zeros((n, n, n), np.int16)
    lab[x ** 2 + y ** 2 + z ** 2 <= r ** 2] = 3
    return lab


def test_etichette_da_priori_argmax_e_sfondo():
    csf = np.array([[[0.6, 0.1, 0.0]]])
    gm = np.array([[[0.3, 0.2, 0.1]]])
    wm = np.array([[[0.1, 0.6, 0.2]]])
    lab = etichette_da_priori(csf, gm, wm, soglia=0.5)
    assert lab.tolist() == [[[1, 3, 0]]]


def test_scegli_centro_abbastanza_profondo():
    lab = cervello_sfera()
    c = scegli_centro(lab, AFF, profondita_mm=30.0, vincolo=lambda xyz: True)
    assert np.linalg.norm(c) <= 40 - 30 + 0.5


def test_scegli_centro_rispetta_il_vincolo():
    lab = cervello_sfera()
    c = scegli_centro(lab, AFF, profondita_mm=20.0, vincolo=lambda xyz: xyz[0] > 5)
    assert c[0] > 5


def test_scegli_centro_impossibile():
    with pytest.raises(ValueError):
        scegli_centro(cervello_sfera(r=10), AFF, profondita_mm=30.0, vincolo=lambda xyz: True)


def test_inserisci_applicatore_e_calcificazione():
    lab = cervello_sfera()
    out, c_calc = inserisci(lab, AFF, centro_mm=np.zeros(3), d_app_mm=30.0, d_calc_mm=5.0,
                            distanza_mm=5.0, direzione=np.array([1.0, 0, 0]))
    assert np.allclose(c_calc, [22.5, 0, 0])
    v_app = (out == LABEL_APP).sum()
    assert abs(v_app / (4 / 3 * np.pi * 15 ** 3) - 1) < 0.02
    assert (out == LABEL_CALC).sum() > 0
    assert (lab == 3).sum() == (out > 0).sum()   # nessun voxel d'aria riempito


def test_inserisci_fuori_dal_cervello_fallisce():
    with pytest.raises(ValueError):
        inserisci(cervello_sfera(r=20), AFF, np.zeros(3), 30.0, 5.0, 5.0, np.array([1.0, 0, 0]))


def test_nomi_regioni_dal_volume_e_dalla_tabella():
    vol = np.zeros((5, 5, 5), np.int16)
    vol[2, 2, 2] = 7
    nomi = {7: "Frontal Pole"}
    aff = np.eye(4)
    assert nomi_regioni(np.array([2.0, 2.0, 2.0]), vol, aff, nomi) == "Frontal Pole"
    assert nomi_regioni(np.array([0.0, 0.0, 0.0]), vol, aff, nomi) == "(nessuna regione)"


def test_centro_g4_griglia_centrata_nell_origine():
    from sorgente_interna.mni import centro_g4
    # Geant4 centra la griglia nell'origine e ignora l'Offset del .mha (scoperto l'08/12)
    aff = np.eye(4); aff[:3, 3] = [-98.0, -134.0, -72.0]
    shape = (197, 233, 189)
    c = centro_g4(np.array([11.0, 11.0, 23.0]), shape, aff)
    assert np.allclose(c, [11.0, 29.0, 1.0])
    # il voxel centrale della griglia va nell'origine
    mezzo = (np.array(shape) - 1) / 2
    assert np.allclose(centro_g4(aff[:3, 3] + mezzo, shape, aff), 0.0)
