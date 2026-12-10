# Stage-0 — Analytic dose-sensitivity scoping

> **Status:** screening result, not a Monte Carlo result. Numbers from
> `scripts/dose_sensitivity_scoping.py`. The `mu_en/rho` digits are standard
> NIST (Hubbell & Seltzer, NISTIR 5632) values transcribed for screening and
> **must be re-verified against NIST XCOM before any publication**; the
> qualitative conclusions are robust to that precision.

## Why this exists

Track B of the project claims that *better tissue characterisation changes the
delivered dose in a measurable way* in the presence of pathology. Before writing
a single line of Geant4, we must know whether that claim is physically alive and
at which photon energy. This is the go/no-go gate for Track B.

## Method

Under charged-particle equilibrium, the local dose delivered by the *same* photon
fluence scales with the mass energy-absorption coefficient:

```
D_medium / D_water  ≈  (mu_en/rho)_medium / (mu_en/rho)_water
```

This screening ratio captures the energy-absorption contrast (the term where
atomic number Z matters). It does **not** capture (a) upstream fluence
attenuation, which *adds* to the same trend for dense/high-Z inserts, nor (b)
CPE breakdown at air cavities and interfaces, which is a **geometric** effect
only a full Monte Carlo can quantify. So: a material that already looks
irrelevant here will not be rescued by Monte Carlo; a material that looks
relevant must still be confirmed by Monte Carlo (Stage 2).

## Result — local dose contrast vs water

| Material (D_mat/D_water) | 30 keV | 60 keV | 100 keV | 150 keV | 2 MeV | 6 MeV |
|---|---:|---:|---:|---:|---:|---:|
| Soft tissue (ICRU-44) | 0.99 | 1.01 | 1.00 | 1.00 | 1.00 | 1.00 |
| **Calcification** (bone proxy) | **5.09** | **3.13** | **1.56** | **1.10** | 0.94 | 0.96 |
| Air cavity (per-mass) | 0.96 | 0.95 | 0.91 | 0.90 | 0.93 | 0.93 |
| Pure iron (reference) | 12.57 | 9.00 | 3.34 | 1.53 | 0.95 | 1.04 |

### Iron-loaded brain tissue (water + dilute Fe) — realistic concentrations

| Fe loading | 30 keV | 60 keV | 100 keV | 150 keV | 2 MeV | 6 MeV |
|---|---:|---:|---:|---:|---:|---:|
| Normal (0.05 mg/g) | 1.001 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| Pathological (0.5 mg/g) | 1.006 | 1.004 | 1.001 | 1.000 | 1.000 | 1.000 |
| Aggressive (1 mg/g) | 1.012 | 1.008 | 1.002 | 1.001 | 1.000 | 1.000 |

## Interpretation — the three honest conclusions

1. **Iron / susceptibility is dosimetrically negligible at every clinical energy.**
   Pure iron has an enormous coefficient at kV (×12.6 at 30 keV), but physiological
   and pathological brain iron is measured in **mg/g** (≤0.05 % by mass). Diluted to
   real concentrations the dose contrast is **≤1.2 % even at 30 keV** and vanishes at
   MV. This is the key result: the signal a phasor/T2\*/QSM acquisition detects best
   is the one the dose is least sensitive to. **A "phasor sees iron → changes dose"
   story is physically dead.**

2. **Macroscopic calcification is the only composition-driven dose mover, and only at
   kV.** Bone-like calcified tissue enhances local dose by **+400 % at 30 keV**,
   +10 % at 150 keV, and **−4 % at 6 MeV** (high-Z absorption is washed out once
   Compton dominates). So a composition finding requires **kV energies**; at 6 MV the
   composition contrast collapses to a few percent.

3. **Soft-tissue pathology (cyst, edema, necrosis) is water-like (±1 %) at all
   energies.** No finding there. **Air cavities** show a per-mass ratio near unity but
   a real effect that is **geometric** (density 10³× lower → build-up and scatter
   deficit); this is energy-independent in character and **can only be settled by
   Monte Carlo (Stage 2)** — it is the one 6 MV effect worth simulating.

## Go / no-go for Track B (pre-registered)

**Threshold:** a finding requires regional mean-dose change > 2 % **or** γ(2 %/2 mm)
fail in > 5 % of voxels, bulk vs true material.

| Energy | Composition finding (calcification) | Geometry finding (air cavity) | Verdict |
|---|---|---|---|
| **6 MV** (current frozen plan) | dead (≤ ±5 %) | plausible — MC only | Track B survives **only as an air-cavity geometric study**; not a tissue-characterisation story. |
| **kV (≈30–100 keV)** | alive (calcification ×1.5–5) | plausible | Track B alive, but the energy is **imaging / kV dose**, a niche distinct from radiotherapy. |

## Consequence for the phasor question (derived, not assumed)

The phasor's flagship target (iron/susceptibility) does **not** drive dose. But the
result does *not* kill every phase-based link — it redirects it:

- The only composition-driven, dose-relevant species is **calcification**, which on
  T2\*/SWI looks identical to iron (both hypointense). **Phase / QSM (a phasor-family,
  phase-based method) distinguishes them by sign** — calcification is diamagnetic,
  iron paramagnetic.
- So the *defensible* phasor role is **disambiguation**: separate calcification (kV
  dose-relevant) from iron (dose-irrelevant) where intensity-only imaging cannot, then
  feed only the dose-relevant species into the material map. This is a narrow, honest
  niche tied to **kV** dose — not the broad "phasor → dose" claim we started from.

## Recommendation to the project

1. If the project **stays at 6 MV**: drop the tissue-composition arm of Track B; keep
   the reproducible pipeline (Track A) and, at most, an **air-cavity geometric
   sensitivity** sub-study. The phasor does **not** enter — saying so is the honest
   outcome.
2. If a genuine composition + phasor story is wanted, it requires committing to **kV
   energies** and reframing as **calcification-aware kV dosimetry with phase/QSM
   disambiguation** — a coherent but niche contribution.
3. Either way, **confirm with Monte Carlo (Stage 2)** before claiming anything: the
   air-cavity geometric effect in particular is invisible to this screening.

## Reproduce

```bash
python scripts/dose_sensitivity_scoping.py
# -> reports/scoping/dose_sensitivity_scoping.csv
```
