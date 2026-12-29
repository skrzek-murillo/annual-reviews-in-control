# Reproduce the diameter decision

From the root of the extracted Overleaf project, use a Python environment with Java on the PATH. This release was run with Python 3.12, OpenJDK 21 and the Pellet 2.3.1 distribution bundled with Owlready2 0.49.

    python -m pip install -r supplementary/pellet/requirements.txt
    python supplementary/pellet/run_pellet.py
    python supplementary/pellet/check_boundaries.py

The runner loads `drilling.owl` into a new ontology world. It checks that no individual has an asserted outcome class, invokes Pellet and prints the inferred classes of all proposals. Its assertions compare the output only after reasoning. The printed JSON should equal `expected_results.json`. No network access is needed once the dependency has been installed. To inspect the ontology in Protégé, open `drilling.owl` and inspect the SWRL rules and named individuals.

## Inputs and scope

The five T4 proposals are retrospective single-pass, final-diameter drilling proposals for the experimental bores. The tool diameter is 10 mm. Bore_01, Bore_03 and Bore_04 are 17.5 mm. Bore_02 and Bore_05 are 38.5 mm. The tool-selection threshold is 0.01 mm. The matched and missing-value controls use Bore_01. The 17.5 mm matched tool is hypothetical. Neither control is a Fusion export.

Five rules implement this independent, anonymised diameter module. Inputs are stored in integer micrometres. Below the lower bound, Pellet infers undersize and referral. Above the upper bound, it infers oversize and referral. The closed interval qualifies only the diameter comparison. With a missing value no rule establishes an outcome, so the caller reports the diameter check as unresolved. A narrower pilot drill could be proposed under a different operation intent. Reach, material, cutting parameters, tool availability and the flat counterbore floor require separate checks. The OWL file contains no commercial geometry.

## Regenerate the input graph (optional)

    python supplementary/pellet/build_module.py

The builder reads the local bore identifiers, nominal dimensions, T4 record and selection threshold from `../data/scaled_ontology_trace.json` relative to this directory. It adds the two labelled controls. The stored classifications in the trace are never used to build the ontology. The OWL file directly supplied in this release is sufficient to run the inference.

## Test the endpoints

The second command tests each of five feature occurrences against six new drill records. Their offsets in micrometres are −11, −10, 0, +10, +11 and a missing diameter. The last case omits the diameter property. It writes `supplementary/data/rule_boundaries.csv` and compares the inferred status of each proposal with an independent interval calculation. Expected counts are 15 compatible, 10 for review and five unresolved. These are logic tests on two nominal diameters. They do not reproduce the selection of faces in the historical CAM runs.

## Changes of intent and cutter records

Run the following from the project root after installing the pinned dependencies.

    python supplementary/pellet/intent_replay.py
    python supplementary/pellet/recheck.py

The intent replay creates a pilot context outside the domain of direct final sizing. It then reads the three final-size records for Bore_01 as separate versions and uses inference to assign next actions. The two explicitly hypothetical control records do not describe the historical correction. See `data/intent_replay.json` under the supplementary directory.

The second script writes `revisions.owl` and two CSV files, `data/recheck_detail.csv` and `data/recheck_summary.csv`. Each trial contains separate individuals so that a changed record in one trial cannot affect another. All 16 subsets are tested, including the empty control. Only route order and tool identity come from the machining reports. The tool versions are hypothetical. A preceding-stock dependency is conservatively assumed between successive operations. Any change in the ordered tool-version history through the current cut is sufficient to renew the check. A mark is not evidence that this cut has failed or that a new path was physically needed.

## Review scopes

Run revision_scope.py after recheck.py. The CSV groups 14 checks in each of 16 subsets. Four single changes place 39 of 56 checks in affected routes. Eleven precede the change and 28 require review. The 15 nonempty subsets include 186 checks within affected routes and retain 27. No duration or physical outcome is attached to a mark.

## Section comparison and validity replay

Run coverage.py after analyse_reports.py. The graph in coverage.owl contains inputs and nine SWRL rules. The shared operation identifiers occur at four planes. Baseline rows in section_trials.csv and section_decisions.csv use source=report and Z = -110 mm. The edge, below_edge and bottom rows keep the same operations at -92, -92.001 and -125 mm. The other six sources are single-field control changes. A diameter-compatible lateral cut can move sideward, while a direct axial sizing pass has to match the bore. The trial links each requirement to one operation before evaluating the conjunction. Positive and zero stock classes mean a reported allowance, never a measured residual.

The file validity_replay.csv expands 60 per-route binary cases. Read assumed_valid as a string, including leading zeros. A one denotes a hypothetical valid existing path, a zero a hypothetical invalid existing path. In this model, moving the required plane leaves the path flags fixed. S2 has eight and S4 has sixteen cases with different requests between the two sections. These cases describe API input combinations. The conditional balance in section_bound.json uses a 34 mm band, five ideal openings and the sole S4 deep operation.

## Radial geometry

Run radial_review.py after coverage.py. The file radial.owl contains two rules linking the interval swept by a peripheral orbit and a central opening to a target wall. A gap requires two measured limits in the simplified model. The program builds ideal solids from dimensions and tests their Boolean difference with Open CASCADE independently of the SWRL comparisons. The outputs are radial_comparison.csv and route_review.csv. The latter joins the common prospective test to each route's existing request. The same five tests are reused across routes. No independent replications are implied. All lengths use mm in the tables and integer micrometres for the rule evaluation. The files contain no controller instructions.
