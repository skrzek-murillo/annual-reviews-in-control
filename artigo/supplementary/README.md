# Supplementary data and code

| Path | Content |
|---|---|
| review_codes.csv | Codes of the article |
| reading_researcher1.csv, reading_researcher2.csv | Codes in the forms of the two researchers, with the version read |
| reading_evidence_pt.csv | Location and justification of every code in both forms, as received, in Portuguese |
| reading_differences.csv | The 12 codes on which the two forms differ |
| author_check_pt.csv | The 69 decisions of an author (M.S.): 12 differences, 24 codes that differ from the preliminary ones, 33 codes checked against the full texts |
| review_corpus.csv, review_coding_notes.csv | Preliminary coding, first model (Claude, Anthropic): codes, passages and reasons |
| second_coder_form.csv | Preliminary coding, second model (ChatGPT, OpenAI) |
| coding_resolution.csv, review_reconciled.csv | The 73 disagreements of the two models with the reconciled code and reason; resulting codes |
| reading_against_reconciled.csv | The 24 codes on which both researchers differ from the reconciled ones |
| coder_agreement.py | Agreement and kappa; checks that the files match; writes the two agreement tables; `--form FILE.csv` compares a further form |
| build_corpus_table.py | Checks the codes of the article against the readings and decisions; writes the coded comparison, the sensitivity table and the counts |
| excluded_studies.csv | One study removed because its main text could not be obtained |

| Path | Content |
|---|---|
| search_expressions.csv | Expressions of the third search |
| formal_verification_search.py, .csv | Expressions and results of the search for formal verification of NC programs |
| supervisor/ | One-cut model: synthesis, observability and termination tests. route_model.py: route of n cuts, stored stocks and first loss (standard library only) |
| s3/ | Sections of the four simulated stocks and equivalent radii (needs shapely); S3 bores by operation |
| screening/ | Arithmetic of the screening saving and of its cost limit |
| plot_figures.py | Figures 3, 7 and 8 (needs numpy, matplotlib, shapely) |
| reports/, data/, observations/ | Masked Fusion tool reports and extracted data |
| pellet/ | OWL/SWRL modules for section, radial, drilling and revision checks |
| transfer/ | Plate test with 60 constructed plans; revised proposals are screened again |
| fusion_trials/ | Native Fusion trials, independent replay, validity flags and warnings |

Run from the project root, for example:

    python supplementary/supervisor/supervisor_model.py 3
    python supplementary/supervisor/route_model.py
    python supplementary/fusion_trials/scripts/two_cut_route.py
    python supplementary/s3/section_radii.py
    python supplementary/s3/bore_by_operation.py
    python supplementary/screening/screening_model.py
    python supplementary/build_corpus_table.py
    python supplementary/plot_figures.py

The remaining scripts in this folder belong to background analyses of the same
reports (inventory, query order, cutting data and time sensitivity). They are kept
for traceability and are not used in the article. The CAD model, CAM project and
stock meshes of the four-route study are proprietary and not included.
