"""Replay intent and evidence changes. These are tests, not historical agent messages."""
from pathlib import Path
from owlready2 import World, sync_reasoner_pellet, Thing, ObjectProperty, AllDisjoint
import json

ROOT=Path(__file__).resolve().parent
def main():
    world=World()
    o=world.get_ontology((ROOT/'drilling.owl').as_uri()).load()
    # Use a separate pilot vocabulary: usesDrill and targets in the source module
    # have DirectFinalSize as their domain and would silently change its type.
    with o:
        class Pilot(Thing): pass
        class pilotTarget(ObjectProperty): pass
        class pilotDrill(ObjectProperty): pass
        AllDisjoint([Pilot, o.DirectFinalSize])
    first=Pilot('PilotContext',pilotTarget=[o.Bore_01],pilotDrill=[o.T4_reported])
    versions=[first,o.T4_Bore_01,o.Missing_value_control,o.Matched_control]
    assert all(not o[c].instances() for c in ('DiameterCompatible','ReferForReview'))
    sync_reasoner_pellet(world, debug=0)
    trace=[]
    for i,v in enumerate(versions):
        classes=v.INDIRECT_is_a
        direct=o.DirectFinalSize in classes
        passed=o.DiameterCompatible in classes
        mismatch=o.ReferForReview in classes
        assert not (passed and mismatch)
        if not direct:
            assert not passed and not mismatch
            disposition='outside final-size rule'
            action='strategy: establish intent'
        elif mismatch:
            disposition='revise'
            action='tooling: request a different drill'
        elif not passed:
            disposition='defer'
            action='operator: supply diameter'
        else:
            disposition='pass diameter only'
            action='parameters: require independent qualification'
        tool=v.usesDrill if direct else v.pilotDrill[0]
        bore=v.targets if direct else v.pilotTarget[0]
        assert bore==o.Bore_01
        trace.append(dict(version=i,context=v.name,bore=bore.name,bore_um=bore.diameterUm,
                     intent='direct final size' if direct else 'pilot',
                     tool_record=tool.name,tool_um=tool.diameterUm,disposition=disposition,
                     next_action=action,cam_requested=False))
    assert [s['disposition'] for s in trace]==['outside final-size rule','revise','defer','pass diameter only']
    (ROOT.parent/'data'/'intent_replay.json').write_text(json.dumps(trace,indent=2)+'\n',encoding='utf-8')
    print('Intent replay verified', [s['disposition'] for s in trace])

if __name__=='__main__':
    main()
