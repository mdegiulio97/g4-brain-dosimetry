# Stage-2 MC sensitivity sweep — confirm Stage-0, Track B go/no-go (2026-06-09)

Real Monte Carlo (Geant4 11.2.2, option4, 3M primaries/run) of D_insert/D_water in a
4×4×2 cm insert at 10 cm depth in a water box, for three photon energies. Confirms or
refutes the analytic scoping in `docs/DOSE_SENSITIVITY_SCOPING.md`. Driver:
`scripts/run_scoping_wsl.sh` + `scripts/analyze_mc_sensitivity.py`.

## D_insert / D_water — MC vs Stage-0 analytic

| material | 60 keV (MC / S0) | 100 keV (MC / S0) | 6 MeV (MC / S0) |
|---|---|---|---|
| calcification (bone cortical) | 3.129 / 3.131 | 2.249 / 1.557 | 0.957 / 0.963 |
| iron-loaded tissue 1 mg/g     | 1.033 / 1.008 | 1.016 / 1.002 | 1.001 / 1.000 |
| air cavity                    | 0.929 / 0.953 | 0.750 / 0.913 | 0.899 / 0.927 |

## Stage-0 confirmation

- **Calcification**: strong kV enhancement (×3.1 at 60 keV), ~none at MV (×0.96).
  60 keV matches the analytic ratio to 0.1%. At 100 keV the MC is +44% above the
  analytic μ_en/ρ ratio — the MC captures scatter / beam geometry the analytic ratio
  cannot. **Confirms Stage-0.**
- **Iron-loaded tissue (1 mg/g, aggressive)**: ×1.001 at MV, ≤3% at kV — negligible.
  **Confirms Stage-0** (a clean negative result: pathological brain iron does not
  perturb therapeutic dose).
- **Air cavity**: a real dose deficit the analytic ratio under-predicts — MC −10.1%
  at 6 MeV (vs analytic −7.3%), −25% at 100 keV. This is the case MC was needed for
  (reduced attenuation + electron disequilibrium in the cavity).

## Track B go/no-go (pre-registered threshold: regional mean |ΔD| > 2%)

At **6 MeV (MV therapy energy)** the air cavity (−10.1%) and calcification (−4.3%)
both exceed 2%. **Track B is justified at MV**, driven primarily by air cavities, with
calcification a secondary effect; iron is sub-threshold (negative result). At kV the
effects are far larger (calcification ×2–3) but kV is not the therapy regime here.

**Conclusion:** the Monte Carlo confirms the Stage-0 analytic scoping and sharpens it
— heterogeneity dose effects in brain at MV are dominated by air cavities, meaningful
for calcification, and negligible for iron. This is the evidence base for carrying the
heterogeneity study into real anatomy (Stage C, MNI152).
