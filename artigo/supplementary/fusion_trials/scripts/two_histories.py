"""One exported trajectory on two incoming stocks (counterfactual replay).

The native trajectory of B05_direct (nominal axial pass of hole B05) is replayed on
two incoming stocks. Stock A is the blank assumed by the program. Stock B carries a
22 mm counterbore, 6 mm deep, imposed here and not read by the screen. The damage in
B exists before the pass and the pass does not increase it.

What is computed: the screen result, the trajectory hash and the volumes.
What is not: Fusion was not run on stock B. Its flag was read once, on the original
operation, and is copied to both records. The decisions are those the requirements
would give and are assigned here, not taken from a run of the supervisor. Stock B is
outside the initial state (unfinished, U) of the plant in ../../supervisor, where E2
would forbid the cut. Writes data/two_histories.json.

    python scripts/two_histories.py [pitch in mm]
"""
import hashlib
from zmap import *
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
h = float(sys.argv[1]) if len(sys.argv) > 1 else .05
x, y, d, dep = 0., -22., 20., 18.
PRIOR_D, PRIOR_H = 22., 6.
flags = json.load(open(ROOT/'data/placa_validade_nativa.json', encoding='utf-8'))
names = [r['name'] for r in flags]
i = next(k for k, n in enumerate(names) if n.startswith('B05_direct'))
op = read_cl(ROOT/'cl/placa.csv')[i]
program = hashlib.sha256(op['xyz'].tobytes()+op['kind'].tobytes()).hexdigest()[:16]
# the screen reads the operation list and the hole, never the incoming stock
zmin = float(op['xyz'][:, 2].min())
screen = 'pass' if op['d'] == d and abs(-zmin-dep) < 1e-6 else 'conflict'
R = d/2+4.0137
n = int(2*R/h)
hole = np.pi*d*d/4*dep
out = []
for label in 'AB':
    s = Stock(((x-R, x-R+n*h), (y-R, y-R+n*h), (-30., 0.)), h)
    X, Y = np.meshgrid(*s.grid())
    r2 = (X-x)**2+(Y-y)**2
    T = np.where(r2 <= (d/2)**2, -dep, 0.)
    if label == 'B':
        s.H[r2 <= (PRIOR_D/2)**2] = -PRIOR_H
    loss_in = float(np.clip(T-s.H, 0, None).sum()*h*h)
    s.cut(op)
    D = s.H-T
    excess, loss = float(np.clip(D, 0, None).sum()*h*h), float(np.clip(-D, 0, None).sum()*h*h)
    tol = .003*hole                    # chosen between the largest replay error (0.055%) and the smallest fault (0.80%)
    state = 'L' if loss > tol else 'U' if excess > tol else 'F'
    result = {'F': 'match', 'U': 'excess', 'L': 'loss'}[state]
    out.append(dict(history=label, trajectory_sha256=program, tool_mm=op['d'], minimum_z_mm=zmin,
        fusion_flag_read_once=flags[i], incoming_state='U' if loss_in <= tol else 'L',
        inside_plant_initial_state=loss_in <= tol,
        record_without_stock=['propose', screen, 'execute'], comparison_result=result,
        incoming_loss_mm3=round(loss_in, 2), final_excess_mm3=round(excess, 2), final_loss_mm3=round(loss, 2),
        loss_added_by_pass_mm3=round(loss-loss_in, 2), final_state=state,
        hypothetical_decisions=dict(final_comparison='release' if state == 'F' else 'no release',
            incoming_stock_observed='execute' if loss_in <= tol else 'no cut, recovery decision needed')))
assert out[0]['record_without_stock'] == out[1]['record_without_stock']
assert [r['final_state'] for r in out] == ['F', 'L']
exact = np.pi/4*(PRIOR_D**2-d**2)*PRIOR_H
print(json.dumps(out, indent=1)); print('analytic loss in B', round(exact, 1), 'mm3; hole', round(hole, 1), 'mm3')
json.dump(dict(pitch_mm=h, analytic_loss_mm3=round(exact, 1), histories=out),
          open(ROOT/'data/two_histories.json', 'w'), indent=1)
