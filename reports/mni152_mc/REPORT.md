# Stage C — real MNI152 brain anatomy, end-to-end (2026-06-09)

Closes the synthetic→real anatomy gap. Full pipeline on real brain anatomy:

```
ICBM152 2009 GM/WM/CSF tissue priors (nilearn)
  → make_mni152_phantom.py (downsample x3, argmax → labels, + material_map)
  → tissue_labels.nii.gz (RAS)
  → build_tissue_labels_mha.py (RAS→LPS) → tissue_labels.mha
  → Geant4 voxel_phantom (run.config.mni152, G4PhantomParameterisation)
  → dose dump → verify_phantom_dose.py
```

- Grid: **65×77×63 @ 3 mm** (≈315k voxels), 4 materials (air, CSF, GM, WM),
  69 854 brain voxels. Beam: 6 MeV, 3M primaries.
- Verification (`verify_phantom_dose.py`): **PASS**
  - shape match 65×77×63 (asymmetric on all three axes → strong anti-transposition);
  - per-tissue mean dose WM 8.6e-8 > GM 7.6e-8 > CSF 7.1e-8 Gy, air 8× lower;
  - per-voxel air/tissue ratio 0.18 → labels spatially aligned with dose;
  - central-axis depth dose shows real anatomy along the beam: low at entry
    (air/scalp), rising into the parenchyma (~0.5→0.97), plateau, fall on exit.

The Geant4 voxel-phantom path is therefore validated on **real MNI152 anatomy**, not
just the synthetic ellipsoid. Natural extensions: add a skull/bone class (needs a
separate skull segmentation), run at native 1 mm, and overlay the Stage-2
heterogeneity inserts (calcification / air cavity) inside the real anatomy.
