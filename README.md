# CsI light yield simulation

Geant4/ratpac-two package for measuring the **absolute light yield of the DAMSA
CsI crystals**. The simulation supplies the two quantities that cannot be
measured directly on the bench, and the bench supplies the third:

```
                   <N_PE>
    LY  =  ---------------------
             eta * <E_dep>
```

| symbol | meaning | where it comes from |
|--------|---------|---------------------|
| `<N_PE>`  | mean detected photoelectrons above the trigger threshold | bench measurement (Sr-90 + CsI + SiPM) |
| `eta`     | photon-to-PE efficiency: detected PE / scintillation photons generated | this simulation |
| `<E_dep>` | mean energy deposited in the crystal, for events above threshold | this simulation |

The setup is a 10 x 10 x 120 mm CsI bar, unwrapped, with a 6 x 6 mm Hamamatsu
S13360-6075CS SiPM on one end face and a Sr-90 source resting on the crystal
10 mm from the readout end.

Branch `fix-sr90-spectrum` contains a substantially corrected configuration;
see `CORRECTIONS.md` for what changed and `RESULTS.md` for the numbers.

---

## Requirements

Verified working on:

| package | version |
|---------|---------|
| ratpac-two | 2.3.0 (`2.3.0-29-g27966eb`) |
| Geant4 | 11.2.1 |
| ROOT | 6.38.04 |
| Python | 3.13 with `uproot` and `numpy` |

The original study used ratpac-two 2.1.1 and Geant4 11.4.0. Nothing in the
PMT, materials or optical-surface code changed between v2.1.1 and 2.3.0
(`git log v2.1.1..HEAD` on those files is empty), so either should work, but
only 2.3.0 has actually been run.

---

## Installation

**You no longer need to overwrite any stock ratpac-two files.** Everything this
package needs lives in `bnl30t/ratdb/BNL30T/`, which ratpac-two loads
automatically as the experiment directory. (The old instructions told you to
back up and replace `MATERIALS.ratdb`, `OPTICS.ratdb` and friends — that step
is obsolete and should not be done.)

1. Build ratpac-two, Geant4 and ROOT, and source the ratpac setup script:

   ```bash
   source /path/to/ratpac-two/ratpac.sh
   which rat     # should now resolve
   ```

2. Make a working directory and link the two inputs into it. ratpac looks for
   the experiment directory **relative to where you run `rat`**, so the symlink
   name `BNL30T` matters:

   ```bash
   mkdir run && cd run
   ln -s /path/to/csi-sim/bnl30t/ratdb/BNL30T BNL30T
   ln -s /path/to/csi-sim/bnl30t/macros      macros
   ```

3. Smoke test:

   ```bash
   sed 's|/run/beamOn .*|/run/beamOn 20|' macros/E_sr90_contact.mac > test.mac
   rat -o test.ntuple.root test.mac
   ```

   The log should contain `Loading BNL30T/CSI_MATERIALS.ratdb ... Success!`,
   `Loaded material: [CsI_crystal]` and `Spectrum Sr90Y90 initialised`.
   A `mineral_oil does not exist` warning is a harmless stock message.

---

## Repository layout

```
bnl30t/
  ratdb/BNL30T/                  # the experiment directory -- self-contained
    practice.geo                 # baseline geometry: bar + SiPM, no reflector
    practice_ground_*.geo        # variants with a ground skin surface on the crystal
    PMTINFO.ratdb                # SiPM position (PMTINFO_Practice)
    CSI_MATERIALS.ratdb          # Cesium element + CsI_crystal material
    CSI_OPTICS.ratdb             # CsI optical properties (corrected)
    CSI_SURFACE.ratdb            # optional ground-surface definitions
    Sr90Y90.ratdb                # Sr-90/Y-90 beta spectrum (first-forbidden unique)
    Sr90Y90_allowed.ratdb        # same with allowed shape, for bracketing
  macros/                        # one macro per configuration, see below
  analysis/
    make_sr90_spectrum.py        # regenerates the Sr90Y90*.ratdb tables
    analyze.py                   # extracts eta, <E_dep> and the light yield
ratpac-two/ratdb/                # LEGACY: the original approach of patching
changes_vs_v2.1.1.diff           #   stock ratdb files. Kept for reference only;
                                 #   not needed and not used by the macros below.
CORRECTIONS.md                   # what was wrong and what was changed
RESULTS.md                       # current numbers, scans and validations
```

---

## Running

Each macro changes one thing, so effects can be attributed. All write an
ntuple to the current directory and take `-o` for the filename.

```bash
rat -s 12345 -o E_sr90_contact.ntuple.root macros/E_sr90_contact.mac
```

### The configuration to quote

| macro | what it is |
|-------|-----------|
| `E_sr90_contact.mac` | **the baseline.** Sr-90/Y-90 spectrum, isotropic, source resting on the crystal |

### Supporting configurations

| macro | purpose |
|-------|---------|
| `A_flat_pencil.mac` | reproduces the original (flat spectrum, pencil beam) |
| `B_flat_iso.mac` | flat spectrum, isotropic — isolates the angular effect |
| `C_sr90.mac` | as E but with the source 6 mm above the crystal |
| `D_sr90_allowed.mac` | allowed beta shape instead of first-forbidden unique |
| `F_sr90_halfpde.mac` | half-scale PDE curve, to check eta scales linearly |
| `G_pde1.mac` | PDE forced to 1.0 — measures pure photon arrival at the photocathode |
| `H_abs*.mac` | absorption-length scan: 60, 150, 400, 1200, 2000 mm |
| `I_Sr90.mac`, `I_Y90.mac` | DECAY0 generator, run both and combine 50/50 as a cross-check |
| `S_ground_*.mac` | ground crystal surface at `polish` = 0.9, 0.5, 0.1 |
| `practice.mac` | the original macro. Superseded — kept for reference |

Note `practice.mac` still has `/vis/` lines; run it with `rat --vis` to see the
geometry, or comment them out for batch. The macros above are batch-only.

30k events takes roughly 30-45 minutes on one core. The runs are independent,
so launch them in parallel and `nice` them if the machine is shared.

### Analysis

```bash
python3 /path/to/csi-sim/bnl30t/analysis/analyze.py .
```

This reports `eta`, `<E_dep>` and the per-crystal light yield. The one thing it
does that is easy to get wrong: the 16 PE threshold must be applied at the
**measured** light yield, not at the value the simulation assumes internally
(`LIGHT_YIELD: 3500`). Since the measured yield is what is being solved for,
`analyze.py` iterates to a fixed point. Applying the cut at a flat 16 PE in
simulation space instead biases the light yield by about 20%.

To regenerate the beta-spectrum tables after editing
`make_sr90_spectrum.py`:

```bash
python3 bnl30t/analysis/make_sr90_spectrum.py
```

---

## Current results

From `E_sr90_contact`, 30k events:

```
eta                      = 0.01141
<E_dep> above threshold  = 1.231 MeV
9-crystal mean LY        = 2228 photons/MeV   (range 2018 - 2611, rms 175)
```

Full per-crystal table, the sensitivity scans and three independent
validations are in `RESULTS.md`.

---

## Known limitations

These are listed, not corrected. Sizes are the effect on the extracted light
yield.

| item | size | note |
|------|------|------|
| crystal-to-SiPM gap | 0 to +55% | simulation assumes 0.5 mm; never measured on the bench. The dominant uncertainty |
| PDE on the 280-340 nm edge | +/-20% | 56% of detected photons come from this band, where the datasheet curve is hardest to read |
| SiPM crosstalk | -7 to -20% | the datasheet PDE excludes crosstalk, but the measured `<N_PE>` includes it |
| crystal surface finish | -12 / +14% | measured, see below |
| absorption below 300 nm | ~+10% | not modelled; the absorption length is kept flat |
| source standoff | 5% | contact vs 6 mm |

Two modelling choices worth knowing about:

- **The crystal boundary is perfectly polished**, and not by choice. No
  `surface:` field is attached in the geometry, and a `finish:` key on a
  material OPTICS entry is inert without `surface: 1`, so Geant4 falls back to
  its own default (`glisur`, `polished`). The `practice_ground_*.geo` variants
  exist to test this; the effect is non-monotonic, because mild roughness
  releases totally-internally-reflected light near the readout while heavy
  roughness diffuses it out the sides.

- **The CsI absorption length** is 330 mm, a literature value for 310 nm light
  in CsI rather than a measurement of these crystals. Vendor transmission data
  would be better. It was previously 1200 mm, an EJ-230 plastic-scintillator
  placeholder.

### ratdb gotcha

Every `OPTICS` entry needs a `MATERIAL` entry with the same index, even for a
pure surface definition — `Materials.cc` asserts on it. This is why
`CSI_SURFACE.ratdb` carries placeholder materials that are never placed in the
geometry.

---

## Contacts

- David Garcia (RPI), `garcid5@rpi.edu` — original simulation
- Gannon Lawley — bench measurements
- Jay Hyun Jo (BNL), `zephyrs37@gmail.com` — corrections on this branch
