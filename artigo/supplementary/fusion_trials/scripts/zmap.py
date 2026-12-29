"""Independent material-removal replay of Fusion cutter-location data on a Z-map.

Each flat-ended move lowers every grid column inside the swept capsule to the
lowest cutter height that covers that column. Drills use their conical tip.
No facetted tool or stock is involved. Error sources are the XY grid pitch and
the 0.002 mm linearisation of arcs in cldump.cps.
All lengths in mm, frame of the CAM setup (stock top at Z=0).
"""
import math
import numpy as np
from numba import njit

BORES = [('Bore_01', -129.5, -77.0, 17.5), ('Bore_02', -105.0, 0.0, 38.5),
         ('Bore_03', -45.5, -77.0, 17.5), ('Bore_04', 24.5, -42.0, 17.5),
         ('Bore_05', 105.0, 0.0, 38.5)]


def read_cl(path):
    """Return a list of dict(op, tool, d, tip, type, strategy, xyz, kind)."""
    ops, cur, pts, kind = [], None, [], []
    for line in open(path, encoding='latin-1'):
        w = line.rstrip('\n').split(',')
        if w[0] == 'OP':
            cur = dict(op=int(w[1]), tool=int(w[2]), d=float(w[3]), tip=float(w[5]),
                       type=int(w[6]), strategy=w[8])
            pts, kind = [], []
        elif w[0] in 'IRL' and w[0]:
            pts.append((float(w[1]), float(w[2]), float(w[3])))
            kind.append({'I': 0, 'R': 1, 'L': 2}[w[0]])
        elif w[0] == 'END':
            cur['xyz'] = np.array(pts)
            cur['kind'] = np.array(kind, dtype=np.int64)
            ops.append(cur)
    return ops


@njit(cache=True, fastmath=False)
def sweep(H, x0, y0, h, P, K, r, cot):
    """Lower H in place. cot = cot(half tip angle), 0 for a flat end.
    Returns material volume removed by rapid moves (mm3) and by feed moves."""
    ny, nx = H.shape
    out = np.zeros(3)
    for i in range(1, len(P)):
        ax, ay, az = P[i-1]
        bx, by, bz = P[i]
        k = K[i]
        dx, dy, dz = bx-ax, by-ay, bz-az
        L2 = dx*dx + dy*dy
        i0 = max(0, int(math.ceil((min(ax, bx)-r-x0)/h)))
        i1 = min(nx-1, int(math.floor((max(ax, bx)+r-x0)/h)))
        j0 = max(0, int(math.ceil((min(ay, by)-r-y0)/h)))
        j1 = min(ny-1, int(math.floor((max(ay, by)+r-y0)/h)))
        zlow = min(az, bz)
        for j in range(j0, j1+1):
            py = y0+j*h-ay
            for q in range(i0, i1+1):
                cz = H[j, q]
                if cz <= zlow:
                    continue
                px = x0+q*h-ax
                if L2 < 1e-16:
                    rho2 = px*px+py*py
                    if rho2 > r*r:
                        continue
                    z = zlow
                    if cot > 0:
                        z += math.sqrt(rho2)*cot
                else:
                    t = (px*dx+py*dy)/L2
                    d2 = px*px+py*py-t*t*L2
                    if d2 > r*r:
                        continue
                    s = math.sqrt(max(0., (r*r-d2)/L2))
                    a, b = max(0., t-s), min(1., t+s)
                    if a > b:
                        continue
                    z = min(az+a*dz, az+b*dz)
                    if cot > 0:   # conservative for slanted drill moves (none occur in feed)
                        z += math.sqrt(max(0., d2))*cot
                if z < cz:
                    out[k] += (cz-z)*h*h
                    H[j, q] = z
    return out


class Stock:
    def __init__(self, box, h):
        (self.xa, self.xb), (self.ya, self.yb), (self.za, self.zb) = box
        self.h = h
        nx, ny = round((self.xb-self.xa)/h), round((self.yb-self.ya)/h)
        self.x0, self.y0 = self.xa+h/2, self.ya+h/2
        self.H = np.full((ny, nx), self.zb, dtype=np.float64)

    def grid(self):
        ny, nx = self.H.shape
        return self.x0+self.h*np.arange(nx), self.y0+self.h*np.arange(ny)

    def cut(self, op):
        cot = 1/math.tan(math.radians(op['tip']/2)) if op['tip'] > 0 else 0.
        out = sweep(self.H, self.x0, self.y0, self.h, op['xyz'], op['kind'], op['d']/2, cot)
        np.maximum(self.H, self.za, out=self.H)
        return dict(rapid_cm3=out[1]/1000, feed_cm3=out[2]/1000)

    def volume(self):
        return float((self.H-self.za).sum())*self.h**2


@njit(cache=True)
def raster_top(T, H, x0, y0, h):
    """Top height of a closed mesh over each grid column."""
    ny, nx = H.shape
    for f in range(len(T)):
        a, b, c = T[f, 0], T[f, 1], T[f, 2]
        det = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(det) < 1e-12:
            continue
        i0 = max(0, int(math.ceil((min(a[0], b[0], c[0])-x0)/h-1e-9)))
        i1 = min(nx-1, int(math.floor((max(a[0], b[0], c[0])-x0)/h+1e-9)))
        j0 = max(0, int(math.ceil((min(a[1], b[1], c[1])-y0)/h-1e-9)))
        j1 = min(ny-1, int(math.floor((max(a[1], b[1], c[1])-y0)/h+1e-9)))
        for j in range(j0, j1+1):
            y = y0+j*h
            for i in range(i0, i1+1):
                x = x0+i*h
                u = ((x-a[0])*(c[1]-a[1])-(c[0]-a[0])*(y-a[1]))/det
                v = ((b[0]-a[0])*(y-a[1])-(x-a[0])*(b[1]-a[1]))/det
                if u >= -1e-9 and v >= -1e-9 and u+v <= 1+1e-9:
                    z = a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                    if z > H[j, i]:
                        H[j, i] = z


def read_stl(path):
    raw = open(path, 'rb').read()
    n = int.from_bytes(raw[80:84], 'little')
    assert len(raw) == 84+50*n, 'binary STL expected'
    rec = np.frombuffer(raw, dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]),
                        offset=84, count=n)
    return rec['v'].astype(np.float64)


def mesh_volume(T):
    return float(np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum()/6)
