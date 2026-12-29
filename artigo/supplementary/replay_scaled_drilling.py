#!/usr/bin/env python3
"""Replay the dimensional predicate and check the real S4 report metadata.

This audit does not replay Fusion API calls, original agent messages, or the
SWRL reasoner. Its feature/ontology input is a masked extract of the independent
scaled STEP/OWL verification. It checks the two branches without joining faces.
"""
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
import re
from html import unescape

base = Path(__file__).resolve().parent
src = json.loads((base / 'data/scaled_ontology_trace.json').read_text())
cam = json.loads((base / 'data/extracted_data.json').read_text())
s4 = next(x for x in cam['reports'] if x['scenario'] == 'S4')
op = next(x for x in cam['operations'] if x['scenario'] == 'S4' and x['operation_order'] == 4)
D = lambda x: Decimal(str(x))
assert src['scale'] == 7
assert src['scaled_step_envelope_mm'] == [385, 224, 126]
assert list(map(D, s4['part_dimensions_mm'])) == list(map(D, src['scaled_step_envelope_mm']))
assert s4['stock_dimensions_mm'] == [387.0, 226.0, 127.0]
assert (op['operation_name_pt'], op['strategy_en'], op['tool'], op['diameter_mm'],
        op['estimated_time_s'], op['max_rpm'], op['max_feed_mm_min']) == (
            'Furação1', 'Drilling', 'T4', 10.0, 20, 5000.0, 1000.0)
raw_report = (base / 'reports/S4.html').read_text(encoding='utf-8')
row = next(x for x in raw_report.splitlines() if 'Furação1' in x)
angle = re.search(r'Ângulo da Ponta:\s*</div>\s*<div[^>]*>\s*(\d+)°', unescape(row))
assert angle and int(angle.group(1)) == src['tool']['point_angle_deg'] == 118
assert D(op['diameter_mm']) == D(src['tool']['diameter_mm'])
features = src['features']
assert Counter(D(x['bore_mm']) for x in features) == {D(17.5): 3, D(38.5): 2}
assert Counter(D(x['counterbore_mm']) for x in features) == {D(28): 3, D(70): 2}
delta = D(src['tool_selection_threshold_mm'])
issues = {x['bore_id']: str(D(x['bore_mm']) - D(op['diameter_mm']))
          for x in features if D(op['diameter_mm']) < D(x['bore_mm']) - delta}
assert sorted(issues) == sorted(src['owl_output']['diameter_conflicts'])
assert src['owl_output']['candidate_classification'] == 'BlockedByToolMismatch'
assert {x['counterbore_id'] for x in features} == set(src['owl_output']['flat_floor_conflicts'])
assert src['historical_fusion_selected_faces'] is None and src['historical_agent_decision'] is None
print(json.dumps({
    'scaled_part_mm': s4['part_dimensions_mm'],
    'strategy_replay': 'direct final-size drilling',
    'tooling_replay': src['tool'],
    'parameter_evidence': {'reported_max_rpm': op['max_rpm'], 'reported_max_feed_mm_min': op['max_feed_mm_min']},
    'bore_diameter_shortfall_mm': issues,
    'ontology_replay': src['owl_output'],
    'fusion_s4_export': {'operation_number': op['operation_order'], 'tool': op['tool'], 'reported_seconds': op['estimated_time_s']},
    'scope': 'Offline verification only; no historical face- or agent-level link established.'
}, ensure_ascii=False, indent=2))
