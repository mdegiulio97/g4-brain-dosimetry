"""Test della matrice dei run (Fase 2)."""
from collections import Counter

from sorgente_interna.coda import ENERGIE_ALTE_KEV, ENERGIE_BASSE_KEV, matrice


def test_energie_tagliate_assenti():
    assert 2000 not in ENERGIE_ALTE_KEV and 6000 not in ENERGIE_ALTE_KEV
    assert ENERGIE_ALTE_KEV == [300, 400, 662, 1250]


def test_numero_di_run_per_blocco():
    c = Counter(j["blocco"] for j in matrice())
    assert c["A_bassa"] == len(ENERGIE_BASSE_KEV) * 4 * 2
    assert c["A_alta"] == len(ENERGIE_ALTE_KEV) * 2 * 2
    assert c["B_50kV"] == 3 * 3 * 4 * 2
    assert c["C_densita"] == 2 * 2
    assert c["D_penelope"] == 4 * 2


def test_tag_e_dump_unici():
    m = matrice()
    chiavi = [(j["tag"], j["dump"]) for j in m]
    assert len(chiavi) == len(set(chiavi))


def test_semi_correlati_fra_materiali_nello_stesso_lotto():
    m = [j for j in matrice() if j["blocco"] == "A_alta" and j["energia_kev"] == 662]
    semi = {(j["lotto"], j["semi"]) for j in m}
    assert len(semi) == 2


def test_griglia_fine_per_le_sfere_da_2_mm():
    for j in matrice():
        if j["sfera"] == 2.0:
            assert j["voxel"] == 0.25 and j["lato"] == 64.0


def test_ordine_prima_i_risultati_principali():
    blocchi = [j["blocco"] for j in matrice()]
    assert blocchi.index("A_bassa") < blocchi.index("B_50kV") < blocchi.index("A_alta")
