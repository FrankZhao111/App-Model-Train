"""Reproduce specialist coding without editing original CSV bytes (stdlib only)."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parent
BOOK = json.loads((ROOT / 'master_codebook.json').read_text(encoding='utf-8'))
_MISSING = set(BOOK['missing_policy']['accepted_labels'])
_DASHES = str.maketrans({c: '-' for c in '\u2010\u2011\u2012\u2013\u2014\u2212'})


def normalize(value):
    if value is None:
        return None
    text = ' '.join(str(value).strip().lower().translate(_DASHES).split())
    return None if text in _MISSING else text


def specialist_config(specialist):
    key = str(specialist).upper()
    if key in BOOK['specialists']:
        return key, BOOK['specialists'][key]
    for key, config in BOOK['specialists'].items():
        if str(specialist).lower().replace('_', ' ') == config['name'].lower():
            return key, config
    raise ValueError(f'Unknown specialist: {specialist!r}')


def ordinal_codes(field, specialist):
    _, config = specialist_config(specialist)
    return config.get('ordinal_code_overrides', {}).get(field, BOOK['fields'][field].get('codes', {}))


def field_columns(field):
    spec = BOOK['fields'][field]
    if spec['encoding'] == 'one_hot':
        return [c['output_column'] for c in spec['categories']]
    if spec['encoding'] == 'ordered_steps':
        return [c['output_column'] for c in spec['step_columns']] + [spec['special_response']['output_column']]
    return [spec['output_column']]


def model_columns(specialist):
    _, config = specialist_config(specialist)
    columns = []
    for field in config['input_fields']:
        columns.extend(field_columns(field))
    return columns


def encode_record(specialist, answers):
    """Encode canonical labels or documented answer aliases, in fixed column order.

    Missing values stay None (blank cells on CSV export); no imputation is done.
    Extra fields, including provenance, are ignored. Unknown nonmissing answers fail.
    """
    _, config = specialist_config(specialist)
    encoded = {}
    for field in config['input_fields']:
        spec = BOOK['fields'][field]
        value = normalize(answers.get(field))
        if field == 'sex' and value in BOOK['missing_policy']['sex_extra_missing']:
            value = None
        value = spec.get('aliases', {}).get(value, value)
        kind = spec['encoding']
        if kind == 'one_hot':
            valid = {c['value'] for c in spec['categories']}
            if value is not None and value not in valid:
                raise ValueError(f'{field}: unrecognized category {value!r}')
            for category in spec['categories']:
                encoded[category['output_column']] = None if value is None else int(value == category['value'])
        elif kind == 'ordered_steps':
            special = spec['special_response']
            ranks = {category['value']: category['rank'] for category in spec['ordered_categories']}
            if value is None:
                encoded.update(dict.fromkeys(field_columns(field), None))
            elif value == special['value']:
                encoded.update({step['output_column']: special['step_fill_value'] for step in spec['step_columns']})
                encoded[special['output_column']] = 1
            elif value in ranks:
                encoded.update({step['output_column']: int(ranks[value] >= step['minimum_rank'])
                                for step in spec['step_columns']})
                encoded[special['output_column']] = 0
            else:
                raise ValueError(f'{field}: unrecognized category {value!r}')
        elif kind == 'ordinal':
            codes = ordinal_codes(field, specialist)
            if value is not None and value not in codes:
                raise ValueError(f'{field}: category {value!r} not configured for {config["name"]}')
            encoded[spec['output_column']] = None if value is None else codes[value]
        elif kind == 'binary':
            codes = BOOK['binary_input_codes']
            if value is not None and value not in codes:
                raise ValueError(f'{field}: expected a documented Yes/No or 0/1 response, got {value!r}')
            encoded[spec['output_column']] = None if value is None else codes[value]
        else:
            raise ValueError(f'Unknown encoding {kind!r}')
    return encoded


def number(value, name, *, whole=False):
    value = normalize(value)
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f'{name} must be an exact number') from exc
    if not math.isfinite(result) or (whole and not result.is_integer()):
        raise ValueError(f'{name} must be a finite {"whole " if whole else ""}number')
    return result


def age_to_band(age):
    age = number(age, 'age', whole=True)
    if age is None:
        return None
    if age < 20:
        raise ValueError('age must be at least 20')
    return '20-39' if age < 40 else '40-59' if age < 60 else '60-79' if age < 80 else '80+'


def duration_to_band(current_age, diagnosis_age):
    current = number(current_age, 'current age', whole=True)
    diagnosed = number(diagnosis_age, 'diagnosis age', whole=True)
    if current is not None and current < 20:
        raise ValueError('current age must be at least 20')
    if diagnosed is not None and diagnosed < 0:
        raise ValueError('diagnosis age cannot be negative')
    if current is None or diagnosed is None:
        return None
    if diagnosed > current:
        raise ValueError('diagnosis age cannot exceed current age')
    duration = current - diagnosed
    return '0-4' if duration < 5 else '5-9' if duration < 10 else '10-19' if duration < 20 else '20+'


def bmi_to_category(bmi):
    bmi = number(bmi, 'BMI')
    if bmi is None:
        return None
    if bmi <= 0:
        raise ValueError('BMI must be positive')
    return 'underweight' if bmi < 18.5 else 'healthy' if bmi < 25 else 'overweight' if bmi < 30 else 'obese'


def bmi_from_measurements(height, weight, *, height_unit='cm', weight_unit='kg', pregnant=False):
    if pregnant:
        return None
    height = number(height, 'height')
    weight = number(weight, 'weight')
    if height is None or weight is None:
        return None
    hfactor = {'cm': 0.01, 'm': 1.0, 'in': 0.0254, 'ft': 0.3048}
    wfactor = {'kg': 1.0, 'lb': 0.45359237, 'lbs': 0.45359237}
    if height_unit not in hfactor or weight_unit not in wfactor:
        raise ValueError('Unsupported height or weight unit')
    if height <= 0 or weight <= 0:
        raise ValueError('height and weight must be positive')
    return weight * wfactor[weight_unit] / (height * hfactor[height_unit]) ** 2


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def render_codebook(report):
    lines = ['# CareCompass master codebook', '',
             f'Version: **{BOOK["codebook_version"]}**. Machine-readable source: [master_codebook.json](master_codebook.json).', '',
             'This document is generated from the JSON codebook. Edit the JSON and regenerate; do not maintain separate conflicting mappings.', '',
             '## Files and row alignment', '',
             'Each specialist folder contains the original `*_revised_panel.csv` and a new `*_coded_panel.csv`. Original bytes, row order, record IDs, and row counts are preserved.', '',
             'A coded CSV contains `source_record_id` followed by the numeric model columns listed below. All source/provenance metadata remains in the original and can be joined by the ID. **Drop `source_record_id` before clustering.**', '',
             '| Specialist | Original CSV | Coded CSV | Rows | Model columns |',
             '| --- | --- | --- | ---: | ---: |']
    for code, config in BOOK['specialists'].items():
        stats = report['specialists'][code]
        lines.append(f'| {config["name"]} | [{Path(config["original_csv"]).name}]({config["original_csv"]}) | [{Path(config["coded_csv"]).name}]({config["coded_csv"]}) | {stats["rows"]:,} | {len(model_columns(code))} |')
    lines += ['', '## General conventions', '',
              '- All binary fields: **No = 0; Yes = 1**. Existing `0.0`/`1.0` become integer `0`/`1`.',
             '- BMI uses one ordered column, `bmi_cat_code`: **underweight = 0, healthy = 1, overweight = 2, obese = 3**. Version 1.1.0 replaces the previous four BMI one-hot columns.',
              '- One-hot fields: the selected category column is **1** and all other columns for that field are **0**. All documented categories are retained.',
              '- Tooth loss uses one ordered column, `toothloss_code`: **none = 0, 1-5 = 1, 6+ but not all = 2, all = 3**. These are category codes, not tooth counts.',
              '- Dental recency and quarter-mile walking difficulty use cumulative step columns plus a separate special-response flag. Ordinary answers use 0/1 steps; special answers use 0.5 in every step and flag 1.',
              '- Missing/Not sure/refused answers: **empty CSV cells**, represented as Python `None`. Every column for a missing one-hot or ordered-step field, including its status flag, is blank.',
              '- `none`, `never`, and `does_not_do` are valid categories where listed; they are not missing-value labels.',
              '- Trim whitespace, normalize case and range dashes, then apply only documented aliases. Unexpected nonmissing values cause an error.',
              '- Another category / Prefer not to answer for sex remains missing. No male/female response is inferred.',
              '- No records are discarded, synthetic records added, values imputed, or clusters trained.',
              '- Relative-judgment records are retained without changes. Endocrinology has only three configured age bands.', '',
              '## Descriptive category mappings', '']
    for field, spec in BOOK['fields'].items():
        if spec['encoding'] == 'binary':
            continue
        lines += [f'### `{field}` — {spec["label"]}', '', spec['definition'], '']
        if spec['encoding'] == 'ordinal':
            middle_heading = 'Actual-value interval' if 'bands' in spec else 'Meaning'
            lines += [f'Output column: `{spec["output_column"]}`.', '',
                      f'| Original category | {middle_heading} | Code |', '| --- | --- | ---: |']
            for band in spec.get('bands', []):
                hi = band['upper_exclusive']
                interval = f'{band["lower_inclusive"]} or more' if hi is None else f'{band["lower_inclusive"]} to under {hi}'
                if field == 'bmi_cat':
                    interval = ('BMI <18.5' if band['value'] == 'underweight' else
                                f'BMI >= {band["lower_inclusive"]}' if hi is None else
                                f'{band["lower_inclusive"]} <= BMI <{hi}')
                lines.append(f'| `{band["value"]}` | {interval} | {spec["codes"][band["value"]]} |')
            if 'bands' not in spec:
                for value, code in spec['codes'].items():
                    lines.append(f'| `{value}` | {spec["category_labels"][value]} | {code} |')
            if field == 'age_band':
                lines += ['', '**Endocrinologist override:** `20-39 → 0`, `40-59 → 1`, `60-79 → 2`. No `80+` mapping is configured for this specialist.']
        elif spec['encoding'] == 'ordered_steps':
            step_names = [step['output_column'] for step in spec['step_columns']]
            special = spec['special_response']
            header = ['Original category', *[f'`{column}`' for column in step_names], f'`{special["output_column"]}`']
            lines += ['Output columns appear left to right in this exact order.', '',
                      '| ' + ' | '.join(header) + ' |', '| ' + ' | '.join(['---'] * len(header)) + ' |']
            for category in spec['ordered_categories']:
                values = [int(category['rank'] >= step['minimum_rank']) for step in spec['step_columns']]
                lines.append('| ' + ' | '.join([f'`{category["value"]}`', *map(str, values), '0']) + ' |')
            lines.append('| ' + ' | '.join([f'`{special["value"]}`', *[str(special['step_fill_value'])] * len(step_names), '1']) + ' |')
            lines += ['', 'Ordinary step meanings:', '']
            lines += ['- `' + step['output_column'] + '`: ' + step['meaning'] + '.' for step in spec['step_columns']]
            lines += ['', 'The 0.5 coordinates preserve a constant pairwise distance to every ordinary category; they are not imputed source measurements. The special-response flag identifies the recorded answer.']
        else:
            lines += ['| Original category | Meaning / boundary | Column set to 1 |', '| --- | --- | --- |']
            for cat in spec['categories']:
                lines.append(f'| `{cat["value"]}` | {cat["label"]} | `{cat["output_column"]}` |')
        if spec['rules']:
            lines += [''] + ['- ' + rule for rule in spec['rules']]
        if spec.get('aliases'):
            lines += ['', 'Accepted additional labels:', '', '| Answer label | Canonical category |', '| --- | --- |']
            for alias, canonical in spec['aliases'].items():
                lines.append(f'| `{alias}` | `{canonical}` |')
        lines += ['']
    lines += ['## Binary measurements', '',
              'Every column below uses **0 = No / condition absent** and **1 = Yes / condition present**, under its stated definition. These are response codes, not a common health-risk direction.', '',
              '| Field / output column | Meaning of Yes = 1 |', '| --- | --- |']
    for field, spec in BOOK['fields'].items():
        if spec['encoding'] == 'binary':
            lines.append(f'| `{field}` | {spec["definition"]} |')
    lines += ['']
    for field, spec in BOOK['fields'].items():
        if spec['encoding'] != 'binary' or not spec['rules']:
            continue
        lines += [f'### `{field}` input rules', ''] + ['- ' + r for r in spec['rules']] + ['']
        if spec.get('aliases'):
            lines += ['| Descriptive answer | Encoded value |', '| --- | ---: |']
            for alias, target in spec['aliases'].items():
                lines.append(f'| {alias} | {BOOK["binary_input_codes"][target]} |')
            lines += ['']
    lines += ['## Exact model column order', '',
              'Always select columns in this order when fitting or predicting. The same field has the same mapping wherever it appears.', '']
    for code, config in BOOK['specialists'].items():
        lines += [f'### {config["name"]} (`{code}`)', '',
                  'Original inputs: ' + ', '.join(f'`{f}`' for f in config['input_fields']) + '.', '',
                  '```text', ','.join(model_columns(code)), '```', '']
    lines += ['## Using actual user inputs', '',
              '1. Confirm age 20+ and diagnosed diabetes, excluding prediabetes and pregnancy-only diabetes. These eligibility facts are not added to the clustering matrix.',
              '2. Use exact current age and diagnosis age to derive bands. Calculate BMI using converted units; retain the original precision until category assignment.',
              '3. Convert the form answers to the canonical categories and binary definitions above. Preserve unknown answers as missing.',
              '4. Call `encode_record(specialist, answers)`, then select `model_columns(specialist)` in order.',
              '5. Apply the saved training preprocessing before predicting. This coding stage does not decide a future model\'s missing-input fallback.', '',
              '```python',
              'from prepare_coded_data import age_to_band, bmi_from_measurements, bmi_to_category, duration_to_band, encode_record, model_columns',
              '',
              'user_bmi = bmi_from_measurements(height=175, weight=84)  # cm and kg: BMI approximately 27.43',
              'answers = {"age_band": age_to_band(53), "sex": "Female",',
              '           "bmi_cat": bmi_to_category(user_bmi),  # overweight -> bmi_cat_code = 2',
              '           "duration_band": duration_to_band(53, 39), "insulin": "No"}',
              'encoded = encode_record("ENDO", answers)',
              'vector = [encoded[column] for column in model_columns("ENDO")]',
              '# [1, 0, 1, 2, 2, 0] in the documented column order',
              '```', '',
              'Ordered codes and step coordinates preserve category order; equal contributions per category step are a modeling assumption, not exact physical differences or clinical risk scores.', '',
              '## Later training preparation', '']
    lines += ['- ' + text for text in BOOK['training_notes']] + ['',
              '## Excluded metadata', '',
              ', '.join(f'`{v}`' for v in BOOK['provenance_columns']) + ' are provenance, not clustering inputs. Only the ID is copied into the coded CSV for traceability.', '',
              '## Reproduction and verification', '',
              'Requires Python 3.11+ and only its standard library.', '',
              '```bash', 'python prepare_coded_data.py',
              'python prepare_coded_data.py --check', 'python -m unittest discover -s tests -v', '```', '',
              '`raw_file_manifest.json` records original hashes and counts from the source commit. `validation_report.json` records row preservation, coded hashes, metadata distributions, special-response counts, and exact model columns.', '',
              '## Definition sources', '']
    lines += ['- ' + value for value in BOOK['definition_sources']]
    return '\n'.join(lines) + '\n'


def generate(root=ROOT, *, check=False):
    root = Path(root)
    manifest = json.loads((root / 'raw_file_manifest.json').read_text(encoding='utf-8'))
    report = {'codebook_version': BOOK['codebook_version'], 'source_commit': manifest['source_commit'],
              'original_content_preserved': True, 'all_rows_preserved': True,
              'imputation_applied': False, 'specialists': {}}
    for code, config in BOOK['specialists'].items():
        raw = root / config['original_csv']
        target = root / config['coded_csv']
        expected = manifest['files'][config['original_csv']]
        original_digest = sha256(raw)
        if original_digest != expected['sha256'] or raw.stat().st_size != expected['bytes']:
            raise ValueError(f'Original file differs from recorded baseline: {raw}')
        columns = model_columns(code)
        identifiers, counts, grades, special_counts = set(), Counter(), Counter(), Counter()
        rows = 0
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                             dir=target.parent, prefix='.coded-', delete=False) as output:
                temporary = Path(output.name)
                writer = csv.DictWriter(output, fieldnames=['source_record_id', *columns], lineterminator='\n')
                writer.writeheader()
                with raw.open(encoding='utf-8-sig', newline='') as source:
                    reader = csv.DictReader(source)
                    expected_header = ['source_record_id','source','source_year','source_subset_row_index',
                                       *config['input_fields'],'comparability_grade','comparability_note']
                    if reader.fieldnames != expected_header:
                        raise ValueError(f'Unexpected original columns in {raw.name}: {reader.fieldnames}')
                    for row in reader:
                        rows += 1
                        identifier = row['source_record_id']
                        if None in row or not identifier or identifier in identifiers:
                            raise ValueError(f'Malformed row or duplicate/blank ID in {raw.name}, row {rows}')
                        identifiers.add(identifier)
                        encoded = encode_record(code, row)
                        for field in config['input_fields']:
                            counts[field] += int(normalize(row[field]) is None)
                            spec = BOOK['fields'][field]
                            if spec['encoding'] == 'ordered_steps':
                                special_counts[field] += int(row[field] == spec['special_response']['value'])
                        if any(value is None for value in encoded.values()):
                            raise ValueError(f'Unexpected missing input in supplied complete panel {raw.name}, row {rows}')
                        grades[row['comparability_grade']] += 1
                        writer.writerow({'source_record_id': identifier, **encoded})
            if rows != expected['rows'] or sha256(raw) != original_digest:
                raise ValueError(f'Row count changed or original modified while coding: {raw.name}')
            coded_digest = sha256(temporary)
            if check:
                if not target.is_file() or sha256(target) != coded_digest:
                    raise ValueError(f'Coded output missing or differs from codebook: {target}')
            else:
                temporary.replace(target)
            report['specialists'][code] = {
                'name': config['name'], 'original_csv': config['original_csv'], 'coded_csv': config['coded_csv'],
                'rows': rows, 'unique_record_ids': len(identifiers), 'model_columns': columns,
                'original_sha256': original_digest, 'coded_sha256': coded_digest,
                'missing_original_inputs': dict(counts), 'comparability_counts_retained': dict(sorted(grades.items()))}
            if special_counts:
                report['specialists'][code]['special_response_counts_retained'] = dict(special_counts)
            print(f'{code}: {rows:,} rows; {len(columns)} coded inputs; original hash verified')
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    report['total_panel_rows'] = sum(s['rows'] for s in report['specialists'].values())
    artifacts = {'validation_report.json': json.dumps(report, indent=2) + '\n',
                 'MASTER_CODEBOOK.md': render_codebook(report)}
    for name, content in artifacts.items():
        path = root / name
        if check:
            if not path.is_file() or path.read_text(encoding='utf-8') != content:
                raise ValueError(f'Generated artifact differs from codebook: {name}')
        else:
            path.write_text(content, encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify all existing generated outputs without replacing them.')
    args = parser.parse_args()
    generate(check=args.check)


if __name__ == '__main__':
    main()
