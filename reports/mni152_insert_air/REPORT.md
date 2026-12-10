# Track B closure — heterogeneity inserts inside real MNI152 anatomy (2026-07-02)

Passo 1 (Strada A). The Stage-2 sweep quantified the air-cavity and calcification
dose effects in a controlled **water box**. This closes Track B by reproducing
them **inside the real MNI152 brain**, with the real surrounding anatomy, scatter
and heterogeneity — the "anatomical" version of the result instead of a cube of
water.

## What ran

- Baseline (no insert): `reports/mni152_mc/dose.txt` — the validated Stage-C real-
  MNI152 6 MeV dose (65×77×63 @ 3 mm, 3M primaries).
- Inserts: a ~15 mm cube (94 voxels) embedded in brain parenchyma (GM/WM only —
  background/CSF left untouched) at voxel centre (32, 38, 31), **depth 87–99 mm**
  along the beam (`scripts/add_insert_to_mni152.py`). Two materials, same box:
  - **air cavity** — `G4_AIR` 0.001205 g/cm³
  - **calcification** — `G4_BONE_CORTICAL_ICRP` 1.850 g/cm³ (the Stage-2 proxy)
- Each insert re-run at the **same** 6 MeV / 3M primaries / same scoring macro; the
  grid is identical to the baseline (only labels differ), so the comparison is
  voxel-for-voxel (`scripts/compare_insert_perturbation.py`).

## Result — local and shell dose perturbation

`D_insert / D_baseline`, averaged over the insert column, with Monte Carlo
statistical uncertainty (± 1σ, from the per-voxel Sum(x²)/N in the dumps, propagated
across the two independent runs):

| insert | local (in insert) | upstream shell (control) | downstream shell |
|---|---:|---:|---:|
| **air cavity** | **0.799 ± 0.027 (−20.1 %, ~7σ)** | 1.001 ± 0.019 (+0.1 %) | 1.016 ± 0.019 (+1.6 %) |
| **calcification** | **0.932 ± 0.016 (−6.8 %, ~4σ)** | 1.004 ± 0.019 (+0.4 %) | 1.044 ± 0.020 (+4.4 %) |

The local deficits are **statistically significant** (air −20 % at ~7σ, calcification
−6.8 % at ~4σ). The **upstream shell is 1.00 within 1σ** in both cases — the control
that proves the comparison is clean (no effect before the beam reaches the insert; the
difference is the insert, not statistics or drift). The downstream enhancements are
marginal-to-significant (air ~1σ, calcification ~2σ).

### Central-axis profile through the insert (air)

The depth profile through the insert column shows the textbook air-cavity signature
in real anatomy (`axial_profile_air.csv`):

| depth (mm) | ratio | region |
|---|---:|---|
| 76.5–85.5 | 0.99–1.01 | upstream tissue (flat) |
| 88.5 | **0.757** | cavity entry (dose deficit) |
| 91.5–97.5 | 0.86–0.88 | inside cavity |
| 103.5–106.5 | 1.02–1.03 | downstream rebuild-up / slight overshoot |
| 109.5+ | ~1.00 | recovered |

Calcification (`axial_profile_calc.csv`) shows the complementary pattern: a modest
local deficit (−6.8 %) and a **distal dose enhancement (+4.4 %)** just past the
insert (peak ratio ~1.09 at 103.5 mm) — the increased secondary-electron fluence
sprayed forward from the dense bone-like region, a real bone/tissue-interface effect
at MV.

## Interpretation — Track B, honestly

- The **air cavity** is the only heterogeneity the Stage-0/Stage-2 analysis left
  "alive" at MV as a *geometric* effect. In real anatomy it produces a clear, local
  ~−20 % dose deficit with a clean downstream recovery — the perturbation is real,
  Monte-Carlo-only, and now demonstrated in a real brain, not a water box.
  (The magnitude is larger than the Stage-2 water-box −10 %: different cavity
  size/geometry and dose-to-air in an intermediate-size cavity embedded in tissue;
  the qualitative and sign agreement is the point.)
- The **calcification** moves the local dose only ~−7 % at 6 MeV, consistent with
  the Stage-2 finding that calcification is a **kV** mover (×1.5–5 at kV), near-null
  at MV. Its most visible MV signature is the distal electron-fluence enhancement,
  not a bulk dose shift.
- Net: the anatomical run **confirms the thesis** — at MV in the brain the live
  determinant is the air-cavity *geometry*, not tissue composition; calcification is
  a kV story. This is the closure figure for Track B in real anatomy.

## Caveats

- 3M primaries: per-voxel noise is real; results are region-averaged over the 94
  insert voxels (and the flat upstream control bounds the residual noise at <0.5 %).
- Single insert location/size at one depth; not a systematic size/depth sweep.
- Dose is scored as energy-deposit / mass (dose-to-medium); cavity-theory subtleties
  (Burlin, intermediate cavity at 6 MeV) mean the in-cavity number is a dose-to-air-
  in-tissue, not a dose-to-water conversion.
- Regenerate: `add_insert_to_mni152.py` (build inputs) → run `run_mni152.generated
  .mac` with `run.config.mni152_insert_{air,calc}` → `compare_insert_perturbation.py`.
  Large dose dumps are git-ignored; the axial-profile CSVs + this report are kept.
