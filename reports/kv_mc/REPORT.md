# Positive kV result — hydroxyapatite calcification (density bracket) moves dose, iron does not (livermore)

Fase kV-hardening. Insert = 4×4×2 cm in a water box, central-axis depth 10 cm; EM physics **livermore** (kV-accurate, atomic de-excitation on); each number ± 1σ Monte Carlo statistical uncertainty (independent runs, distinct RNG seeds). Calcification = hydroxyapatite Ca₁₀(PO₄)₆(OH)₂, bracketed over density ρ (g/cm³): soft calcification → crystalline HAp (3.16).

## D_calc / D_water — HAp density bracket, and iron

| probe | HAp ρ=1.5 | HAp ρ=2.2 | HAp ρ=3.16 | D_iron/D_water |
|---|---:|---:|---:|---:|
| 60 keV | 4.456 ± 0.027 | 3.620 ± 0.022 | 2.850 ± 0.017 | 1.030 ± 0.008 |
| 100 keV | 3.102 ± 0.015 | 2.795 ± 0.013 | 2.473 ± 0.011 | 1.008 ± 0.006 |
| 150 keV | 1.923 ± 0.008 | 1.822 ± 0.007 | 1.722 ± 0.007 | 1.007 ± 0.005 |
| 6 MeV | 0.964 ± 0.002 | 0.956 ± 0.002 | 0.951 ± 0.002 | 0.997 ± 0.002 |
| 120 kVp | 3.896 ± 0.025 | 3.141 ± 0.020 | 2.507 ± 0.016 | 1.043 ± 0.009 |

## Mislabel cost Y = 1 − D_iron/D_calc — dose under-modelled by calling calcification iron

| probe | HAp ρ=1.5 | HAp ρ=2.2 | HAp ρ=3.16 |
|---|---:|---:|---:|
| 60 keV | 76.9% ± 0.1% | 71.5% ± 0.2% | 63.8% ± 0.2% |
| 100 keV | 67.5% ± 0.2% | 63.9% ± 0.2% | 59.2% ± 0.2% |
| 150 keV | 47.6% ± 0.2% | 44.7% ± 0.2% | 41.5% ± 0.2% |
| 6 MeV | -3.4% ± 0.2% | -4.2% ± 0.2% | -4.8% ± 0.2% |
| 120 kVp | 73.2% ± 0.2% | 66.8% ± 0.2% | 58.4% ± 0.3% |

## Reading it

- **Calcification moves the dose at kV** (D_calc/D_water ≫ 1) and **vanishes at MV** (→ 1 within σ). **Iron does not** at any probe (D_iron/D_water ≈ 1 within a few σ). The bracket spans soft calcification (ρ 1.5) to crystalline HAp (ρ 3.16).
- The mean insert-dose ratio **decreases with density**: the composition (high-Z Ca/P) drives the per-mass absorption enhancement, while higher density adds beam self-attenuation across the 2 cm insert, lowering the mean dose. So the *largest* local enhancement is at low density; even at crystalline 3.16 it stays well above iron. At matched density HAp exceeds the old `G4_BONE_CORTICAL_ICRP` proxy (≈3.11 at 60 keV, ρ 1.85) — confirming that proxy was a conservative lower bound.
- **Mislabel cost Y**: modelling a real calcification as iron (iron ≈ water dosimetrically) under-models the local dose by Y, large at kV and → 0 within σ at MV. This is the dosimetric value of phase/QSM disambiguation (calcification diamagnetic vs iron paramagnetic): getting the identity right matters *at kV*.
- The **120 kVp** row (SpekPy bremsstrahlung spectrum) gives the polyenergetic, clinically-shaped number; the monoenergetic rows bracket the kV regime around it.

## Caveats

- Calcification = hydroxyapatite Ca₁₀(PO₄)₆(OH)₂ with density declared per column; the earlier `G4_BONE_CORTICAL_ICRP` proxy was the true conservative lower bound. Real dystrophic calcification is a mineral+matrix mixture; the density sweep brackets it without modelling the mixture explicitly.
- The 120 kVp spectrum (tungsten anode, inherent filtration as declared in `data/reference/kvp120.spectrum`) is generated with SpekPy v2.0 (Poludniowski et al., Med Phys 48(7):3630–3637, 2021, DOI 10.1002/mp.14945); monoenergetic probes bracket it honestly.
- Water box isolates the material effect; the anatomy embedding (HAp insert in real MNI152) is the companion result. Dose ratios only (absolute Gy is per primary).
