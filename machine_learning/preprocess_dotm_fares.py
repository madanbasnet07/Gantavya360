"""Normalize the saved DoTM passenger fare table without altering raw data."""
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'datasets/raw'
OUTPUT = ROOT / 'datasets/processed/transport'
INPUT_NAME = 'nepal_passenger_bus_fares_dotm_raw.csv'
METADATA_NAME = 'dotm_passenger_bus_metadata.json'
FARES = {'Prev. Fare': 'previous_fare_npr', 'Normal Fare': 'normal_fare_npr',
         'Deluxe': 'deluxe_fare_npr', 'Super Deluxe': 'super_deluxe_fare_npr'}
REQUIRED = {'ID', 'Origin', 'Destination', 'Route Details', 'Distance', *FARES}
AMOUNT = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?'


def tidy(value):
    return ' '.join(unicodedata.normalize('NFC', value or '').split())


def parse_amount(value, unit):
    pattern = rf'(?:Rs\.|NPR)\s*({AMOUNT})' if unit == 'NPR' else rf'({AMOUNT})\s*km'
    match = re.fullmatch(pattern, tidy(value), re.I)
    if not match:
        return None
    result = Decimal(match[1].replace(',', ''))
    return result if result > 0 else None


def clean(records, metadata):
    if metadata.get('currency') != 'NPR' or metadata.get('category') != 'Passenger Bus':
        raise ValueError('Expected NPR Passenger Bus provenance before interpreting Rs. amounts')
    ids = [tidy(r['ID']) for r in records]
    if any(not re.fullmatch(r'[1-9]\d*', sid) for sid in ids):
        raise ValueError('Route IDs must be positive integers')
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate route IDs; resolve before export')
    route_counts = Counter((tidy(r['Origin']).casefold(), tidy(r['Destination']).casefold(),
                            tidy(r['Route Details']).casefold()) for r in records)
    pair_counts = Counter((tidy(r['Origin']).casefold(), tidy(r['Destination']).casefold()) for r in records)
    rows = []
    for number, r in enumerate(records, 2):
        origin, destination, route = (tidy(r[c]) for c in ('Origin', 'Destination', 'Route Details'))
        issues = []
        for name, value in [('origin', origin), ('destination', destination), ('route_details', route)]:
            if not value:
                issues.append('missing_' + name)
        key = (origin.casefold(), destination.casefold(), route.casefold())
        if route_counts[key] > 1:
            issues.append('duplicate_route_description')
        if origin and origin.casefold() == destination.casefold():
            issues.append('same_origin_and_destination')
        distance = parse_amount(r['Distance'], 'km')
        if distance is None:
            issues.append('invalid_distance')
        fares = {field: parse_amount(r[column], 'NPR') for column, field in FARES.items()}
        for field, value in fares.items():
            if value is None:
                issues.append('invalid_' + field)
        normal, deluxe, super_deluxe = (fares[k] for k in ('normal_fare_npr', 'deluxe_fare_npr', 'super_deluxe_fare_npr'))
        if normal is not None and deluxe is not None and deluxe < normal:
            issues.append('deluxe_below_normal')
        if deluxe is not None and super_deluxe is not None and super_deluxe < deluxe:
            issues.append('super_deluxe_below_deluxe')
        row = {'route_id': int(r['ID']), 'origin': origin, 'destination': destination,
               'origin_key': origin.casefold(), 'destination_key': destination.casefold(),
               'route_details': route, 'distance_km': distance if distance is not None else '',
               **{k: v if v is not None else '' for k, v in fares.items()},
               'currency': 'NPR', 'endpoint_pair_record_count': pair_counts[key[:2]],
               'publisher': metadata.get('publisher', ''), 'source_url': metadata.get('source_url', ''),
               'collected_at': metadata.get('collected_at', ''),
               'fare_effective_date': metadata.get('fare_effective_date') or '',
               'fare_basis': 'not_independently_verified',
               'current_fare_verified': False, 'reverse_route_assumed': False,
               'travel_time_minutes': '', 'budget_ready': False,
               'status': 'review_required' if issues else 'candidate',
               'review_reasons': ';'.join(issues), 'verification_status': 'unverified',
               'source_row': number, 'raw_record_json': json.dumps(r, ensure_ascii=False, sort_keys=True)}
        rows.append(row)
    return sorted(rows, key=lambda r: r['route_id'])


def run(raw_dir=RAW, output_dir=OUTPUT):
    paths = [raw_dir / INPUT_NAME, raw_dir / METADATA_NAME]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    metadata = json.loads(paths[1].read_text(encoding='utf-8-sig'))
    with paths[0].open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if not REQUIRED.issubset(reader.fieldnames or []):
            raise ValueError('Missing required DoTM table columns')
        records = list(reader)
    if not records:
        raise ValueError('Empty fare table')
    if metadata.get('filename') != INPUT_NAME or metadata.get('total_records') != len(records):
        raise ValueError('Provenance filename or count does not match raw CSV')
    rows = clean(records, metadata)
    pairs = Counter((r['origin_key'], r['destination_key']) for r in rows)
    report = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(), 'raw_sha256': hashes,
        'input_count': len(records), 'output_count': len(rows),
        'unique_origins': len({r['origin_key'] for r in rows}),
        'unique_destinations': len({r['destination_key'] for r in rows}),
        'status_counts': dict(Counter(r['status'] for r in rows)),
        'issue_counts': dict(Counter(i for r in rows for i in r['review_reasons'].split(';') if i)),
        'repeated_endpoint_pairs': [{'origin_key': a, 'destination_key': b, 'records': count}
                                    for (a, b), count in sorted(pairs.items()) if count > 1],
        'source_metadata': metadata,
        'reuse_status': 'Permission reported by project owner; independent licence evidence not supplied',
        'source_check_date': '2026-12-05', 'source_check_result': 'Web retrieval failed; effective date remains unconfirmed',
        'limitations': ['Published snapshot values are not independently verified current ticket quotes.',
                       'Collection date is not a fare effective date.',
                       'Fare basis, passenger applicability and additional fees require confirmation.',
                       'No route reversals, aliases, province assignments or travel times inferred.',
                       'Repeated endpoints can represent different routes and are retained.'],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, subset in [('dotm_fares_all', rows),
                         ('dotm_fares_candidates', [r for r in rows if r['status'] == 'candidate']),
                         ('dotm_fares_review', [r for r in rows if r['status'] == 'review_required'])]:
        with (output_dir / f'{name}.csv').open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(subset)
    (output_dir / 'dotm_validation_report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for path in paths:
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path.name]:
            raise RuntimeError(f'Raw input changed: {path.name}')
    return report


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
