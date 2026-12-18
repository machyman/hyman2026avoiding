"""Chapter 10 (printed Chapter 9) figure: range-based tornado plots for R0, i*, peak height and peak time.

Companion text: Foundations and Pitfalls in Epidemic Modeling, printed Chapter 9 (file Chapter_10_Sensitivity).
Reproduces (written to OUTDIR, default figs/):
  ch10_tornado_ranges.pdf -- one-at-a-time range tornado: each parameter swept over its own plausible
                             range (RANGES below) with the others at the canonical baseline
                             (sir_i_model.BASE); bars run from Y(p_low) to Y(p_high), sorted by width.
Ranges ruled by the author on 2026-12-16 (records/RULING_tornado_ranges_2026-12-16.md). The start state
for the peak quantities is (S, I, R) = (0.999, 0.001, 0), as for the saPk* values of the guide.
The docstring carries no copied numbers; the runtime prints every bar end.

Author:  James M. Hyman, mhyman@tulane.edu, Tulane University
Date:    2026-12-16   Version 1.0 (v2_136_0; R284.27)
"""
import os, sys
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import minimize_scalar

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get('SIR_I_MODEL_DIR', HERE))
from sir_i_model import BASE, rhs, endemic_general

# Plausible ranges (low, high), one per parameter; units as in Table tbl:baseline-parameters.
RANGES = {
    'c_S':   (10.0, 25.0),        # contacts/day: POLYMOD country means (mossong2008social)
    'c_I':   (3.0, 8.0),          # contacts/day while infectious: ill-vs-healthy diaries (vankerckhove2013impact)
    'c_R':   (10.0, 25.0),        # contacts/day after recovery: as c_S
    'beta':  (0.025, 0.05),       # per contact: back-calculated from R0 quartiles (biggerstaff2014estimates)
    'tau_R': (8.0, 16.0),         # days: teaching baseline; R0 < 1 below 6.25 days at fixed c_I*beta
    'tau_m': (3650.0, 14600.0),   # days (10 to 40 years): Table tbl:residence-time
}
LABEL = {'c_S': '$c_S$', 'c_I': '$c_I$', 'c_R': '$c_R$', 'beta': '$\\beta$',
         'tau_R': '$\\tau_R$', 'tau_m': '$\\tau_m$'}
Y0 = (0.999, 0.001, 0.0)


def peak(p, T=3000.0):
    """Peak prevalence and its day for the epidemic from Y0 with parameters p (dict like BASE)."""
    args = (p['c_S'], p['c_I'], p['c_R'], p['beta'], 1/p['tau_R'], 1/p['tau_m'])
    sol = solve_ivp(rhs, [0, T], list(Y0), args=args, dense_output=True,
                    rtol=1e-10, atol=1e-13, max_step=1.0)
    t = np.linspace(0, T, 30001); I = sol.sol(t)[1]
    k = int(np.argmax(I))
    if k == 0:
        return 0.0, 0.0                      # no outbreak from Y0
    lo, hi = t[max(k-1, 0)], t[min(k+1, len(t)-1)]
    r = minimize_scalar(lambda s: -sol.sol(s)[1], bounds=(lo, hi), method='bounded',
                        options={'xatol': 1e-8})
    return float(sol.sol(r.x)[1]), float(r.x)


def qois(p):
    """The four quantities of interest at parameter set p."""
    e = endemic_general(**p)
    ip, tp = peak(p)
    return {'R0': e['R0'], 'istar': 100*e['I'], 'ipeak': 100*ip, 'tpeak': tp}


def sweep():
    """Baseline QOIs and, for each parameter, the QOIs at the low and high ends of its range."""
    base = qois(dict(BASE))
    ends = {}
    for q, (lo, hi) in RANGES.items():
        ends[q] = (qois({**BASE, q: lo}), qois({**BASE, q: hi}))
    return base, ends


QOI_TITLES = [('R0', 'Reproductive number $\\mathcal{R}_0$', '$\\mathcal{R}_0$'),
              ('istar', 'Endemic prevalence $i^*$', '$i^*$ (\\% of population)'),
              ('ipeak', 'Peak prevalence', '$i_{\\mathrm{peak}}$ (\\% of population)'),
              ('tpeak', 'Day of the peak', '$t_{\\mathrm{peak}}$ (days)')]
LOW_C, HIGH_C = '#1f5fa8', '#e8820c'   # parameter at the low end / high end of its range


def make_figure(base, ends, plt):
    fig, axs = plt.subplots(2, 2, figsize=(7.0, 5.0))
    for a, (key, title, xlab) in zip(axs.flat, QOI_TITLES):
        b = base[key]
        rows = sorted(RANGES, key=lambda q: abs(ends[q][1][key] - ends[q][0][key]))
        for i, q in enumerate(rows):
            ylo, yhi = ends[q][0][key], ends[q][1][key]
            a.barh(i, ylo - b, left=b, height=0.62, color=LOW_C, edgecolor='k', linewidth=0.5,
                   hatch='////', label='low end of range' if i == 0 else None)
            a.barh(i, yhi - b, left=b, height=0.62, color=HIGH_C, edgecolor='k', linewidth=0.5,
                   label='high end of range' if i == 0 else None)
        a.axvline(b, color='k', lw=0.8)
        a.set_yticks(range(len(rows))); a.set_yticklabels([LABEL[q] for q in rows])
        a.set_title(title); a.set_xlabel(xlab)
        a.margins(x=0.06)
        for s in ('top', 'right'):
            a.spines[s].set_visible(False)
    return fig, axs


def main(outdir='figs'):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'text.usetex': True, 'font.family': 'serif', 'font.size': 9,
                         'axes.titlesize': 9, 'axes.labelsize': 9, 'xtick.labelsize': 7,
                         'ytick.labelsize': 8, 'legend.fontsize': 8, 'axes.linewidth': 0.8,
                         'legend.frameon': False, 'axes.titlelocation': 'left'})
    base, ends = sweep()
    fig, axs = make_figure(base, ends, plt)
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc='lower center', ncol=2, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, 'ch10_tornado_ranges.pdf')
    fig.savefig(path)
    print(f"baseline: R0={base['R0']:.4f} i*={base['istar']:.5f}% ipeak={base['ipeak']:.3f}% tpeak={base['tpeak']:.2f}")
    for q in RANGES:
        lo, hi = ends[q]
        print(f"{q:6s} low={RANGES[q][0]:g}: " + ' '.join(f"{k}={lo[k]:.4g}" for k in lo)
              + f" | high={RANGES[q][1]:g}: " + ' '.join(f"{k}={hi[k]:.4g}" for k in hi))
    return fig, path, base, ends


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'figs')
