"""Figures 3, 7 and 8 of the article. Needs numpy, matplotlib and shapely."""
import csv, json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Patch
from matplotlib.lines import Line2D
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'figures'
INK, SEC, GRID = '#191919', '#666666', '#dedede'
BLUE, ORANGE, AQUA = '#257de0', '#f47230', '#00b894'
mpl.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'pdf.fonttype': 42,
                     'axes.edgecolor': SEC, 'axes.linewidth': .6, 'text.color': INK,
                     'axes.labelcolor': INK, 'xtick.color': SEC, 'ytick.color': SEC})

def fig_s3():
    pts = defaultdict(list)
    for r in csv.DictReader((HERE / 's3/stock_profiles.csv').open()):
        pts[r['route'], r['bore']].append((float(r['dx_mm']), float(r['dy_mm'])))
    fig, ax = plt.subplots(1, 3, figsize=(7.1, 2.75), gridspec_kw=dict(width_ratios=[1, 1, 1.25]))
    for a, bore, R, title in ((ax[0], 'Bore_03', 8.75, '(a) Bore 03, 17.5 mm'),
                              (ax[1], 'Bore_02', 19.25, '(b) Bore 02, 38.5 mm')):
        a.add_patch(Circle((0, 0), R, fc='#efefef', ec=INK, lw=1.1))
        for route, c, lw, ls in (('S1', BLUE, 3.0, '-'), ('S3', ORANGE, 1.1, '-'), ('S4', AQUA, 1.4, '-')):
            p = pts.get((route, bore))
            if p:
                p = np.array(p + p[:1]); a.plot(p[:, 0], p[:, 1], color=c, lw=lw, ls=ls)
        a.set_aspect('equal'); a.set_xlim(-1.08 * R, 1.08 * R); a.set_ylim(-1.08 * R, 1.08 * R); a.axis('off')
        a.set_title(title, fontsize=8, loc='left', fontweight='bold')
    ax[0].text(0, 0, 'S4: pilot only', ha='center', va='center', fontsize=7)
    ax[1].text(0, 0, 'S4: no opening', ha='center', va='center', fontsize=7)
    h = [Line2D([], [], color=INK, lw=1.1), Line2D([], [], color=BLUE, lw=3), Line2D([], [], color=ORANGE, lw=1.1),
         Line2D([], [], color=AQUA, lw=1.4)]
    fig.legend(h, ['Nominal bore', 'S1', 'S3', 'S4'], ncol=4, frameon=False, loc='lower left',
               bbox_to_anchor=(.06, -.01), fontsize=7.5, handlelength=1.8, columnspacing=1.4)
    a = ax[2]
    rows = {(r['route'], r['bore']): float(r['gap_to_nominal_mm'])
            for r in csv.DictReader((HERE / 's3/section_radii.csv').open())}
    replay = {}
    for r in csv.DictReader((HERE / 'fusion_trials/data/T2_furos.csv').open()):
        R = 19.25 if r['bore'] in ('Bore_02', 'Bore_05') else 8.75
        replay[r['route'], r['bore']] = R * (1 - math.sqrt(1 - float(r['section_Z110_occupied_pct']) / 100))
    order = ['Bore_01', 'Bore_03', 'Bore_04', 'Bore_02', 'Bore_05']
    for y, b in enumerate(order[::-1]):
        a.axhline(y, color=GRID, lw=.5, zorder=0)
        a.scatter(rows['S1', b], y + .13, s=34, color=BLUE, zorder=3, marker='o', edgecolor='white', lw=.6)
        a.scatter(rows['S3', b], y - .13, s=34, color=ORANGE, zorder=3, marker='D', edgecolor='white', lw=.6)
        a.scatter(replay['S1', b], y + .13, s=26, facecolor='white', edgecolor=BLUE, zorder=3, marker='o', lw=1.1)
        a.scatter(replay['S3', b], y - .13, s=24, facecolor='white', edgecolor=ORANGE, zorder=3, marker='D', lw=1.1)
    for v in (0, .5): a.axvline(v, color=SEC, lw=1, ls=':', zorder=1)
    a.text(0, 4.62, 'programmed\n0 mm', ha='left', va='bottom', fontsize=6.6, color=SEC)
    a.text(.5, 4.62, 'programmed\n0.50 mm', ha='center', va='bottom', fontsize=6.6, color=SEC)
    a.set_yticks(range(5)); a.set_yticklabels([f"Bore {b[-2:]}" for b in order[::-1]], color=INK)
    a.set_xlim(-.03, .8); a.set_ylim(-.5, 4.55); a.set_xlabel('Radial gap to nominal (mm)')
    a.set_title('(c) Gap by route', fontsize=8, loc='left', fontweight='bold', pad=24)
    a.scatter([], [], color=BLUE, marker='o', s=30, label='S1, mesh'); a.scatter([], [], color=ORANGE, marker='D', s=30, label='S3, mesh')
    a.scatter([], [], facecolor='white', edgecolor=BLUE, marker='o', s=26, lw=1.1, label='S1, replay')
    a.scatter([], [], facecolor='white', edgecolor=ORANGE, marker='D', s=24, lw=1.1, label='S3, replay')
    a.legend(frameon=False, fontsize=7.5, loc='center', bbox_to_anchor=(.42, .5), handletextpad=.2)
    for s in ('top', 'right', 'left'): a.spines[s].set_visible(False)
    a.tick_params(axis='y', length=0)
    fig.tight_layout(rect=(0, .05, 1, 1)); fig.savefig(OUT / 's3_sections.pdf'); plt.close(fig)

def fig_b05():
    runs = json.load((HERE / 'fusion_trials/data/two_cut_route.json').open())['runs']
    fig, ax = plt.subplots(4, 4, figsize=(7.1, 4.15), gridspec_kw=dict(width_ratios=[1, 1, 1, 1.75]))
    for a, t in zip(ax[0], ('$S_0$, incoming', '$S_1$, after cut 1', '$S_2$, after cut 2', 'Record and decision')):
        a.set_title(t, fontsize=8, loc='left', fontweight='bold')
    def section(a, cuts, cbore, loss):
        a.add_patch(Rectangle((-25, -30), 50, 30, fc='#d5d9dd', ec=INK, lw=.8))
        gone = ([(11, 6)] if cbore else []) + [(c / 2, 18) for c in cuts]
        for w, d in gone:
            a.add_patch(Rectangle((-w, -d), 2 * w, d, fc=ORANGE if w > 10 else 'white', ec='none'))
        for w, d in gone:
            a.add_patch(Rectangle((-min(w, 10), -d), 2 * min(w, 10), d, fc='white', ec='none'))
        a.plot([-10, -10, 10, 10], [0, -18, -18, 0], color=BLUE, lw=1.1, ls=(0, (3, 2)))
        a.text(0, -31.5, f'loss {loss:.0f} mm$^3$' if loss > 0 else 'no loss', ha='center', va='top', fontsize=7,
               color=INK if loss > 0 else SEC)
    first = {None: 'none', 'S0': '$S_0$', 'S1': '$S_1$'}
    for row, r, tag in zip(ax, runs, 'ABCD'):
        prog, bad = r['program'].split('+'), r['incoming'] == 'damaged'
        cuts = [{'nominal': 20, 'oversized': 22}[p] for p in prog]
        for k in range(3):
            if k <= len(cuts):
                section(row[k], cuts[:k], bad, r['loss_mm3'][k])
        row[0].text(-31, -15, tag, ha='right', va='center', fontsize=10, fontweight='bold')
        ok = r['final']['first_loss'] is None
        rec = {'S0': 'replace the blank', 'S1': 'restart from $S_0$ without cut 1'}
        lines = [('Record without comparison:', SEC), ('propose, pass' + ', execute' * len(cuts), INK),
                 (('match: release' if ok else 'loss: no release'), '#1b7f3b' if ok else '#b3261e'),
                 (('' if ok else f"First loss {first[r['final']['first_loss']]}: {rec[r['final']['first_loss']]}"), INK)]
        for i, (t, c) in enumerate(lines):
            row[3].text(.0, .92 - .24 * i, t, transform=row[3].transAxes, fontsize=7.5, color=c, va='top')
    for a in ax.flat:
        a.axis('off')
    for a in ax[:, :3].flat:
        a.set_xlim(-27, 27); a.set_ylim(-39, 1); a.set_aspect('equal')
    fig.legend([Patch(fc=ORANGE), Line2D([], [], color=BLUE, lw=1.1, ls=(0, (3, 2)))],
               ['Required material lost', 'Target hole, 20 mm by 18 mm'], ncol=2, frameon=False, loc='lower center',
               fontsize=7.5, bbox_to_anchor=(.42, -.01))
    fig.subplots_adjust(left=.035, right=.995, top=.95, bottom=.055, wspace=.06, hspace=.08)
    fig.savefig(OUT / 'b05_sequence.pdf'); plt.close(fig)

def fig_screen():
    fig, a = plt.subplots(figsize=(4.6, 2.3))
    p = np.linspace(0, 1, 201)
    for s, c in ((1, '#0f4a96'), (.75, '#257de0'), (.5, '#6aabf1'), (.25, '#84b9f3')):
        a.plot(100 * p, 100 * p * s / (1 + p), color=c, lw=1.8)
        a.text(101.5, 100 * s / 2, f'{100*s:.0f}% caught', va='center', fontsize=7.5)
    a.scatter([75], [100 * 39 / 105], s=46, color=ORANGE, zorder=4, edgecolor='white', lw=.8)
    a.annotate('Test plate, 45 of 60 plans faulty,\n39 of the 45 caught', (75, 37.1), (6, 38), fontsize=7.5,
               arrowprops=dict(arrowstyle='-', color=SEC, lw=.7), va='center')
    a.scatter([75], [100 * 45 / 105], s=46, facecolor='white', zorder=4, edgecolor=ORANGE, lw=1.4)
    a.annotate('With the rule added afterwards,\nall 45 caught', (75, 42.9), (6, 47.5), fontsize=7.5,
               arrowprops=dict(arrowstyle='-', color=SEC, lw=.7), va='center')
    a.set_xlim(0, 100); a.set_ylim(0, 52); a.set_xlabel('Plans that fail the geometric comparison (%)')
    a.set_ylabel('Comparisons saved (%)'); a.grid(axis='y', color=GRID, lw=.5); a.set_axisbelow(True)
    for s in ('top', 'right'): a.spines[s].set_visible(False)
    fig.subplots_adjust(left=.12, right=.82, top=.97, bottom=.2)
    fig.savefig(OUT / 'screening_saving.pdf'); plt.close(fig)

if __name__ == '__main__':
    fig_s3(); fig_b05(); fig_screen()
