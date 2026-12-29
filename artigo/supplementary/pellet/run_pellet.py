"""Classify the supplied OWL file in a fresh world. Writes JSON to stdout."""
from pathlib import Path
import json

from owlready2 import World, sync_reasoner_pellet

HERE = Path(__file__).resolve().parent
RESULT_CLASSES = ("Undersized", "Oversized", "ReferForReview", "DiameterCompatible")


def main():
    world = World()
    ontology = world.get_ontology((HERE / "drilling.owl").as_uri()).load()
    proposals = sorted(ontology.DirectFinalSize.instances(), key=lambda p: p.name)
    if any(ontology[name].instances() for name in RESULT_CLASSES):
        raise RuntimeError("Input ontology already contains outcome assertions.")
    # The reasoner receives only the OWL graph. It cannot read either the
    # archived classifications or the expected test results below.
    sync_reasoner_pellet(world, debug=0)
    results = {p.name: sorted(name for name in RESULT_CLASSES
                              if ontology[name] in p.INDIRECT_is_a) for p in proposals}
    expected = {
        "T4_Bore_%02d" % i: ["ReferForReview", "Undersized"] for i in range(1, 6)
    }
    expected.update(Matched_control=["DiameterCompatible"], Missing_value_control=[])
    if results != expected:
        raise AssertionError(f"Unexpected inferred memberships: {results}")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
