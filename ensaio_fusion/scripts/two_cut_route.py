"""Hole B05 supervised by the route model, with observations from native trajectories.

Two programs exported from Fusion (the nominal 20 mm pass alone, and a 22 mm cut
followed by the nominal pass) are replayed on two incoming stocks (the blank, and the
blank with an imposed 22 mm counterbore 6 mm deep). Every stored stock is measured. The
supervisor of ../../supervisor/route_model.py then acts on these measurements. It sees a
stock only when it compares it, and it enables an event only if the event is legal in
every state consistent with what it has seen. Every program, a revised one included, is
proposed and screened before its first cut (E1). Fusion was not run on the damaged stock.

Two policies: 'step' compares each stock before it is cut (E2 strict); 'final' compares
the last stock first and, after a loss, searches the stored stocks by bisection (E2
relaxed). The recovery is fixed: new blank if the incoming stock is damaged, otherwise
restart from the stock before the offending cut and drop that cut.

    python scripts/two_cut_route.py [pitch in mm]
"""
import json, sys
from pathlib import Path
from zmap import *
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent/'supervisor'))
import route_model as rm

h = float(sys.argv[1]) if len(sys.argv) > 1 else .05
x, y, d, dep = 0., -22., 20., 18.
LIMIT = .003*np.pi*d*d/4*dep          # limit of the numerical test, not a tolerance
names = [r['name'] for r in json.load(open(ROOT/'data/placa_validade_nativa.json', encoding='utf-8'))]
ops = dict(zip(names, read_cl(ROOT/'cl/placa.csv')))
CUT = {'nominal': ops['B05_direct_0'], 'oversized': ops['B05_prior_0']}
assert np.array_equal(ops['B05_prior_1']['xyz'][:, 2].min(), CUT['nominal']['xyz'][:, 2].min())
R = d/2+4.0137
N = int(2*R/h)


def stocks(damaged, program):
    """Excess and loss (mm3) of S0, S1, ... for one program on one incoming stock."""
    s = Stock(((x-R, x-R+N*h), (y-R, y-R+N*h), (-30., 0.)), h)
    X, Y = np.meshgrid(*s.grid())
    r2 = (X-x)**2+(Y-y)**2
    T = np.where(r2 <= (d/2)**2, -dep, 0.)
    if damaged:
        s.H[r2 <= 11.**2] = -6.
    out = []
    for c in (None, *program):
        if c:
            s.cut(CUT[c])
        D = s.H-T
        out.append((float(np.clip(D, 0, None).sum()*h*h), float(np.clip(-D, 0, None).sum()*h*h)))
    return out


def submit(program, log):
    """Propose and screen: some cut must have the diameter and the depth of the hole at
    its centre. The screen reads the operations and never the stock."""
    def fits(o):
        p = o['xyz']
        return o['d'] == d and abs(p[:, 2].min()+dep) < 1e-6 and np.allclose(p[p[:, 2] < 0][:, :2], (x, y))
    assert any(fits(CUT[c]) for c in program)
    log.extend(('propose', 'pass'))


def supervise(damaged, program, strict):
    program, log, n_cmp, n_cut = list(program), [], 0, 0
    lost_first = None
    k, est = 0, rm.start(len(program), True)
    submit(program, log)
    while True:
        n, S = len(program), stocks(damaged, program)
        stored, bad = tuple(range(n+1)), None

        def compare(j):
            nonlocal est, n_cmp
            assert ('compare', j) in rm.controllable(k, est, n, stored, strict, True)
            e, l = S[j]
            a = 'loss' if l > LIMIT else 'clear' if j < n else 'match' if e <= LIMIT else 'excess'
            est = frozenset(z for z in est if rm.answer(z, j, n) == a)
            assert est
            n_cmp += 1
            log.append(f'compare S{j}: {a}')
            return a
        while bad is None and k < n:
            # what is known of a stored stock is kept, so it is compared only if it may have a loss
            if strict and any(rm.lost(z, k) for z in est) and compare(k) == 'loss':
                bad = k; break
            assert ('execute', k+1) in rm.controllable(k, est, n, stored, strict, True)
            est = frozenset().union(*(rm.cut(z, k+1, n) for z in est)); k += 1; n_cut += 1
            log.append(f'execute {program[k-1]}')
        if bad is None:
            a = compare(n)
            if a == 'match':
                assert ('release', 0) in rm.controllable(k, est, n, stored, strict, True)
                log.append('release')
                return dict(comparisons=n_cmp, cuts=n_cut, first_loss=lost_first, log=log)
            assert a == 'loss'
            while len({z[0] for z in est}) > 1:      # bisection over the possible first losses
                c = sorted(z[0] for z in est)
                compare(c[(len(c)-1)//2])
            bad = next(iter(est))[0]
        lost_first = lost_first or f'S{bad}'
        if bad == 0:
            log.append('replace blank'); damaged = False
            k, est = 0, rm.start(n, True)
        else:
            assert ('restart', bad-1) in rm.controllable(k, est, n, stored, strict, True)
            log.append(f'restart from S{bad-1}, drop {program[bad-1]}'); del program[bad-1]
            k, est = bad-1, frozenset({(None, 'U')})
            submit(program, log)                 # E1: a revised program is a new proposal


out = []
for damaged in (False, True):
    for program in (('nominal',), ('oversized', 'nominal')):
        S = stocks(damaged, program)
        r = dict(incoming='damaged' if damaged else 'blank', program='+'.join(program),
                 record_without_comparison='propose, pass'+', execute'*len(program),
                 loss_mm3=[round(l, 2) for _, l in S], excess_mm3=[round(e, 2) for e, _ in S],
                 step=supervise(damaged, program, True), final=supervise(damaged, program, False))
        out.append(r)
        print(json.dumps(r, indent=1))
# identical records, opposite requirement on release: Proposition 1 with a hidden incoming stock
assert out[0]['record_without_comparison'] == out[2]['record_without_comparison']
assert out[0]['loss_mm3'][-1] <= LIMIT < out[2]['loss_mm3'][-1]
json.dump(dict(pitch_mm=h, limit_mm3=round(LIMIT, 2), runs=out), open(ROOT/'data/two_cut_route.json', 'w'), indent=1)
