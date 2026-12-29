"""Regenerate the vector time decomposition from the extracted operation data."""
import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent
data = json.loads((ROOT / 'data/extracted_data.json').read_text())
mpl.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9.5, 'pdf.fonttype': 42})
styles = {
    '3D adaptive': ('#24516E', ''),
    '3D contour': ('#008577', ''),
    'Morph Spiral': ('#B85824', ''),
    'Facing / flat': ('#DFAA45', ''),
    'Circular': ('#80749A', ''),
    'Drill cycle': ('#262D37', ''),
    'Unallocated': ('#BDCBD2', '//'),
}
aliases = {'Drilling': 'Drill cycle', 'Facing': 'Facing / flat', 'Flat (Plano1)': 'Facing / flat'}
fig, ax = plt.subplots(figsize=(7.6, 3.45))
fig.subplots_adjust(left=.072, bottom=.36, right=.985, top=.95)
for i, route in enumerate(data['reports']):
    operations = [o for o in data['operations'] if o['scenario'] == route['scenario']]
    bars = [(aliases.get(o['strategy_en'], o['strategy_en']), o['estimated_time_s']) for o in operations]
    bars.append(('Unallocated', route['unallocated_residual_s']))
    start = 0
    for name, seconds in bars:
        colour, hatch = styles[name]
        ax.barh(i, seconds/60, left=start/60, height=.56, color=colour,
                edgecolor='white', linewidth=.27, hatch=hatch)
        if seconds > 1250:
            ax.text((start + seconds/2)/60, i, f'{seconds/60:.1f}', va='center',
                    ha='center', color='white', fontsize=9, fontweight='bold')
        start += seconds
    assert start == route['total_time_s']
    ax.text(start/60 + 2, i, route['time_hms'], va='center', fontsize=9)
ax.set_yticks(range(4), [r['scenario'] for r in data['reports']], fontweight='bold')
ax.invert_yaxis()
ax.set_xlim(0, 201)
ax.set_xticks(range(0, 181, 30))
ax.set_xlabel('Estimated machining time (min)', labelpad=4)
ax.spines[:].set_visible(False)
ax.set_axisbelow(True)
ax.grid(axis='x', color='#d5dee4', linewidth=.6)
ax.tick_params(length=0, pad=4)
fig.legend(handles=[Patch(facecolor=c, label=label, hatch=h) for label, (c, h) in styles.items()],
           ncol=4, loc='lower center', frameon=False, fontsize=9, columnspacing=1.3,
           handlelength=1.25, handletextpad=.45, bbox_to_anchor=(.5,.006))
fig.savefig(ROOT.parent / 'figures/cam_cycle_time_breakdown.pdf',
            metadata={'CreationDate': None, 'ModDate': None})
