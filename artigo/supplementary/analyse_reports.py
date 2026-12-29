"""Rebuild the machining scenario data from the four active Fusion Tool Reports.

Run with Python 3 from any directory. No third-party package is required.
The script regenerates CSV/JSON evidence and the LaTeX quantitative elements.
"""
from pathlib import Path
from html.parser import HTMLParser
import csv
import hashlib
import json
import re
from decimal import Decimal, ROUND_HALF_UP

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
DATA = ROOT / 'data'
GENERATED = PROJECT / 'generated'
DATA.mkdir(exist_ok=True)
GENERATED.mkdir(exist_ok=True)


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip = max(0, self.skip - 1)

    def handle_data(self, text):
        if not self.skip and text.strip():
            self.items.append(text.strip())


def field(tokens, name, default=None):
    return tokens[tokens.index(name) + 1] if name in tokens else default


def number(value):
    return None if value is None else float(re.search(r'-?\d+(?:\.\d+)?', value).group())


def seconds(value):
    return sum(int(n) * {'h': 3600, 'm': 60, 's': 1}[u]
               for n, u in re.findall(r'(\d+)([hms])', value))


def clock(value):
    return f'{int(value)//3600:02d}:{int(value)%3600//60:02d}:{int(value)%60:02d}'


def metres(value_mm):
    return format((Decimal(str(value_mm)) / Decimal('1000')).quantize(
        Decimal('0.001'), rounding=ROUND_HALF_UP), '.3f')


def dimensions(tokens, name):
    values = []
    for token in tokens[tokens.index(name) + 1:]:
        if re.fullmatch(r'D[XYZ]:\s*[-\d.]+mm', token):
            values.append(number(token))
            if len(values) == 3:
                return values
    raise ValueError(f'Missing dimensions: {name}')


names = {
    'Adaptativo': '3D adaptive', 'Contorno': '3D contour',
    'Plano': 'Flat (Plano1)', 'Espiral com transformação': 'Morph Spiral',
    'Furação': 'Drilling', 'Circular': 'Circular', 'Faceamento': 'Facing'
}
manifest = json.loads((ROOT / 'evidence_manifest.json').read_text(encoding='utf-8'))
for asset in manifest:
    path = PROJECT / asset['project_path']
    if hashlib.sha256(path.read_bytes()).hexdigest() != asset['project_sha256']:
        raise ValueError('Unexpected file hash for ' + asset['label'])
reports, operations = [], []
for sid in ['S1', 'S2', 'S3', 'S4']:
    source = ROOT / 'reports' / f'{sid}.html'
    raw = source.read_text(encoding='utf-8')
    parser = TextParser()
    parser.feed(raw)
    tokens = parser.items
    total = tokens[tokens.index('Total') + 1:tokens.index('Ferramentas')]
    starts = [i for i, token in enumerate(tokens) if re.fullmatch(r'Operação \d+/\d+', token)]
    current = []
    for j, a in enumerate(starts):
        b = starts[j + 1] if j + 1 < len(starts) else tokens.index('Gerado por')
        block = tokens[a:b]
        split = next(i for i, token in enumerate(block) if re.fullmatch(r'T\d+', token))
        op, tool = block[:split], block[split:]
        description = field(op, 'Descrição:')
        strategy = field(op, 'Operação:') or re.sub(r'\d+$', '', description)
        row = {
            'scenario': sid, 'source_file': source.name, 'operation_order': j + 1,
            'operation_name_pt': description, 'strategy_pt': strategy,
            'strategy_en': names[strategy], 'tool': tool[0],
            'tool_type_pt': field(tool, 'Tipo:'),
            'diameter_mm': number(field(tool, 'Diâmetro:')),
            'cutting_edges': int(number(field(tool, 'Flutes:'))),
            'reported_tool_length_mm': number(field(tool, 'Comprimento:')),
            'max_rpm': number(field(op, 'Velocidade máxima de rotação:')),
            'max_feed_mm_min': number(field(op, 'Maximum Feedrate:')),
            'cutting_distance_mm': number(field(op, 'Cutting Distance:')),
            'rapid_distance_mm': number(field(op, 'Distância rápida:')),
            'estimated_time_s': seconds(field(op, 'Estimated Cycle Time:')),
            'tolerance_mm': number(field(op, 'Tolerância:')),
            'stock_to_leave_mm': number(field(op, 'Bloco a ser deixado:')),
            'max_stepdown_mm': number(field(op, 'Incremento máximo:')),
            'optimal_load_mm': number(field(op, 'Carga ideal:')),
            'max_stepover_mm': number(field(op, 'Passo lateral máximo:')),
            'min_z_mm': number(field(op, 'Minimum Z:')),
            'max_z_mm': number(field(op, 'Maximum Z:'))
        }
        if sid == 'S3' and strategy == 'Furação':
            row['strategy_en'] = 'Drill cycle'
        current.append(row)
    report = {
        'scenario': sid, 'source_file': source.name,
        'document_as_reported': field(tokens, 'Document Path:'),
        'job_as_reported': field(tokens, 'Job Description:'),
        'generated_by': tokens[-2], 'exported_at_as_reported': tokens[-1],
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'operations': int(field(total, 'Number Of Operations:')),
        'tools': int(field(total, 'Number Of Tools:')),
        'total_time_s': seconds(field(total, 'Estimated Cycle Time:')),
        'cutting_distance_mm': number(field(total, 'Cutting Distance:')),
        'rapid_distance_mm': number(field(total, 'Distância rápida:')),
        'max_rpm': number(field(total, 'Velocidade máxima de rotação:')),
        'max_feed_mm_min': number(field(total, 'Maximum Feedrate:')),
        'min_z_mm': number(field(total, 'Minimum Z:')),
        'max_z_mm': number(field(total, 'Maximum Z:')),
        'stock_dimensions_mm': dimensions(tokens, 'Bloco'),
        'part_dimensions_mm': dimensions(tokens, 'Peça')
    }
    assert report['operations'] == len(current)
    assert min(o['min_z_mm'] for o in current) == report['min_z_mm']
    assert max(o['max_z_mm'] for o in current) == report['max_z_mm']
    assert report['tools'] == len({op['tool'] for op in current})
    for attr in ['cutting_distance_mm', 'rapid_distance_mm']:
        assert abs(sum(op[attr] for op in current) - report[attr]) <= 0.02
    report['sum_displayed_operation_time_s'] = sum(op['estimated_time_s'] for op in current)
    report['unallocated_residual_s'] = report['total_time_s'] - report['sum_displayed_operation_time_s']
    assert report['unallocated_residual_s'] >= 0
    report['time_hms'] = clock(report['total_time_s'])
    # Fingerprint machining settings, excluding source names, identifiers and dates.
    settings = [{k: v for k, v in op.items() if k not in ('scenario', 'source_file', 'operation_name_pt')}
                for op in current]
    report['operation_configuration_sha256'] = hashlib.sha256(
        json.dumps(settings, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    for op in current:
        op['time_hms'] = clock(op['estimated_time_s'])
        op['share_of_total_pct'] = 100 * op['estimated_time_s'] / report['total_time_s']
    operations.extend(current)
    reports.append(report)

assert len({r['operation_configuration_sha256'] for r in reports}) == 4
# Tool identifiers are matched across reports at the level of the exported attributes.
for tool_id in sorted({op['tool'] for op in operations}):
    specs = {(op['tool_type_pt'], op['diameter_mm'], op['cutting_edges'])
             for op in operations if op['tool'] == tool_id}
    assert len(specs) == 1, (tool_id, specs)

best = min(reports, key=lambda r: r['total_time_s'])
comparisons = []
for report in reports:
    comparisons.append({
        'reference_scenario': report['scenario'], 'compared_scenario': best['scenario'],
        'difference_s': report['total_time_s'] - best['total_time_s'],
        'difference_hms': clock(report['total_time_s'] - best['total_time_s']),
        'lower_time_pct': 100 * (report['total_time_s'] - best['total_time_s']) / report['total_time_s']
    })
for filename, rows in [('scenario_summary', reports), ('operation_details', operations),
                       ('time_comparisons', comparisons)]:
    with (DATA / f'{filename}.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
(DATA / 'extracted_data.json').write_text(json.dumps({
    'reports': reports, 'operations': operations, 'comparisons': comparisons,
    'unique_configurations': 4,
    'comparison_scope': 'CAM estimates. Final geometries have not been compared.'
}, ensure_ascii=False, indent=2) + '\n')

words = {'S1': 'One', 'S2': 'Two', 'S3': 'Three', 'S4': 'Four'}
macros = ['% Generated from supplementary/reports by supplementary/analyse_reports.py.']
for r in reports:
    name = words[r['scenario']]
    for suffix, value in [('Time', r['time_hms']), ('Ops', r['operations']),
                          ('Tools', r['tools']), ('MinZ', f"{r['min_z_mm']:g}"),
                          ('Cut', metres(r['cutting_distance_mm'])),
                          ('Rapid', metres(r['rapid_distance_mm'])),
                          ('Residual', r['unallocated_residual_s'])]:
        macros.append(r'\newcommand{\S' + name + suffix + '}{' + str(value) + '}')
(GENERATED / 'scenario_values.tex').write_text('\n'.join(macros) + '\n')

rows = [r'\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lrlrrrr@{}}',
        r'\toprule',
        r'Route & Step & Strategy / tool & Cutting (m) & Rapid (m) & $Z_{\min}$ (mm) & hh:mm:ss \\',
        r'\midrule']
for n, report in enumerate(reports):
    sid = report['scenario']
    for j, op in enumerate(o for o in operations if o['scenario'] == sid):
        rows.append(f"{sid if j == 0 else ''} & {op['operation_order']} & {op['strategy_en'].split(' (')[0]} / {op['tool']} & "
                    f"{metres(op['cutting_distance_mm'])} & {metres(op['rapid_distance_mm'])} & ${op['min_z_mm']:g}$ & {op['time_hms']} " + r'\\')
    rows.append(r'\multicolumn{3}{@{}l}{\emph{' + str(report['operations']) + ' operations, ' + str(report['tools']) + ' tools}} & '
                + f"{metres(report['cutting_distance_mm'])} & {metres(report['rapid_distance_mm'])} & ${report['min_z_mm']:g}$ & "
                + r'\textbf{' + report['time_hms'] + '} ' + r'\\')
    rows.append(r'\midrule' if n < 3 else r'\bottomrule')
rows.append(r'\end{tabular*}')
(GENERATED / 'operation_table.tex').write_text('\n'.join(rows) + '\n')
print(json.dumps({'scenario_totals': {r['scenario']: r['time_hms'] for r in reports},
                  'operations': {r['scenario']: r['operations'] for r in reports},
                  'tools': {r['scenario']: r['tools'] for r in reports},
                  'unique_configurations': 4, 'residuals_s': [r['unallocated_residual_s'] for r in reports]}, indent=2))
