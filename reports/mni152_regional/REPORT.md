# Regional dose report — MNI152 anatomy, Harvard-Oxford atlas

Passo 4 (Strada A). Regional aggregation of the validated real-MNI152 6 MeV dose (`reports/mni152_mc/dose.txt`, 65x77x63 @ 3 mm) by Harvard-Oxford atlas region.

Pipeline: dose dump → align to `tissue_labels.nii.gz` grid → resample HO (nilearn, nearest-neighbour) → `compute_regional_dose_mc`. Each region mean carries its Monte Carlo statistical uncertainty (± 1σ, from the per-voxel Sum(x²)/N in the dump); `spatial std` is the separate biological spread across the region's voxels.


## Cortical (Harvard-Oxford cortical)

Alignment guard: brain mean 7.943e-08 Gy vs air 1.410e-08 Gy (5.6× ), 97.6% of atlas voxels inside the brain mask.

48 regions scored. Top by mean dose (mean ± MC stat. σ):

| region | mean (Gy) | MC σ (Gy) | MC rel σ | spatial std (Gy) | max (Gy) | n_vox |
|---|---:|---:|---:|---:|---:|---:|
| Frontal Opercular Cortex | 9.31e-08 | 7.15e-10 | 0.8% | 1.65e-08 | 1.56e-07 | 197 |
| Cingulate Gyrus, anterior division | 9.20e-08 | 3.67e-10 | 0.4% | 1.74e-08 | 1.48e-07 | 772 |
| Insular Cortex | 9.16e-08 | 3.62e-10 | 0.4% | 1.64e-08 | 1.49e-07 | 787 |
| Occipital Fusiform Gyrus | 9.12e-08 | 4.37e-10 | 0.5% | 1.68e-08 | 1.44e-07 | 536 |
| Temporal Occipital Fusiform Cortex | 9.11e-08 | 4.88e-10 | 0.5% | 1.76e-08 | 1.50e-07 | 428 |
| Parietal Opercular Cortex | 9.10e-08 | 5.64e-10 | 0.6% | 1.74e-08 | 1.48e-07 | 319 |
| Paracingulate Gyrus | 9.09e-08 | 3.43e-10 | 0.4% | 1.68e-08 | 1.59e-07 | 856 |
| Planum Polare | 9.08e-08 | 6.78e-10 | 0.7% | 1.80e-08 | 1.45e-07 | 219 |
| Planum Temporale | 8.88e-08 | 5.90e-10 | 0.7% | 1.78e-08 | 1.45e-07 | 288 |
| Intracalcarine Cortex | 8.85e-08 | 4.80e-10 | 0.5% | 1.72e-08 | 1.54e-07 | 433 |
| Heschl's Gyrus (includes H1 and H2) | 8.83e-08 | 7.51e-10 | 0.9% | 1.57e-08 | 1.38e-07 | 177 |
| Central Opercular Cortex | 8.78e-08 | 4.23e-10 | 0.5% | 1.66e-08 | 1.33e-07 | 551 |

## Subcortical / deep gray (Harvard-Oxford subcortical)

Alignment guard: brain mean 7.943e-08 Gy vs air 1.410e-08 Gy (5.6× ), 98.7% of atlas voxels inside the brain mask.

15 regions scored. Top by mean dose (mean ± MC stat. σ):

| region | mean (Gy) | MC σ (Gy) | MC rel σ | spatial std (Gy) | max (Gy) | n_vox |
|---|---:|---:|---:|---:|---:|---:|
| Right Accumbens | 9.72e-08 | 2.09e-09 | 2.1% | 1.45e-08 | 1.22e-07 | 25 |
| Left Caudate | 9.49e-08 | 8.40e-10 | 0.9% | 1.50e-08 | 1.39e-07 | 151 |
| Right Caudate | 9.35e-08 | 8.33e-10 | 0.9% | 1.63e-08 | 1.37e-07 | 157 |
| Left Putamen | 9.16e-08 | 6.58e-10 | 0.7% | 1.80e-08 | 1.53e-07 | 234 |
| Right Pallidum | 9.10e-08 | 1.16e-09 | 1.3% | 1.76e-08 | 1.29e-07 | 79 |
| Left Hippocampus | 9.04e-08 | 6.93e-10 | 0.8% | 2.13e-08 | 1.53e-07 | 212 |
| Left Thalamus | 9.03e-08 | 5.25e-10 | 0.6% | 1.67e-08 | 1.38e-07 | 376 |
| Right Thalamus | 9.02e-08 | 5.21e-10 | 0.6% | 1.78e-08 | 1.45e-07 | 385 |
| Right Putamen | 9.01e-08 | 6.45e-10 | 0.7% | 1.75e-08 | 1.47e-07 | 237 |
| Left Accumbens | 9.00e-08 | 1.81e-09 | 2.0% | 1.77e-08 | 1.24e-07 | 29 |
| Right Hippocampus | 8.93e-08 | 7.02e-10 | 0.8% | 1.87e-08 | 1.55e-07 | 205 |
| Right Amygdala | 8.92e-08 | 9.76e-10 | 1.1% | 1.99e-08 | 1.48e-07 | 103 |

## Caveats

- **Template mismatch**: phantom is ICBM152 2009c (MNI152NLin2009c); Harvard-Oxford is FSL MNI152 (MNI152NLin6). Aligned by world affine (~1-2 mm residual). Population-level, not patient-specific.
- **Resolution**: 3 mm phantom voxels; small nuclei are a few voxels. `spatial std` is NaN for single-voxel regions.
- **MC σ vs spatial std**: `MC σ` is the statistical error on the region-mean dose (shrinks as 1/√histories); `spatial std` is the biological dose spread across the region (does not). They are distinct — do not read `spatial std` as an error bar.
- **Dose model**: relative regional dose from the 6 MeV run; absolute Gy is per simulated primary, not calibrated MU.
- Generic subcortical envelopes (cerebral WM/cortex, ventricles) are dropped so deep-gray nuclei are not swamped.
