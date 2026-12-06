"""Conservative, offline normalization of the existing Wikidata export."""
import csv
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / 'datasets/raw/nepal_tourist_attractions_wikidata_raw.csv.csv'
OUTPUT = ROOT / 'datasets/processed/wikidata'
REQUIRED = {'place', 'placeName', 'categoryName', 'coordinates', 'website'}
NUMBER = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'
POINT = re.compile(rf'POINT\s*\(\s*({NUMBER})\s+({NUMBER})\s*\)', re.I)
CATEGORIES = {'mountain', 'lake', 'temple', 'national park', 'museum'}
FIELDS = ['wikidata_id', 'source_url', 'name', 'names_json', 'categories_json',
          'latitude', 'longitude', 'coordinate_variants_json', 'websites_json',
          'source_rows_json', 'source_record_count', 'status', 'review_reasons',
          'verification_status', 'country_verification_status', 'itinerary_ready']


def text(value):
    return ' '.join(unicodedata.normalize('NFC', value or '').split())


def parse_point(value):
    """WKT is longitude first; return (latitude, longitude), or None."""
    match = POINT.fullmatch(text(value))
    if not match:
        return None
    lon, lat = map(float, match.groups())
    if not all(map(math.isfinite, (lon, lat))) or abs(lon) > 180 or abs(lat) > 90:
        return None
    return lat, lon


def valid_url(value):
    try:
        parsed = urlsplit(value)
        return parsed.scheme in ('http', 'https') and bool(parsed.hostname) and not any(c.isspace() for c in value)
    except ValueError:
        return False


def clean(records):
    groups = defaultdict(list)
    for number, row in enumerate(records, 2):
        match = re.fullmatch(r'https?://(?:www\.)?wikidata\.org/entity/(Q[1-9]\d*)', text(row['place']))
        key = match.group(1) if match else f'invalid_source_row_{number}'
        groups[key].append((number, row))
    output = []
    for qid, entries in sorted(groups.items()):
        reasons = set()
        if not qid.startswith('Q'):
            reasons.add('invalid_entity_url')
        names = sorted({text(r['placeName']) for _, r in entries if text(r['placeName'])})
        categories = sorted({text(r['categoryName']).lower() for _, r in entries if text(r['categoryName'])})
        if any(not text(r['placeName']) for _, r in entries):
            reasons.add('missing_name')
        if len(names) > 1:
            reasons.add('conflicting_names')
        if not categories or set(categories) - CATEGORIES:
            reasons.add('category_requires_review')
        coordinates = set()
        for _, row in entries:
            point = parse_point(row['coordinates'])
            if point is None:
                reasons.add('invalid_or_missing_coordinates')
            else:
                coordinates.add(point)
                if not (26 <= point[0] <= 31 and 80 <= point[1] <= 89):
                    reasons.add('outside_broad_nepal_bounds')
        if len(coordinates) > 1:
            reasons.add('conflicting_coordinates')
        websites = sorted({text(r['website']) for _, r in entries if text(r['website'])})
        if any(not valid_url(url) for url in websites):
            reasons.add('invalid_website_url')
        status = 'review_required' if reasons else 'candidate'
        if qid == 'Q2642068':
            status = 'excluded'
            reasons.add('temple_collection_not_single_nepal_attraction')
        # Never select or average a conflicting coordinate. Preserve all variants.
        point = next(iter(coordinates)) if len(coordinates) == 1 and 'invalid_or_missing_coordinates' not in reasons else ('', '')
        output.append(dict(zip(FIELDS, [qid,
            f'https://www.wikidata.org/wiki/{qid}' if qid.startswith('Q') else '',
            names[0] if len(names) == 1 else '', json.dumps(names, ensure_ascii=False),
            json.dumps(categories), point[0], point[1],
            json.dumps([{'latitude': lat, 'longitude': lon} for lat, lon in sorted(coordinates)]),
            json.dumps(websites), json.dumps([n for n, _ in entries]), len(entries),
            status, ';'.join(sorted(reasons)), 'unverified', 'pending', False])))
    # Distinct entities sharing a name may be real namesakes: flag, never merge.
    name_counts = Counter(r['name'].casefold() for r in output if r['name'])
    for row in output:
        if row['name'] and name_counts[row['name'].casefold()] > 1:
            row['review_reasons'] = ';'.join(filter(None, [row['review_reasons'], 'name_shared_by_distinct_entities']))
            if row['status'] == 'candidate':
                row['status'] = 'review_required'
    return output


def run(input_path=INPUT, output_dir=OUTPUT):
    original = input_path.read_bytes()
    with input_path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if not REQUIRED.issubset(reader.fieldnames or []):
            raise ValueError('Missing required Wikidata export columns')
        records = list(reader)
    rows = clean(records)
    report = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'source_file': input_path.name, 'raw_sha256': hashlib.sha256(original).hexdigest(),
        'raw_rows': len(records), 'normalized_entities': len(rows),
        'rows_consolidated': len(records) - len(rows),
        'status_counts': dict(Counter(r['status'] for r in rows)),
        'issue_counts': dict(Counter(reason for r in rows for reason in r['review_reasons'].split(';') if reason)),
        'license': 'CC0 for Wikidata structured data',
        'license_source': 'https://www.wikidata.org/wiki/Wikidata:Licensing',
        'evidence_checked_date': '2026-12-05',
        'exclusion_evidence': {'Q2642068': 'https://www.wikidata.org/w/index.php?title=Q2642068&oldid=2311382014'},
        'limitations': ['No complete country or boundary validation; bounding-box checks are only screening.',
                       'Bulk Wikidata API access failed DNS resolution in the execution environment.',
                       'No collection timestamp or original SPARQL query supplied.',
                       'No opening hours, visit duration, entry fees or accessibility verification.',
                       'CC0 applies to structured data, not content on linked external websites.'],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, subset in [('attractions_all', rows)] + [
        (f'attractions_{status}', [r for r in rows if r['status'] == status])
        for status in ('candidate', 'review_required', 'excluded')]:
        with (output_dir / f'{filename}.csv').open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(subset)
    # Retain exact input values and record numbers for all consolidated entities.
    (output_dir / 'source_records.json').write_text(json.dumps(
        [{'source_row': i, **r} for i, r in enumerate(records, 2)],
        ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (output_dir / 'validation_report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if input_path.read_bytes() != original:
        raise RuntimeError('Raw input changed during preprocessing')
    return report


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
