# Indice delle figure v2 (generato da `sorgente_interna/figure_v2.py`, 10/12/2026)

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
