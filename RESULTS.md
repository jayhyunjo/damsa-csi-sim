# Corrected CsI absolute light yield

ratpac-two 2.3.0-29-g27966eb, Geant4 11.2.1. Seven configs, 30k events each
(A: 4k, F: 15k). See CORRECTIONS.md for what was fixed and why.

## Configuration to quote: E

Sr-90/Y-90 beta spectrum (first-forbidden unique), isotropic emission, source
resting on the crystal face, HPK S13360-6075CS datasheet PDE curve.

    eta                        = 0.01141
    <E_dep> above threshold    = 1.231 MeV
    threshold                  = 16 PE at the MEASURED light-yield scale
                                 (fixed-point iterated, not the sim's LY=3500)

(ABSLENGTH now 330 mm, see below. The earlier 2051 used the 1200 mm EJ-230
placeholder.)

| crystal | <N_PE> | LY old | LY final |
|---------|--------|--------|----------|
| 4.1.2   | 28.41  | 2670   | 2024 |
| 4.1.3   | 30.62  | 2878   | 2267 |
| 4.1.4   | 33.71  | 3168   | 2611 |
| 4.2.1   | 29.29  | 2753   | 2109 |
| 4.2.2   | 30.20  | 2838   | 2204 |
| 4.3.3   | 30.97  | 2911   | 2293 |
| 4.3.4   | 31.51  | 2961   | 2365 |
| 4.4.2   | 28.33  | 2663   | 2018 |
| 4.4.4   | 29.63  | 2785   | 2163 |
| **mean**|        | **2847** | **2228** |
| rms     |        | 149    | 175  |

### Generator validated against DECAY0

The analytic SPECTRUM[Sr90Y90] was cross-checked against ratpac's DECAY0
tables (macros I_Sr90.mac + I_Y90.mac, combined 50/50, identical geometry).
DECAY0 uses near-allowed shapes (SCorF tilts -0.032 and -0.0078) rather than
the first-forbidden unique factor used in make_sr90_spectrum.py.

| | <KE> per beta | eta | <E_dep>\|thr | LY mean |
|---|---|---|---|---|
| analytic SPECTRUM[Sr90Y90] | 0.5852 MeV | 0.01141 | 1.2308 | 2228 |
| DECAY0 Sr90+Y90 50/50      | 0.5681 MeV | 0.01144 | 1.2346 | 2213 |
| literature mean per beta   | 0.5653 MeV | - | - | - |

DECAY0 reproduces the literature mean to 0.5%; the analytic spectrum is 3.5%
high. But the two agree on the final light yield to **0.7%**, because the 16 PE
threshold removes the low-energy region where the shapes differ most.

=> the beta-shape systematic is **<1%**, not the 9% previously estimated from
the C/D bracket (the "allowed" variant D was itself a poor model, 10% low on
the Sr-90 mean, which inflated that spread).

## All configs

| cfg | spectrum | direction | src z | PDE | eta | <E_dep>\|thr | LY 4.1.2 |
|-----|----------|-----------|-------|-----|-----|------------|----------|
| A | flat (original) | pencil | 11 mm | CS | 0.01250 | 1.528 | 1487 |
| B | flat | isotropic | 11 mm | CS | 0.01186 | 1.477 | 1621 |
| C | Sr-90/Y-90 | isotropic | 11 mm | CS | 0.01173 | 1.241 | 1952 |
| D | Sr-90/Y-90 allowed | isotropic | 11 mm | CS | 0.01161 | 1.161 | 2108 |
| E | Sr-90/Y-90 | isotropic | contact | CS | 0.01238 | 1.247 | 1841 |
| F | Sr-90/Y-90 | isotropic | 11 mm | CS/2 | 0.00589 | 1.213 | 3974 |
| G | diagnostic, PDE = 1 | isotropic | 11 mm | 1.0 | 0.03478 | - | - |

## Validation

1. **The old <E_dep> = 1.33 MeV is reproduced.** Config A cut at
   16/(0.0080 x 3500) = 0.571 MeV gives 1.3439 MeV. So the old number was the
   flat spectrum PLUS the threshold applied at the simulation's assumed light
   yield instead of the measured one. Containment is 0.765, not 0.94.

2. **eta factorises cleanly.** eta(C)/eta(F) = 1.990 for an exactly 2x PDE
   change, so ratpac applies the PDE as a pure multiplicative factor -- no
   hidden reflection double-count.

3. **Photon transport is independently confirmed.** Config G (PDE forced to 1)
   gives arrival = 0.03478; an independent analytic ray-trace predicts 0.0343,
   agreeing to 1.4%. eta(C)/eta(G) = 0.337 vs the nominal emission-weighted
   datasheet PDE of 0.314, agreeing to 7%.

## Surface finish: measured, and bidirectional

The crystal boundary in the baseline is **perfectly polished**, and not by
choice. Three confirmations:

  1. `practice.geo` has no `surface:` field on the crystal, so GeoSolidFactory
     never creates a G4LogicalSkinSurface.
  2. `finish: "ground"` in the OPTICS entry is inert -- Materials.cc only reads
     `finish` inside `if (isOpticalSurface)`, which needs `surface: 1`.
  3. G4OpBoundaryProcess.cc:312-314 sets `fModel = glisur; fFinish = polished;`
     BEFORE the surface lookup, and overrides them only if a surface is found.

(David's deck says "changed Finish to ground from default" -- same trap. His
runs were polished too.)

BNL30T/CSI_SURFACE.ratdb + practice_ground_*.geo now attach a real ground skin
surface so this can be measured rather than assumed:

| surface | polish | eta | eta rel | LY mean | LY shift |
|---------|--------|---------|---------|---------|----------|
| polished (baseline) | -   | 0.01141 | 1.000 | 2228 | +0.0% |
| ground  | 0.9 | 0.01296 | 1.136 | 1959 | -12.1% |
| ground  | 0.5 | 0.01184 | 1.038 | 2174 | -2.4% |
| ground  | 0.1 | 0.01011 | 0.887 | 2544 | +14.2% |

**This is non-monotonic, and it is physical.** In a perfect rectangular box TIR
conserves direction cosines, so the ~45% of photons outside every escape cone
stay trapped forever. Mild roughness breaks that and releases trapped light
near the readout face, only 10 mm from the source, so eta goes UP 14%. Heavy
roughness randomises directions and the light diffuses out the sides over the
120 mm length before reaching the SiPM, so eta goes DOWN 11%.

=> surface finish is a **two-sided -12 / +14%** systematic, NOT the one-sided
upward term previously assumed. The earlier claim that "every unquantified
term pushes the same way, so 2228 is a floor" was wrong on this point; the
crystal-SiPM gap is still one-sided up, but surface finish is not.

## Systematics (listed, not corrected)

| source | rough size |
|--------|-----------|
| PDE digitisation on the 280-340 nm edge (+-30%) | 20% |
| SiPM crosstalk present in <N_PE>, not removed | -7 to -20% (one-sided) |
| Beta spectrum shape (validated against DECAY0) | <1% |
| Crystal-SiPM gap, 0 -> 1 mm | 8% |
| Source standoff (contact vs 6 mm) | 5% |
| MC statistics | 2% |
| CsI ABSLENGTH / RSLENGTH / Birks still EJ-230 + LAB+PPO placeholders | not quantified |
| Crystal surface finish (polished vs ground, measured) | -12 / +14% |
| Optical coupling (air gap assumed; grease would change eta a lot) | not quantified |

Quadrature sum of the quantified two-sided terms: **24%**.

56% of all DETECTED photons come from 280-340 nm, which is why the UV edge of
the PDE curve dominates.

## Sensitivity to the unverified optical inputs

Two inputs that nobody has measured dominate eta, and BOTH are one-directional:
if the simulation collects more light than reality, the true LY is HIGHER.

### CsI bulk absorption (macros H_abs*.mac, 6k events each)

The 1200 mm currently in the file is an EJ-230 PLASTIC SCINTILLATOR placeholder.

| ABSLENGTH | eta | rel | LY (9-crystal mean) |
|-----------|---------|-------|------|
| 2000 mm   | 0.01284 | 1.036 | 1978 |
| 1200 mm   | 0.01239 | 1.000 | 2049 |
| 400 mm    | 0.01166 | 0.941 | 2178 |
| 150 mm    | 0.01055 | 0.852 | 2406 |
| 60 mm     | 0.00937 | 0.756 | 2710 |

Leverage is limited because the source sits 10 mm from the readout face, so
most detected light travels only ~10-30 mm. Reaching 3200 by absorption alone
would need ABSLENGTH ~30 mm, i.e. a visibly cloudy crystal.

(Consistency check: H_abs1200, 6k events seed 999, gives eta = 0.01239 against
E_sr90_contact, 30k events seed 12345, eta = 0.01238 -- agreement 1.001.)

### Crystal-SiPM gap (analytic ray-trace, calibrated to ratpac)

The 0.5 mm in the macro is simply where the PMT was placed; it was never measured.

| gap | eta | LY |
|-----|---------|------|
| 0 mm   | 0.01217 | 2086 |
| 0.5 mm | 0.01171 | 2168 |
| 1 mm   | 0.01126 | 2255 |
| 2 mm   | 0.00969 | 2620 |
| 2.9 mm | 0.00793 | 3200 |
| 4 mm   | 0.00633 | 4011 |

A ~3 mm effective gap closes the entire gap to the reference on its own.
A modest combination (1.5 mm gap + 150 mm absorption) already gives ~2700,
before any allowance for real surface finish.

## Caveat on the reference comparison

The corrected 2051 +- ~490 ph/MeV sits below the 3200 +- 400 quoted on the old
slides. Before calling that a discrepancy, check what integration gate that
reference corresponds to: pure CsI has a fast UV component plus a much slower
one, and a shaper that captures only the fast component should be compared
against a fast-component number, not total light.
