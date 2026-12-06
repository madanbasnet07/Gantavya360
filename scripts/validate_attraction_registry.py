"""Validate manually reviewed evidence and export the initial attraction register."""
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / 'datasets/curated/attractions_registry.json'
CSV_FIELDS = ['attraction_id', 'name', 'planning_region', 'category',
              'identity_region_status', 'checked_on', 'source_urls',
              'latitude', 'longitude', 'coordinate_status', 'opening_hours_status',
              'entry_fees_status', 'visit_duration_status', 'access_rules_status',
              'itinerary_ready', 'visit_group_id', 'review_notes']


def validate(data):
    sources = data['sources']
    rows = data['attractions']
    source_ids = [s['source_id'] for s in sources]
    ids = [r['attraction_id'] for r in rows]
    if len(ids) != len(set(ids)) or len(source_ids) != len(set(source_ids)):
        raise ValueError('Duplicate attraction or source identifiers')
    names = [(r['planning_region'], r['name'].strip().casefold()) for r in rows]
    if len(names) != len(set(names)):
        raise ValueError('Duplicate names within a planning region')
    for source in sources:
        url = urlsplit(source['url'])
        if url.scheme != 'https' or not url.hostname or not source['publisher']:
            raise ValueError('Missing valid source URL or publisher')
        date.fromisoformat(source['checked_on'])
    for row in rows:
        if not row['name'].strip() or row['planning_region'] not in {'Kathmandu Valley', 'Pokhara'}:
            raise ValueError('Missing name or unsupported planning region')
        date.fromisoformat(row['checked_on'])
        if row['identity_region_status'] != 'verified_from_primary_source':
            raise ValueError('Initial curated registry requires explicit identity/region review')
        covered = set()
        for evidence in row['evidence']:
            if evidence['source_id'] not in source_ids or not evidence['note'].strip():
                raise ValueError('Unknown or undocumented evidence source')
            covered.update(evidence['verified_fields'])
        if not {'name', 'planning_region'} <= covered:
            raise ValueError('Identity and region must each have evidence')
        if not set(row['follow_up_source_ids']) <= set(source_ids):
            raise ValueError('Unknown follow-up source')
        if not set(row['related_attraction_ids']) <= set(ids):
            raise ValueError('Unknown related attraction')
        lat, lon = row['latitude'], row['longitude']
        if (lat is None) != (lon is None):
            raise ValueError('Coordinate pair incomplete')
        if lat is not None:
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (lat, lon)):
                raise ValueError('Non-numeric coordinates')
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError('Invalid coordinates')
        if not isinstance(row['itinerary_ready'], bool):
            raise ValueError('itinerary_ready must be boolean')
        requirements = [('opening_hours', 'opening_hours_status'), ('entry_fees', 'entry_fees_status'),
                        ('visit_duration_minutes', 'visit_duration_status'), ('access_rules', 'access_rules_status')]
        complete = lat is not None and row['coordinate_status'] == 'verified_entrance'
        for field, status in requirements:
            if row[status] == 'verified' and row[field] is None:
                raise ValueError(f'{field} marked verified but missing')
            complete = complete and row[field] is not None and row[status] == 'verified'
        if row['itinerary_ready'] and not complete:
            raise ValueError('Cannot mark an incomplete attraction itinerary-ready')
    return {'attraction_count': len(rows),
            'by_region': dict(Counter(r['planning_region'] for r in rows)),
            'source_count': len(sources),
            'itinerary_ready_count': sum(r['itinerary_ready'] for r in rows),
            'hours_conflict_count': sum(r['opening_hours_status'] == 'conflicting_sources' for r in rows)}


def run(path=REGISTRY):
    raw = path.read_bytes()
    data = json.loads(raw.decode('utf-8'))
    report = validate(data)
    if report['attraction_count'] < 30 or any(report['by_region'].get(r, 0) < 15 for r in ('Kathmandu Valley', 'Pokhara')):
        raise ValueError('Step 49 requires at least 15 entries per initial region')
    source_urls = {s['source_id']: s['url'] for s in data['sources']}
    with path.with_suffix('.csv').open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in data['attractions']:
            out = {field: row.get(field) for field in CSV_FIELDS}
            out['source_urls'] = ' | '.join(source_urls[e['source_id']] for e in row['evidence'])
            out['review_notes'] = ' | '.join(row['review_notes'])
            writer.writerow(out)
    report['registry_sha256'] = hashlib.sha256(raw).hexdigest()
    destination = ROOT / 'datasets/processed/curation'
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'attractions_validation_report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return report


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
