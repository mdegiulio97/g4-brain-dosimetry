# kV calcification note: code and data

Code and data for the technical note "Mislabelled brain calcifications in low-energy intraoperative radiotherapy: a Monte Carlo estimate of the dose error behind the calcification".

This folder contains everything needed to repeat the simulations and to recompute every number, table and figure of the technical note and its supplement.

## Layout

```
(repository root)                 Geant4 application
  CMakeLists.txt, geant4/         C++ application (Geant4 11.2.2, Livermore physics)
  python/, scripts/               phantom I/O, spectra (SpekPy), dose-dump reader
  kv_calcification_note/          code of the note
    sorgente_interna/             phantom, macros, run queue, analysis, figures, tests
    sorgente_interna/risultati/   result tables (CSV), incl. dosi_per_lotto.csv
    validazione_nist/             validation against NIST mu_en/rho (Supplement S1)
    dati/                         50 kV spectra (nominal, -20%, +20% mean energy)
    figure/v2/                    figures of the note (PNG)
```

File and variable names are in Italian. Glossary: sfera = sphere (calcification), ombra = shadow (2 mm shell behind the sphere), monte = upstream control shell, lotto = seed batch, tessuto/tes = white matter, fe = iron-loaded white matter, hap = hydroxyapatite, acq = water, distanza = distance, spettro = spectrum, risultati = results.

## Recomputing the results without running Geant4

`sorgente_interna/risultati/dosi_per_lotto.csv` holds the mean dose in the sphere, shadow and upstream regions for every configuration and seed batch (batch l uses seeds 1000+l, 2000+l). All quantities in the note are paired ratios of these values, e.g. E_shadow = D_ombra(X)/D_ombra(hap) - 1 per batch, then mean and standard error over batches. The other CSV files in `risultati/` are the tables used for the manuscript. The raw Geant4 dose dumps (about 3.7 GB) are not included and can be regenerated.

## Running the simulations

1. Build the application with Geant4 11.2.2 (CMake; tested under WSL2 Ubuntu). See the repository README.
2. Set `G4BAD_BIN` to the built `g4brainatlasdose` binary.
3. Python 3.12 with numpy, scipy, matplotlib, spekpy, pytest. Run the tests: `pytest sorgente_interna/tests` from `kv_calcification_note/`.
4. From `kv_calcification_note/`: the run matrix and queue are in `sorgente_interna/coda.py` and `esegui_coda.sh` (one case: `lancia_caso.sh`). Then `python -m sorgente_interna.analisi`, `python -m sorgente_interna.analisi_revisione`, `python -m sorgente_interna.figure_v2`, `python -m sorgente_interna.esporta_lotti`.

Paths in the scripts assume this directory layout; a few helper scripts were written for WSL and convert Windows paths to `/mnt/c/...`.

## Licences

Code: MIT (repository `LICENSE`). Data, tables and figures in this folder: CC BY 4.0 (`LICENSE-DATA`). NIST tables in `validazione_nist/nist/raw/` are U.S. Government works retrieved from the NIST website (see `PROVENIENZA.txt`).

## How to cite

Please cite the article (DOI to be added on publication) and the archived software release (Zenodo DOI in the repository `CITATION.cff`).
