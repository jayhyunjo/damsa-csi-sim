# Corrections to the CsI light-yield simulation

Branch `fix-sr90-spectrum`. Everything here is additive and self-contained:
the new tables live in `bnl30t/ratdb/BNL30T/`, which ratpac-two loads
automatically as the experiment directory, so **no stock ratpac-two ratdb file
needs to be overwritten any more** (the old README step 2 is obsolete).

## 1. The beta spectrum was flat, not Sr-90/Y-90   [the main bug]

The original macro:

```
/generator/add combo gun2:point:poisson
/generator/vtx/set e- 0.0 0.0 -1.0 0.0 0.546 2.28
```

`gun2` takes `pname px py pz angle E1 E2`, so this is a **pencil beam** along
-z with kinetic energy drawn **flat between 0.546 and 2.28 MeV**
(ratpac-two `doc/users_guide/generators/vertex/gun2.rst`, and
`GLG4VertexGen_Gun2::SetState`).

0.546 and 2.28 are the **endpoints** of the two decays in the chain
(Sr-90 -> Y-90, Q=0.546; Y-90 -> Zr-90, Q=2.28), not a range. Each is the top
of its own beta spectrum and both spectra start at zero.

A flat spectrum on [0.546, 2.28] has mean 1.413 MeV; times ~94% containment
that is 1.33 MeV -- exactly the <E_dep> quoted on the slides.

**Fix:** `bnl30t/analysis/make_sr90_spectrum.py` builds the true combined
spectrum (one beta per event, 50/50 Sr-90/Y-90, first-forbidden unique shape)
into `SPECTRUM[Sr90Y90]`, used via the `spectrum` vertex generator:

```
/generator/add combo spectrum:point:poisson
/generator/vtx/set e- Sr90Y90
```

`SPECTRUM[Sr90Y90_allowed]` uses the allowed shape instead; the two bracket
the beta-shape uncertainty (~4% on the mean).

Note `spectrum` emits **isotropically**, which is also more realistic than the
original pencil beam. Macros B vs A separate the angular effect from the
spectral one.

## 2. The 16 PE threshold was applied at the wrong light-yield scale

The simulation assumes `LIGHT_YIELD: 3500`, so a 16 PE cut in simulation space
corresponds to ~0.57 MeV deposited. At the measured yield (~2700) the real
16 PE threshold sits at ~0.75 MeV. The simulation therefore kept softer events
than the measurement did.

**Fix:** `bnl30t/analysis/analyze.py` applies the cut at
`16 * LY_sim / LY_measured` and iterates to a fixed point, since `LY_measured`
is the thing being solved for.

## 3. RINDEX wavelength array was not monotonic

`RINDEX_value1` for `CsI_crystal` ended `..., 737.1, 900.2, 802.8` -- the last
two entries are swapped. Fixed in `BNL30T/CSI_OPTICS.ratdb`.

## 4. Reemission probability 0.8 on a pure crystal

`REEMISSION_PROB` was 0.8 below 345 nm, flagged in the file itself as
`FIXME using LAB+PPO values!`. That is a liquid-scintillator wavelength-shifting
model; a pure crystal has no such channel. Worse, `SCINTILLATION_WLS` was listed
in `PROPERTY_LIST` with all its values commented out -- `Materials.cc` silently
skips a listed-but-missing property, so the file loaded with an 80% reemission
probability and no reemission spectrum defined.

**Fix:** `REEMISSION_PROB` -> 0, `SCINTILLATION_WLS` removed from `PROPERTY_LIST`.

## 5. The PDE curve is ambiguous by exactly a factor of 2

`practice.mac` has two `EFFICIENCY_value2` lines. The **active** one peaks at
0.25 (0.145 at 310 nm); the **commented-out** one directly above is element-wise
exactly 2x, peaks at 0.50 (0.29 at 310 nm), and matches both the HPK
S13360-*075* datasheet and slide 2's "PDE @ 310 nm ~ 30-35%".

Since LY ~ 1/eta ~ 1/PDE this is a factor of 2 on the final answer. Macros A-E
use the datasheet curve; macro F repeats C with the halved curve so the two can
be compared against the quoted eta = 0.0080.

## 6. Absorption length was a plastic-scintillator value

The file carried `ABSLENGTH = 1200 mm` flat, with the original author's own
comment `//FIXME using EJ-230 attenuation since no listed value for EJ-228`
-- i.e. an EJ-230 **plastic scintillator** number standing in for CsI.

Absorption length is a fixed material property, so this is not a tunable knob;
the point is simply that the value in the file was never a CsI value. Replaced
with **330 mm**, the measured decay length for 310 nm light in CsI
(arXiv:hep-ex/0105006). Undoped CsI's absorption bands lie below 300 nm, so the
310 nm fast component propagates with little self-absorption -- CsI really is
fairly transparent at its own emission wavelength.

Effect on the result: **+8%** on the extracted light yield (2049 -> 2204).
Worth fixing, but far smaller than the crystal-SiPM gap.

Two caveats are written into the ratdb comment: it is a literature analogue
rather than a measurement of these crystals (vendor transmission data would be
better), and the steep rise in absorption below 300 nm is deliberately not
modelled, which is a further ~10% one-directional reduction in eta.

## Not fixed -- still placeholders

Flagged as `FIXME` in the original and left alone because no measured CsI
values were available. All of these feed eta:

| property | current value | provenance |
|---|---|---|
| `RSLENGTH` | | LAB+PPO |
| `SCINTMOD` (Birks) | 0.074 mm/MeV | LAB+PPO |
| `SCINTWAVEFORM` | single 1.4 ns | real pure CsI has a few-to-tens-of-ns fast component plus a us-scale slow one |

Also unmodelled: the crystal surface finish (Geant4 defaults to perfectly
polished, since no `G4OpticalSurface` is attached -- the `finish: "ground"` key
on a material entry is inert without `surface: 1`), the optical coupling
between crystal and SiPM (simulation has an air gap; grease would change eta a
lot), and SiPM optical crosstalk (absent from ratpac-two entirely, but present
in the measured PE -- `analyze.py` takes a `crosstalk` argument to show the size).

## Running

```bash
source /path/to/ratpac-two/ratpac.sh
mkdir run && cd run
ln -s /path/to/csi-sim/bnl30t/ratdb/BNL30T BNL30T
ln -s /path/to/csi-sim/bnl30t/macros macros
for m in A_flat_pencil B_flat_iso C_sr90 D_sr90_allowed E_sr90_contact F_sr90_halfpde; do
  rat -s 12345 -o $m.ntuple.root macros/$m.mac
done
python3 /path/to/csi-sim/bnl30t/analysis/analyze.py .
```

| macro | spectrum | direction | source z | PDE |
|---|---|---|---|---|
| A | flat 0.546-2.28 | pencil -z | 11 mm | datasheet |
| B | flat 0.546-2.28 | isotropic | 11 mm | datasheet |
| C | Sr-90/Y-90 | isotropic | 11 mm | datasheet |
| D | Sr-90/Y-90 allowed | isotropic | 11 mm | datasheet |
| E | Sr-90/Y-90 | isotropic | 5.1 mm (contact) | datasheet |
| F | Sr-90/Y-90 | isotropic | 11 mm | halved |

A is the original physics, kept as a cross-check that the toolchain reproduces
<E_dep> ~ 1.33 MeV. **E is the configuration to quote** -- the slides say the
source sits directly on the crystal, and with isotropic emission (unlike a
pencil beam) the standoff matters.
