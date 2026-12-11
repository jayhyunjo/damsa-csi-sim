#!/usr/bin/env python3
"""
Extract <E_dep>, the photon->PE efficiency eta, and the absolute light yield
from the ratpac-two ntuples produced by bnl30t/macros/*.mac.

Key difference from the original slide procedure
------------------------------------------------
The 16 PE trigger threshold must be applied at the *measured* light-yield
scale, not at the scale the simulation happens to assume (LIGHT_YIELD: 3500).
In the simulation an event depositing E gives

    N_PE_sim  = eta * LY_sim * E

while in the real detector the same event gives

    N_PE_real = eta * LY_real * E

so selecting the events the real 16 PE cut would have kept means cutting at

    N_PE_sim >= 16 * LY_sim / LY_real

and LY_real is what we are trying to measure.  That is a fixed point, solved
by iteration below.  Applying the cut directly at 16 PE in simulation space
(what the slides did) keeps events the real threshold would have rejected.
"""
import sys, os, glob
import numpy as np
import uproot

LY_SIM   = 3500.0      # LIGHT_YIELD in OPTICS[CsI_crystal]
NPE_THR  = 16.0        # trigger threshold, PE
# measured <PE> after threshold, from the 2025-10-29 slides
CRYSTALS = {"4.1.2":28.41,"4.1.3":30.62,"4.1.4":33.71,"4.2.1":29.29,"4.2.2":30.20,
            "4.3.3":30.97,"4.3.4":31.51,"4.4.2":28.33,"4.4.4":29.63}

def load(path):
    t = uproot.open(path)["output"]
    g = lambda b: t[b].array(library="np")
    return dict(edep=g("scintEdep"), edepq=g("scintEdepQuenched"),
                scint=g("scintPhotons"), cher=g("cherPhotons"),
                rem=g("remPhotons"), pe=g("mcpecount"), ke=g("mcke"))

def efficiency(d):
    """eta = detected PE / scintillation photons generated."""
    nscint = d["scint"].sum()
    npe    = d["pe"].sum()
    ncher  = d["cher"].sum()
    return npe/nscint, ncher/max(nscint,1), nscint, npe

def mean_edep_above(d, thr_sim, quenched=False):
    e = d["edepq"] if quenched else d["edep"]
    m = d["pe"] >= thr_sim
    if m.sum() == 0: return np.nan, 0.0, 0
    return e[m].mean(), m.mean(), int(m.sum())

def solve_ly(d, eta, npe_meas, crosstalk=0.0, quenched=False, iters=200):
    """Fixed point: LY -> sim-space threshold -> <E_dep> -> LY."""
    npe_true = npe_meas/(1.0+crosstalk)     # remove SiPM crosstalk avalanches
    ly = 3000.0
    for _ in range(iters):
        thr_sim = NPE_THR*LY_SIM/ly
        ed, frac, n = mean_edep_above(d, thr_sim, quenched)
        if not np.isfinite(ed) or ed <= 0: return np.nan, np.nan, np.nan, 0
        ly_new = npe_true/(eta*ed)
        if abs(ly_new-ly) < 1e-6: ly = ly_new; break
        ly = ly_new
    return ly, ed, thr_sim, n

def main(dirn):
    files = sorted(glob.glob(os.path.join(dirn,"*.ntuple.root")))
    if not files: sys.exit(f"no ntuples in {dirn}")
    data = {}
    print(f"{'config':<18}{'events':>8}{'<Edep> all':>12}{'quench':>8}"
          f"{'eta':>10}{'cher/scint':>11}")
    print("-"*70)
    for f in files:
        tag = os.path.basename(f).replace(".ntuple.root","")
        d = load(f); data[tag] = d
        eta, chfrac, nsc, npe = efficiency(d)
        q = d["edepq"].sum()/max(d["edep"].sum(),1e-9)
        print(f"{tag:<18}{len(d['edep']):>8d}{d['edep'].mean():>12.4f}"
              f"{q:>8.3f}{eta:>10.5f}{chfrac:>11.4f}")

    print()
    print("=== <E_dep> above threshold, and resulting light yield (crystal 4.1.2) ===")
    print(f"{'config':<18}{'eta':>9}{'thr_sim':>9}{'<Edep>|thr':>12}{'N kept':>8}"
          f"{'LY':>9}{'LY (CT=20%)':>13}")
    print("-"*80)
    for tag,d in data.items():
        eta,_,_,_ = efficiency(d)
        ly, ed, thr, n = solve_ly(d, eta, CRYSTALS["4.1.2"])
        ly_ct,_,_,_    = solve_ly(d, eta, CRYSTALS["4.1.2"], crosstalk=0.20)
        if not np.isfinite(ly): print(f"{tag:<18}  (no events above threshold)"); continue
        print(f"{tag:<18}{eta:>9.5f}{thr:>9.2f}{ed:>12.4f}{n:>8d}{ly:>9.0f}{ly_ct:>13.0f}")

    main_tag = "E_sr90_contact" if "E_sr90_contact" in data else "C_sr90"
    if main_tag in data:
        d = data[main_tag]; eta,_,_,_ = efficiency(d)
        print()
        print(f"=== all 9 crystals, using {main_tag} ===")
        print(f"{'crystal':>8}{'<N_PE>':>8}{'LY quoted':>11}{'LY corrected':>14}{'LY +CT20%':>12}")
        print("-"*56)
        quoted = {"4.1.2":2670,"4.1.3":2878,"4.1.4":3168,"4.2.1":2753,"4.2.2":2838,
                  "4.3.3":2911,"4.3.4":2961,"4.4.2":2663,"4.4.4":2785}
        lys=[]; lyc=[]
        for c,npe in CRYSTALS.items():
            ly,_,_,_   = solve_ly(d, eta, npe)
            lyct,_,_,_ = solve_ly(d, eta, npe, crosstalk=0.20)
            lys.append(ly); lyc.append(lyct)
            print(f"{c:>8}{npe:>8.2f}{quoted[c]:>11d}{ly:>14.0f}{lyct:>12.0f}")
        print("-"*56)
        print(f"{'mean':>8}{'':>8}{np.mean(list(quoted.values())):>11.0f}"
              f"{np.mean(lys):>14.0f}{np.mean(lyc):>12.0f}")
        print(f"{'spread':>8}{'':>8}{np.std(list(quoted.values())):>11.0f}"
              f"{np.std(lys):>14.0f}{np.std(lyc):>12.0f}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv)>1 else ".")
