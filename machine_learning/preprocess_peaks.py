"""Prepare informational peak records; source flags are not current permits."""
import csv
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / 'datasets/raw/nepal_himalayan_peaks_raw.csv'
OUTPUT = ROOT / 'datasets/processed/peaks'
HOSTS = {1: 'Nepal only', 2: 'China only', 3: 'India only',
         4: 'Nepal & China', 5: 'Nepal & India', 6: 'Nepal, China & India'}
REQUIRED = {'PEAKID', 'PKNAME', 'PKNAME2', 'LOCATION', 'HEIGHTM', 'HEIGHTF',
            'HIMAL', 'HIMAL_FACTOR', 'REGION', 'REGION_FACTOR', 'PHOST',
            'PHOST_FACTOR', 'PSTATUS', 'PSTATUS_FACTOR', 'OPEN', 'UNLISTED',
            'TREKKING', 'TREKYEAR', 'RESTRICT', 'PYEAR'}
FIELDS = ['peak_id', 'name', 'alternate_names_raw', 'location', 'height_m',
          'height_ft', 'height_conversion_difference_ft', 'himal_code', 'himal_name',
          'mountain_region_code', 'mountain_region_name', 'host_code', 'host_label',
          'nepal_scope', 'source_open', 'source_unlisted', 'source_trekking',
          'source_trekking_year', 'source_first_ascent_year', 'source_climbing_status',
          'source_restrictions', 'status', 'review_reasons', 'verification_status',
          'current_access_status', 'latitude', 'longitude', 'itinerary_ready',
          'source_row', 'raw_record_json']


def tidy(value):
    result = ' '.join(unicodedata.normalize('NFC', value or '').split())
    return '' if result.casefold() in {'na', 'n/a', 'nan', 'null'} else result


def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def integer(value):
    result = number(value)
    return int(result) if result is not None and result.is_integer() else None


def boolean(value):
    return {'true': True, 'false': False}.get(tidy(value).lower())


def clean(records, current_year=None):
    current_year = current_year or datetime.now(timezone.utc).year
    ids = [tidy(r['PEAKID']).upper() for r in records]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate normalized PEAKID; resolve before export')
    # A code carrying multiple labels is not silently reconciled.
    code_labels = {field: defaultdict(set) for field in ('HIMAL', 'REGION')}
    for r in records:
        for field in code_labels:
            code_labels[field][integer(r[field])].add(tidy(r[field + '_FACTOR']))
    names = Counter(tidy(r['PKNAME']).casefold() for r in records)
    output = []
    for row_number, (sid, r) in enumerate(zip(ids, records), 2):
        issues = []
        if not re.fullmatch(r'[A-Z0-9]{4}', sid):
            issues.append('invalid_peak_id')
        name = tidy(r['PKNAME'])
        if not name:
            issues.append('missing_name')
        elif names[name.casefold()] > 1:
            issues.append('name_shared_by_distinct_ids')
        if not tidy(r['LOCATION']):
            issues.append('missing_location')
        heights = []
        for field in ('HEIGHTM', 'HEIGHTF'):
            value = number(r[field])
            if value is None or value <= 0:
                issues.append(f'invalid_{field.lower()}')
                value = None
            heights.append(value)
        hm, hf = heights
        difference = abs(hf - hm / 0.3048) if hm is not None and hf is not None else None
        if difference is not None and difference > 5:
            issues.append('height_units_disagree_over_5ft')
        if hm is not None and not 1000 <= hm <= 9000:
            issues.append('height_requires_review')
        host = integer(r['PHOST'])
        host_valid = host in HOSTS and tidy(r['PHOST_FACTOR']) == HOSTS[host]
        if not host_valid:
            issues.append('unknown_or_inconsistent_host')
        scope = ('nepal_only' if host == 1 else 'shared_border' if host in (4, 5, 6)
                 else 'outside_nepal') if host_valid else 'unknown'
        flags = [boolean(r[f]) for f in ('OPEN', 'UNLISTED', 'TREKKING')]
        for field, value in zip(('OPEN', 'UNLISTED', 'TREKKING'), flags):
            if value is None:
                issues.append(f'invalid_{field.lower()}_flag')
        years = []
        for field in ('TREKYEAR', 'PYEAR'):
            value = integer(r[field])
            if tidy(r[field]) and (value is None or not 1800 <= value <= current_year):
                issues.append(f'invalid_{field.lower()}')
                value = None
            years.append(value)
        if flags[2] is True and years[0] is None:
            issues.append('trekking_flag_without_valid_year')
        if flags[2] is False and tidy(r['TREKYEAR']):
            issues.append('historical_trekking_year_with_false_flag')
        for field in ('HIMAL', 'REGION'):
            code = integer(r[field])
            if code is None or code < 0 or not tidy(r[field + '_FACTOR']) or len(code_labels[field][code]) != 1:
                issues.append(f'inconsistent_{field.lower()}_code_label')
        status_code = integer(r['PSTATUS'])
        if tidy(r['PSTATUS_FACTOR']) != {1: 'Unclimbed', 2: 'Climbed'}.get(status_code):
            issues.append('unknown_or_inconsistent_climbing_status')
        status = 'excluded' if scope == 'outside_nepal' else 'review_required' if issues else 'candidate'
        if scope == 'outside_nepal':
            issues.append('source_host_excludes_nepal')
        values = [sid, name, tidy(r['PKNAME2']), tidy(r['LOCATION']), hm, hf,
                  round(difference, 6) if difference is not None else None,
                  integer(r['HIMAL']), tidy(r['HIMAL_FACTOR']), integer(r['REGION']),
                  tidy(r['REGION_FACTOR']), host, tidy(r['PHOST_FACTOR']), scope,
                  *flags, *years, tidy(r['PSTATUS_FACTOR']), tidy(r['RESTRICT']),
                  status, ';'.join(issues), 'unverified', 'not_verified', '', '', False,
                  row_number, json.dumps(r, ensure_ascii=False, sort_keys=True)]
        output.append(dict(zip(FIELDS, [v if v is not None else '' for v in values])))
    return sorted(output, key=lambda r: r['peak_id'])


def run(input_path=INPUT, output_dir=OUTPUT):
    raw = input_path.read_bytes()
    with input_path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if not REQUIRED.issubset(reader.fieldnames or []):
            raise ValueError('Missing required peak columns')
        records = list(reader)
    rows = clean(records)
    report = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'source_file': input_path.name, 'raw_sha256': hashlib.sha256(raw).hexdigest(),
        'input_count': len(records), 'output_count': len(rows),
        'status_counts': dict(Counter(r['status'] for r in rows)),
        'scope_counts': dict(Counter(r['nepal_scope'] for r in rows)),
        'issue_counts': dict(Counter(issue for r in rows for issue in r['review_reasons'].split(';') if issue)),
        'schema_reference': 'https://www.himalayandatabase.org/downloads/Himalayan%20Database%20Guide.pdf',
        'schema_reference_checked_date': '2026-12-05',
        'source_provenance': 'Schema matches Himalayan Database; download origin and snapshot version unconfirmed',
        'reuse_status': 'Owner reports reuse permission for needed official data; applicability to this export unconfirmed',
        'limitations': ['No latitude/longitude supplied; no map locations invented.',
                       'Mountain REGION is not an administrative province.',
                       'OPEN, TREKKING and restrictions are source snapshot fields, not current permits or safety advice.',
                       'Memo fields are preserved as raw values, not interpreted as prose.',
                       'Partial ascent dates are retained raw, not converted to invented complete dates.'],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    exports = [('peaks_all', rows)] + [(f'peaks_{s}', [r for r in rows if r['status'] == s])
                                    for s in ('candidate', 'review_required', 'excluded')]
    for name, subset in exports:
        with (output_dir / f'{name}.csv').open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(subset)
    (output_dir / 'validation_report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if input_path.read_bytes() != raw:
        raise RuntimeError('Raw input changed during preprocessing')
    return report


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
