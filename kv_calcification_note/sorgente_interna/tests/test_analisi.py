"""Test delle funzioni di analisi (Fase 3)."""
import math

import pytest

from sorgente_interna.analisi import (
    media_e_sigma,
    metriche_lotto,
    incrocio_zero,
    soglia_energia,
    trova_dump,
    y_nist,
)


def test_media_e_sigma_due_lotti():
    m, s = media_e_sigma([1.0, 1.2])
    assert m == pytest.approx(1.1)
    assert s == pytest.approx(0.1)  # semi-differenza = deviazione standard della media


def test_media_e_sigma_un_lotto_senza_incertezza():
    m, s = media_e_sigma([2.0])
    assert m == 2.0 and math.isnan(s)


def test_metriche_lotto_quattro_materiali():
    d = {"hap": {"sfera": 6.0, "ombra": 0.8, "monte": 1.0},
         "fe": {"sfera": 2.4, "ombra": 1.0, "monte": 1.0},
         "tes": {"sfera": 2.0, "ombra": 1.0, "monte": 1.0},
         "acq": {"sfera": 2.1, "ombra": 1.0, "monte": 1.0}}
    m = metriche_lotto(d)
    assert m["aumento"] == pytest.approx(3.0)
    assert m["Y"] == pytest.approx(0.6)
    assert m["ombra"] == pytest.approx(0.8)
    assert m["monte"] == pytest.approx(1.0)
    assert m["Y_tessuto"] == pytest.approx(1 - 2.0 / 6.0)


def test_metriche_lotto_solo_hap_e_ferro():
    d = {"hap": {"sfera": 1.0, "ombra": 1.0, "monte": 1.0},
         "fe": {"sfera": 1.05, "ombra": 1.0, "monte": 1.0}}
    m = metriche_lotto(d)
    assert m["Y"] == pytest.approx(-0.05)
    assert "aumento" not in m and "ombra" not in m


def test_soglia_interpola_in_log_energia():
    e = [100.0, 200.0, 400.0]
    y = [0.20, 0.10, 0.00]
    # tra 100 e 200 keV, Y = 0.05 non c'è; tra 200 e 400: Y=0.05 a metà in log
    assert soglia_energia(e, y, 0.05) == pytest.approx(math.sqrt(200 * 400))


def test_soglia_con_segno_anche_se_poi_y_diventa_negativo():
    e = [50.0, 100.0, 300.0, 662.0]
    y = [0.80, 0.30, -0.08, -0.10]
    s = soglia_energia(e, y, 0.05)
    assert s is not None and 100.0 < s < 300.0
    z = incrocio_zero(e, y)
    assert s < z < 300.0


def test_soglia_mai_raggiunta():
    assert soglia_energia([20.0, 50.0], [0.6, 0.5], 0.05) is None


def test_y_nist_segni_attesi():
    assert y_nist(0.05) > 0.5          # fotoelettrico: il calcio assorbe molto di più
    assert y_nist(1.0) < 0             # Compton: Z/A dell'HAp minore dell'acqua
    assert abs(y_nist(6.0)) < 0.05


def test_trova_dump_ignora_log_e_parziali(tmp_path):
    (tmp_path / "dose_l1.txt.log").write_text("x")
    (tmp_path / "dose_l1.parziale").write_text("x")
    assert trova_dump(tmp_path, 1) is None
    (tmp_path / "dose_l1.txt").write_text("x")   # come appare il CR da WSL su Windows
    assert trova_dump(tmp_path, 1).name.startswith("dose_l1.txt")
