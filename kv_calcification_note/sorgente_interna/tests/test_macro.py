"""Test della macro e della configurazione di run."""
import numpy as np
import pytest

from sorgente_interna.fantoccio import Geometria, finestra_scoring
from sorgente_interna.macro import scrivi_config, macro_sorgente


G = Geometria(80.0, 0.5, 30.0, 5.0, 5.0)


def test_macro_mono_sorgente_isotropa_nell_origine():
    t = macro_sorgente(G, energia_mev=0.05)
    assert "/gps/pos/type Point" in t
    assert "/gps/pos/centre 0 0 0 mm" in t
    assert "/gps/ang/type iso" in t
    assert "/gps/ene/mono 0.05 MeV" in t
    assert "/gps/ene/type Arb" not in t


def test_macro_spettro_istogramma_normalizzato():
    e = np.array([0.02, 0.03, 0.04])
    w = np.array([1.0, 2.0, 1.0])
    t = macro_sorgente(G, spettro=(e, w))
    punti = [r for r in t.splitlines() if r.startswith("/gps/hist/point")]
    assert len(punti) == 3
    assert sum(float(p.split()[2]) for p in punti) == pytest.approx(1.0)
    assert "/gps/ene/mono" not in t


def test_macro_mesh_allineata_alla_finestra():
    centro, nbin, _ = finestra_scoring(G)
    t = macro_sorgente(G, energia_mev=0.05)
    lato = nbin * G.voxel_mm
    assert f"/score/mesh/nBin {nbin[0]} {nbin[1]} {nbin[2]}" in t
    assert f"/score/mesh/boxSize {lato[0]/2:.4f} {lato[1]/2:.4f} {lato[2]/2:.4f} mm" in t
    assert f"/score/mesh/translate/xyz {centro[0]:.4f} {centro[1]:.4f} {centro[2]:.4f} mm" in t


def test_macro_richiede_energia_o_spettro():
    with pytest.raises(ValueError):
        macro_sorgente(G)


def test_config_fisica_e_percorsi(tmp_path):
    p = scrivi_config(tmp_path / "run.config", tmp_path / "a.mha", tmp_path / "b.csv",
                      fisica="livermore")
    s = p.read_text()
    assert "geometry = voxel_phantom" in s
    assert "em_physics = livermore" in s
    assert "production_cut_mm = 0.1" in s
    assert "tissue_labels_mha = " in s and "material_map_csv = " in s
