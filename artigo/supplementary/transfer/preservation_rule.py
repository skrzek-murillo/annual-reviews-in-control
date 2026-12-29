"""Retrospective screen with one more rule on the 60 constructed plans.

Rule: no concentric axial cut of positive depth may exceed the nominal diameter,
wherever it stands in the sequence. The rule was written after the six remaining
faults were known, so this is an analysis of the test and not a validation.
    python supplementary/transfer/preservation_rule.py
"""
import csv, json
from transfer import HERE, extract, alternatives, procedure, evaluate
from workload import fix


def preserves(f, ops):
    return not any(o.mode == 'A' and o.dx == 0 and o.depth > 0 and o.diameter > f.d for o in ops)


target, holes = extract(HERE / 'output' / 'Plate_B.step')
out = []
for name, screen in (('procedural', lambda f, p: procedure(f, p)[-1]),
                     ('procedural_and_preservation', lambda f, p: procedure(f, p)[-1] and preserves(f, p))):
    early = checks = final = false_alarms = 0
    for f in holes:
        for plan in alternatives(f).values():
            sound = evaluate(f, plan, target)[2]
            forward = screen(f, plan)
            if not forward:
                early += 1; false_alarms += sound
                plan, _ = fix(f, plan)
            ok = evaluate(f, plan, target)[2]; checks += 1
            if not ok:
                plan, _ = fix(f, plan)
                ok = evaluate(f, plan, target)[2]; checks += 1
            final += ok
    out.append(dict(screen=name, early_revisions=early, comparisons=checks, final_matches=final,
                    sound_plans_flagged=false_alarms, saving_pct=round(100 * (105 - checks) / 105, 1)))
    print(out[-1])
assert out[0]['comparisons'] == 66 and out[1]['comparisons'] == 60
with (HERE / 'output' / 'preservation_rule.csv').open('w', newline='') as fp:
    w = csv.DictWriter(fp, list(out[0]), lineterminator='\n'); w.writeheader(); w.writerows(out)
