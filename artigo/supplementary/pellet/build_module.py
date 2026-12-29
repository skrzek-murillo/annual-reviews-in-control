"""Build the anonymised diameter module from the experimental bore records."""
from decimal import Decimal
import json
from pathlib import Path

from owlready2 import AllDisjoint, DataProperty, FunctionalProperty, Imp, ObjectProperty, Thing, World

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "data" / "scaled_ontology_trace.json"


def micrometres(mm):
    value = Decimal(str(mm)) * 1000
    if value != value.to_integral_value():
        raise ValueError("The input requires a finer unit than one micrometre.")
    return int(value)


def main():
    trace = json.loads(SOURCE.read_text(encoding="utf-8"))
    onto = World().get_ontology("https://example.org/cam-planning/drilling#")
    with onto:
        class Bore(Thing): pass
        class Drill(Thing): pass
        class DirectFinalSize(Thing): pass
        class Undersized(DirectFinalSize): pass
        class Oversized(DirectFinalSize): pass
        class ReferForReview(DirectFinalSize): pass
        class DiameterCompatible(DirectFinalSize): pass
        AllDisjoint([ReferForReview, DiameterCompatible])

        class targets(ObjectProperty, FunctionalProperty):
            domain, range = [DirectFinalSize], [Bore]
        class usesDrill(ObjectProperty, FunctionalProperty):
            domain, range = [DirectFinalSize], [Drill]
        class diameterUm(DataProperty, FunctionalProperty):
            range = [int]
        class thresholdUm(DataProperty, FunctionalProperty):
            domain, range = [DirectFinalSize], [int]

        facts = ("DirectFinalSize(?p), targets(?p, ?h), usesDrill(?p, ?t), "
                 "diameterUm(?h, ?b), diameterUm(?t, ?d), thresholdUm(?p, ?e), "
                 "subtract(?lo, ?b, ?e), add(?hi, ?b, ?e), ")
        rules = {
            "UndersizeRule": facts + "lessThan(?d, ?lo) -> Undersized(?p)",
            "OversizeRule": facts + "greaterThan(?d, ?hi) -> Oversized(?p)",
            "ReferUndersize": "Undersized(?p) -> ReferForReview(?p)",
            "ReferOversize": "Oversized(?p) -> ReferForReview(?p)",
            "DiameterMatch": facts + ("greaterThanOrEqual(?d, ?lo), "
                                      "lessThanOrEqual(?d, ?hi) -> DiameterCompatible(?p)"),
        }
        for name, rule in rules.items():
            Imp(name).set_as_rule(rule)

        threshold = micrometres(trace["tool_selection_threshold_mm"])
        t4 = Drill("T4_reported", diameterUm=micrometres(trace["tool"]["diameter_mm"]))
        bores = {}
        for feature in trace["features"]:
            name = feature["bore_id"]
            bore = Bore(name, diameterUm=micrometres(feature["bore_mm"]))
            bores[name] = bore
            DirectFinalSize("T4_" + name, targets=bore, usesDrill=t4, thresholdUm=threshold)

        bore = bores["Bore_01"]
        control = Drill("Hypothetical_17500um", diameterUm=17500)
        DirectFinalSize("Matched_control", targets=bore, usesDrill=control, thresholdUm=threshold)
        unconfirmed = Drill("Diameter_unreported")
        DirectFinalSize("Missing_value_control", targets=bore, usesDrill=unconfirmed, thresholdUm=threshold)
    onto.save(file=str(HERE / "drilling.owl"), format="rdfxml")


if __name__ == "__main__":
    main()
