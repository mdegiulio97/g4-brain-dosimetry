# kV calcification embedded in real MNI152 anatomy — the anatomical closure

Leg C of the kV-hardening iteration. A hydroxyapatite calcification insert
(`HYDROXYAPATITE`, label 4, 94 voxels, ρ = 2.2 g/cm³) placed in real MNI152
parenchyma (`data/derived/mni152_insert_hap/`), dosed at **100 keV** with the
Livermore (kV-accurate) physics list, against a matched no-insert baseline on the
identical 65×77×63 @ 3 mm grid. This proves the water-box kV calcification result
survives real surrounding scatter and heterogeneity.

## Dose perturbation (`compare_insert_perturbation.py`)

| region | D_insert / D_baseline | Δ |
|---|---:|---:|
| **Local (inside the insert)** | **3.409 ± 0.099** | **+240.9%** |
| Upstream shell (control, expect ~1.0) | 1.008 ± 0.040 | +0.8% |
| Downstream shell (shadow / re-build-up) | 0.909 ± 0.044 | −9.1% |

- **Local +241%**: the kV enhancement measured in the water box (D_calc/D_water
  ≈ 2.8 at 100 keV, ρ 2.2) is reproduced — and slightly amplified — inside the
  brain, where the baseline is soft tissue rather than water. It survives the
  real anatomical scatter.
- **Upstream ~1.0**: the control passes — no dose change before the calcification
  along the beam.
- **Downstream −9%**: the dense high-Z calcification attenuates the kV beam,
  casting a measurable dose shadow just past it — the expected physical signature.

Central-axis depth profile through the insert column: `axial_profile_hap_kv.csv`.

## Anatomical location (Harvard-Oxford) — see `REGION.md`

The insert sits mainly in the **left thalamus** (12 voxels, local ratio 3.77 ±
0.29) and **posterior cingulate gyrus** (11 voxels, 3.28 ± 0.27), with a few
voxels in the right thalamus and anterior cingulate. The thalamus/basal-ganglia
region is a common site of physiological and pathological brain calcification,
so the placement is anatomically representative.

## Reproduce

```
python scripts/add_insert_to_mni152.py --preset hap --out-dir data/derived/mni152_insert_hap
# WSL g4bad: baseline + insert at 100 keV, run.config.mni152_kv / .mni152_insert_hap_kv
python scripts/compare_insert_perturbation.py \
    --baseline-dump reports/mni152_kv_hap/dose_baseline.txt \
    --insert-dump  reports/mni152_kv_hap/dose_insert.txt \
    --insert-mha   data/derived/mni152_insert_hap/tissue_labels.mha \
    --label 4 --tag hap_kv --out-dir reports/mni152_kv_hap
python scripts/locate_insert_region_ho.py --out reports/mni152_kv_hap/REGION.md
```

## Caveats

- Dose ratios only; absolute Gy is per simulated primary, not calibrated MU.
- ICBM152 2009c phantom vs FSL-MNI152 Harvard-Oxford (~1–2 mm residual,
  population-level, not patient-specific).
- The insert is a synthetic calcification placed to demonstrate the dosimetric
  effect, not a patient finding. Density ρ = 2.2 g/cm³ is the mid of the
  water-box bracket (1.5–3.16); see `reports/kv_mc/REPORT.md`.
