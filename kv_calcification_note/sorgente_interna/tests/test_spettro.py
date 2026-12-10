"""Test dello spettro a 50 kV (richiede SpekPy: gira nell'ambiente WSL g4bad)."""
import pytest

spekpy = pytest.importorskip("spekpy")

from sorgente_interna import spettro_50kv as sp  # noqa: E402


def test_energia_media_dopo_pmma_nell_intervallo_pubblicato():
    lo, hi = sp.INTERVALLO_PUBBLICATO_KEV
    assert lo <= sp.controlla_intervallo() <= hi


def test_filtro_fuori_intervallo_fallisce():
    with pytest.raises(ValueError):
        sp.controlla_intervallo(al_mm=2.0)


def test_spettro_emesso_normalizzato_e_sotto_50_kev(tmp_path):
    e, w = sp.spettro_emesso(sp.AL_MM)
    assert w.sum() == pytest.approx(1.0)
    assert e.max() <= 0.050 + 1e-9
    assert (w > 0).all()


def test_scrittura_e_lettura(tmp_path):
    assert sp.main([str(tmp_path / "s.csv")]) == 0
    e, w = sp.leggi(tmp_path / "s.csv")
    assert len(e) == len(w) > 10
