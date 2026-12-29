# Fusion trials (28 December 2026)

Run by script in Autodesk Fusion 2707.1.38 on copies of the four projects. The
tool reports in ../reports came from version 2705.1.30. The cutting and rapid
distances of all 14 operations agree with those reports. No machine code was
generated and nothing was cut.

| Path | Content |
|---|---|
| data/T1_estoques.csv | Excess material: exported mesh and independent replay |
| data/T2_furos.csv | State of each bore; routes ending in R had their bore volumes corrected |
| data/T3_validade_224.csv | Validity flags mapped onto the 224 revision decisions |
| data/T4_revisao_estoque.csv | Change of incoming stock and flags, 14 operation pairs |
| data/T5_rotas_corrigidas.csv | Routes after bore-volume correction (clearance is assessed separately, see T8) |
| data/T6_prevalencia.csv | Screening saving against the share of faulty plans (arithmetic) |
| data/T7_facetas.csv | Vertices and areas of the exported sections |
| data/T8_colisoes_fusion.csv | Collision totals of the Fusion simulation and rapid moves through material in the replay |
| data/base_*, sim_rep* | Replay after each operation, by pitch in mm |
| data/compara_* | Exported mesh against replay on one grid |
| data/validade_nativa_*, rev_*, estoque_* | Flags and stock changes by trial |
| data/placa_* | Plate: replay results and flags; `ressalto10` is the first run with the 10 mm shoulder, where Fusion attached a warning (passes discarded) to six operations |
| data/T9_furos_S3.csv | S3 bores after operations 3, 4 and 5 at six heights, three pitches and three arc tolerances |
| data/two_histories.json | Counterfactual replay of one trajectory on two incoming stocks; flag read once, decisions assigned by the script (scripts/two_histories.py) |
| data/two_cut_route.json | Four runs of hole B05: loss and excess of each stored stock and the log of the supervisor (scripts/two_cut_route.py, uses ../supervisor/route_model.py) |
| data/plate_robustness.csv | Plate classification at four pitches and three limits (scripts/plate_robustness.py) |
| data/plate_origin.csv, plate_origin_plans.csv | Plate classification for 16 or 256 origins of the grid, by series and by plan (scripts/plate_origin.py) |
| data/T10_perda_S3.csv | S3 missing material by pitch and nominal mesh, vertical difference and shortest distance to the mesh, named `normal` in the columns (scripts/perda_s3.py) |
| data/T10b_picos_S3.csv | The seven vertical peaks and their local refinement; part coordinates removed |
| data/T11_colisoes_por_operacao.csv | Fusion collisions by operation; partly read, partly inferred from marks on the simulation bar (scripts/marcas.py) |
| cl/ | Cutter positions of the plate operations |
| model/Plate_B.step | The plate |
| scripts/zmap.py | Height-map replay (numpy, numba) |
| scripts/placa_sim.py | Plate replay; runs from this folder alone |
| scripts/record_counts.py | Denominators of the validity and warning results, standard library only |
| scripts/cldump.cps | Export of cutter positions |
| scripts/s3_furos.py, imagens_estoque.py, figuras_rotas.py, captura_percursos.py | T9 and Figures 5 and 6; need Fusion or the proprietary part files |
| scripts/compact_figures.py | Assembles Figures 5 and 6 at the printed size from the images of figuras_rotas.py |
| other scripts | Need Fusion or the proprietary part files and are given for inspection |

    python scripts/placa_sim.py 0.05
    python scripts/two_cut_route.py 0.05
    python scripts/two_histories.py 0.05
    python scripts/plate_robustness.py
    python scripts/plate_origin.py
    python scripts/record_counts.py

A pitch of 0.2 mm aligns the grid with walls at multiples of 0.5 mm and must not
be used for absolute volumes. The part model, its toolpaths, operation parameters
and stock meshes are proprietary and not included.
