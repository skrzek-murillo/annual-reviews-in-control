"""Equivalent radii of the simulated bores at 17 mm above the base.

Reads stock_profiles.csv (sections of the four exported stock meshes). For each
bore it reports the area, the radius of the circle with equal area, and the gap
between that radius and the nominal one. It also compares S1 with S3.
Needs shapely.
"""
import csv, json, math
from collections import defaultdict
from pathlib import Path
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
NOMINAL = {'Bore_01': 17.5, 'Bore_02': 38.5, 'Bore_03': 17.5, 'Bore_04': 17.5, 'Bore_05': 38.5}


def sections():
    pts = defaultdict(list)
    with (HERE / 'stock_profiles.csv').open() as f:
        for r in csv.DictReader(f):
            pts[r['route'], r['bore']].append((float(r['dx_mm']), float(r['dy_mm'])))
    return {k: Polygon(v) for k, v in pts.items()}


def main():
    P = sections()
    rows = []
    for (route, bore), poly in sorted(P.items()):
        assert poly.is_valid
        R = NOMINAL[bore] / 2
        r_eq = math.sqrt(poly.area / math.pi)
        rad = [math.hypot(*q) for q in poly.exterior.coords]
        rows.append(dict(route=route, bore=bore, nominal_radius_mm=R, vertices=len(rad) - 1,
                         area_mm2=round(poly.area, 4), equivalent_radius_mm=round(r_eq, 4),
                         max_vertex_radius_mm=round(max(rad), 4),
                         gap_to_nominal_mm=round(R - r_eq, 4),
                         occupied_pct=round(100 * (1 - poly.area / (math.pi * R * R)), 3)))
    with (HERE / 'section_radii.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    pair = {b: dict(symmetric_difference_mm2=P['S1', b].symmetric_difference(P['S3', b]).area,
                    boundary_distance_mm=P['S1', b].exterior.hausdorff_distance(P['S3', b].exterior))
            for b in NOMINAL}
    (HERE / 's1_s3_comparison.json').write_text(json.dumps(pair, indent=1))
    return rows, pair


if __name__ == '__main__':
    for r in main()[0]:
        print(*r.values())
    print(json.dumps(main()[1], indent=1))
