# Reproducing the additional tests

Use a working copy of the complete project, including the sibling pellet and data directories. Start each command in the directory containing main.tex. The optional analyses run locally, independently of Overleaf. They do not launch Autodesk Fusion. Keep the published files in a separate copy because running the scripts again replaces CSV and JSON files and produces new machine-specific timings.

## Environment

The tests used Python 3.12, Java 21 on PATH, Owlready2 0.49 with Pellet, CadQuery 2.7.0, cadquery-ocp 7.8.1.1.post1, VTK 9.3.1, NumPy 2.3.5 and Matplotlib 3.10.8. Use a clean virtual environment and leave Python assertions enabled. For example, with Java already installed, install the core Python dependencies with

    python -m pip install "cadquery==2.7.0" "cadquery-ocp==7.8.1.1.post1" "vtk==9.3.1" "numpy==2.3.5" "matplotlib==3.10.8" "owlready2==0.49"

The master README describes the other analyses.

## First study

    python supplementary/transfer/route_choice.py

The command needs only the Python standard library and takes no options. It reads
the estimated time of each route and the measured occupancy of the lower band of the
five bores from ../data and writes output/route_choice.csv, with all change points and
illustrative limits. Percentages concern occupancy within the lower band. They are not
tolerances or acceptance of the whole part. Operator times are separate. The solids and
meshes of the first part are private and are not needed.

## Second study

    python supplementary/transfer/transfer.py --step supplementary/transfer/output/Plate_B.step
    python supplementary/transfer/workload.py
    python supplementary/transfer/coordination.py
    python supplementary/transfer/plot_and_check.py
    python supplementary/transfer/preservation_rule.py

The first command uses the archived STEP. To reconstruct it from dimensions, omit the --step argument in a copy. A new file may have a different timestamp. Compare the six recognised cylinder axes, dimensions and the analytic volume of 416740.890327 mm³. The plate is 160 by 100 by 30 mm with the top at Z=0 and its centre at X=Y=0. Each local trial starts with the other five features already finished. All changes are virtual. The procedures do not model holder access, forces, collisions or cutting conditions. A local match requires both volume differences to be at most 0.001 mm³ in the ideal solid calculation. This numerical test is unsuitable as a tolerance for a real stock mesh.

### Contents of output

- Plate_B.step and features.csv give the design and extracted features.
- trials.csv, trace.json and comparison.csv give the 60 original proposals, edits before geometric feedback, differences from the target and nested check counts. The exact_after field describes the first comparison after early edits. Six earlier overcuts still need feedback at this point.
- workflow_trace.csv records the comparison and final proposal in all three methods, including the later corrections. runtime.csv records the rotating batch order and three timings per method. The 180 trace rows are three evaluations of the same 60 cases. No new independent cases are created by repeating the calculation.
- preservation_rule.csv compares the original screen with a rule added after the faults were known. It is a retrospective analysis of the same 60 plans.
- messages.json and roles.csv document the role comparison and the omission of one function at a time. Each process receives the operation data and revision, without a fault label. The comparison uses controlled Python processes, separate from the original programming sessions.
- plot_and_check.py verifies logical consistency, reports medians, writes stock_screen.csv for the first part and draws the plate. Exact elapsed times depend on the host. Start by comparing the actions, geometric differences, plan counts and check counts.
