"""Figures 5 and 6 at 80% of their former size, with labels set again so that they stay readable.

Reads fig_percursos_S1_S4.png and fig_estoques_S1_S4.png (450 dpi, from
figuras_rotas.py), cuts out the four panels and assembles them for a printed width of
4.875 in. The panels are not redrawn.

    python scripts/compact_figures.py INPUT_FOLDER OUTPUT_FOLDER
"""
import sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from PIL import Image
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'pdf.fonttype': 42})
src, out = map(Path, sys.argv[1:3])
W = 4.875
PW = 2.22                                    # panel width in inches, 80% of the former one


def compose(name, target, size, rows, titles, legend, title_in, legend_in, ncol):
    """rows: first pixel row of the upper and lower panels; size: panel size in pixels."""
    im = Image.open(src/f'{name}.png').convert('RGB'); w, h = size
    half = im.width/2
    ph = PW*h/w; H = 2*(ph+title_in)+legend_in
    f = plt.figure(figsize=(W, H))
    for k, t in enumerate(titles):
        r, c = divmod(k, 2)
        x0 = round(half*(c+.5)+(8 if c else -8)-w/2)
        a = f.add_axes([(W/2*(c+.5)-PW/2)/W, 1-(r+1)*(ph+title_in)/H, PW/W, ph/H])
        a.imshow(np.asarray(im.crop((x0, rows[r], x0+w, rows[r]+h)))); a.set_axis_off()
        a.set_title(t, fontsize=6.6, pad=2)
    f.legend(handles=legend, loc='lower center', ncol=ncol, frameon=False, fontsize=6.6,
             handlelength=1.2, columnspacing=1.2, borderaxespad=.1)
    f.savefig(out/f'{target}.pdf', dpi=600); plt.close(f)


line = lambda c, n: Line2D([], [], color=np.array(c)/255, lw=2, label=n)
compose('fig_percursos_S1_S4', 'route_toolpaths', (1511, 1083), (99, 1268), ['S1', 'S2', 'S3', 'S4'],
        [line((74, 144, 226), 'Cutting'), line((255, 178, 92), 'Rapid'), line((80, 220, 140), 'Lead'),
         line((255, 130, 200), 'Helical ramp')], .16, .2, 4)
info = [('S1: adaptive, adaptive', 207.3, 0), ('S2: adaptive, drill, contour', 301.0, 4),
        ('S3: flat, spiral, drill, circular, adaptive', 102.6, 21), ('S4: face, contour, flat, drill', 304.5, 58)]
full = lambda c: np.array(c)/255
compose('fig_estoques_S1_S4', 'route_stocks', (1450, 1039), (155, 1328),
        [f'{a}\nexcess {e:.1f} cm$^3$, {n} collisions in Fusion' for a, e, n in info],
        [Patch(fc=full(c), label=n) for c, n in (((166, 166, 166), 'Uncut blank'), ((218, 152, 0), 'Face or flat'),
         ((82, 171, 221), 'Adaptive'), ((0, 150, 110), 'Contour'), ((194, 115, 159), 'Morph spiral'), ((0, 80, 155), 'Circular'))]
        + [Line2D([], [], ls='', marker='o', mfc=(.83, .05, .05), mec='w', ms=5, label='Rapid move through material')], .3, .36, 4)
