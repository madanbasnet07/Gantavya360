"""Normalize administrative source data without claiming official row verification."""
import csv
import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_URL = 'https://www.mofaga.gov.np/download-notice-file/Notices-20240714205810778.pdf#page=10'
EXPECTED = {'NP01': 137, 'NP02': 136, 'NP03': 119, 'NP04': 85,
            'NP05': 109, 'NP06': 79, 'NP07': 88}
FIELDS = ['source_id', 'name_en', 'name_local', 'name_en_raw', 'parent_id',
          'province_id', 'district_id', 'source_type_code', 'latitude', 'longitude',
          'latitude_raw', 'longitude_raw', 'source_file', 'source_url',
          'verification_status', 'review_reasons']


def coordinate(value, limit):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return ''
    return number if math.isfinite(number) and abs(number) <= limit else ''


def normalize(groups):
    """Reject ambiguous hierarchies; preserve questionable attributes for review."""
    indexes = {}
    for kind, records in groups.items():
        ids = [r['id'] for r in records]
        if len(ids) != len(set(ids)):
            raise ValueError(f'Duplicate source IDs in {kind}')
        indexes[kind] = {r['id']: r for r in records}
    outputs = {}
    for level, kind in enumerate(('province', 'district', 'local_unit'), 1):
        rows = []
        for record in groups[kind]:
            sid = record['id']
            if not re.fullmatch({1: r'NP\d{2}', 2: r'NP\d{4}', 3: r'NP\d{7}'}[level], sid):
                raise ValueError(f'Invalid source ID: {sid}')
            if record.get('level') != level or record.get('code', {}).get('id') != sid:
                raise ValueError(f'Inconsistent level/code: {sid}')
            parent = (record.get('parent') or {}).get('id', '')
            province = sid if level == 1 else parent if level == 2 else ''
            district = sid if level == 2 else parent if level == 3 else ''
            if level > 1:
                parent_kind = 'province' if level == 2 else 'district'
                if parent not in indexes[parent_kind] or not sid.startswith(parent):
                    raise ValueError(f'Invalid parent: {sid} -> {parent}')
                if level == 3:
                    province = indexes['district'][parent]['parent']['id']
            elif parent:
                raise ValueError(f'Unexpected province parent: {sid}')
            expected_ancestors = [] if level == 1 else [province] if level == 2 else [province, district]
            if [a['id'] for a in record.get('ancestors', [])] != expected_ancestors:
                raise ValueError(f'Inconsistent ancestors: {sid}')
            geo = record.get('geo') or {}
            lat_raw, lon_raw = geo.get('lat'), geo.get('lon')
            lat, lon = coordinate(lat_raw, 90), coordinate(lon_raw, 180)
            reasons = []
            if lat == '' or lon == '':
                reasons.append('missing_or_invalid_coordinates')
            elif not (26 <= lat <= 31 and 80 <= lon <= 89):
                reasons.append('outside_broad_nepal_bounds')
            name = record.get('name') or {}
            raw_name = name.get('en', '')
            cleaned_name = ' '.join(raw_name.split())
            if level == 1 and cleaned_name == 'Sudur Paschim':
                cleaned_name = 'Sudurpashchim'
            if not cleaned_name or not name.get('local'):
                reasons.append('missing_name')
            source = record.get('source') or {}
            if not source.get('url'):
                reasons.append('missing_row_source_url')
            type_code = sid[6] if level == 3 else ''
            if level == 3 and type_code not in '1234':
                reasons.append('nonstandard_source_type_requires_review')
            rows.append(dict(zip(FIELDS, [sid, cleaned_name, name.get('local', ''),
                raw_name, parent, province, district, type_code, lat, lon,
                lat_raw, lon_raw, f'all-{kind}.json', source.get('url', ''),
                'unverified', ';'.join(reasons)])))
        outputs[kind] = sorted(rows, key=lambda r: r['source_id'])
    return outputs


def run(raw_dir=ROOT / 'datasets/raw', output_dir=ROOT / 'datasets/processed/administrative'):
    groups, hashes = {}, {}
    for kind in ('province', 'district', 'local_unit'):
        path = raw_dir / f'all-{kind}.json'
        content = path.read_bytes()
        hashes[path.name] = hashlib.sha256(content).hexdigest()
        groups[kind] = json.loads(content.decode('utf-8-sig'))
    tables = normalize(groups)
    candidates = [r for r in tables['local_unit'] if r['source_type_code'] in '1234']
    review = [r for r in tables['local_unit'] if r['source_type_code'] not in '1234']
    counts = dict(sorted(Counter(r['province_id'] for r in candidates).items()))
    report = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'raw_sha256': hashes,
        'raw_counts': {k: len(v) for k, v in groups.items()},
        'candidate_count': len(candidates), 'review_count': len(review),
        'candidate_counts_by_province': counts,
        'reference_counts_by_province': EXPECTED,
        'aggregate_counts_match_reference': counts == EXPECTED,
        'candidate_counts_by_source_type': dict(Counter(r['source_type_code'] for r in candidates)),
        'reference_url': REFERENCE_URL, 'reference_checked_date': '2026-12-05',
        'reference_access': 'Official PDF indexed table; direct PDF retrieval unavailable during audit',
        'row_verification_status': 'pending', 'license_status': 'unconfirmed',
        'source_type_interpretation': 'Provisional code-based partition; not an official type crosswalk',
        'limitations': ['Matching counts do not verify individual identities or coordinates.',
                       'NP identifiers are source IDs, not certified official government codes.',
                       '22 source type-5 entries require individual classification; none deleted.'],
        'issue_counts': dict(Counter(reason for rows in tables.values() for row in rows
                                     for reason in row['review_reasons'].split(';') if reason)),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    exports = {'provinces': tables['province'], 'districts': tables['district'],
               'local_units_all': tables['local_unit'], 'local_units_candidates': candidates,
               'local_units_review': review}
    for name, rows in exports.items():
        with (output_dir / f'{name}.csv').open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    (output_dir / 'validation_report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


if __name__ == '__main__':
    result = run()
    print(json.dumps(result, indent=2))
