"""Clean the OSM export and shortlist up to 40 candidates per hub. Stdlib only."""
import csv
import hashlib
import json
import math
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from fetch_attractions_nepal_filtered import ATTRIBUTION, HUBS, MANUAL_COLUMNS, PROVINCES, hub_of

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / 'attractions_nepal_filtered.csv'


def normalized_name(value):
    return ' '.join(unicodedata.normalize('NFC', value).split())


def coordinates(row):
    try:
        lat, lon = float(row['latitude']), float(row['longitude'])
        return (lat, lon) if math.isfinite(lat) and math.isfinite(lon) else None
    except (ValueError, TypeError):
        return None


def distance_m(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 6371008.8 * 2 * math.asin(math.sqrt(min(1, max(0, h))))


def ranking(row):
    flags = [bool(row[k].strip()) for k in ('wikidata', 'website', 'osm_opening_hours')]
    return (-int(row['priority']), -sum(flags), *(-int(v) for v in flags),
            row['name'].casefold(), row['osm_id'])


def stats(rows):
    return {'total_rows': len(rows),
            'rows_per_province': {p: sum(r['province'] == p for r in rows) for p in PROVINCES},
            'rows_per_hub': {h: sum(r['hub'] == h for r in rows) for h in (*HUBS, '')},
            'rows_per_category': dict(sorted(Counter(r['category'] for r in rows).items())),
            'field_presence': {k: sum(bool(r[k].strip()) for r in rows)
                               for k in ('wikidata', 'website', 'osm_opening_hours', 'osm_fee')},
            'missing_english_or_latin_name': sum(not r['name'].strip() for r in rows)}


def clean(rows):
    valid, rejected, duplicate_log = [], [], []
    for original in rows:
        row = original.copy()
        for field in ('name', 'name_ne'):
            row[field] = normalized_name(row[field])
        point = coordinates(row)
        issue = 'missing_or_invalid_coordinates' if point is None else (
            'outside_requested_nepal_bbox' if not (26.3 <= point[0] <= 30.5 and 80 <= point[1] <= 88.3) else '')
        if issue:
            rejected.append({'osm_id': row['osm_id'], 'name': row['name'], 'reason': issue,
                             'latitude': row['latitude'], 'longitude': row['longitude']})
            continue
        row['hub'] = hub_of(*point)
        if any(row.get(k, '').strip() for k in MANUAL_COLUMNS):
            raise ValueError('Manual verification fields are populated; refusing to overwrite them')
        if int(row['priority']) not in (1, 2, 3):
            raise ValueError('Unexpected priority')
        valid.append(row)
    # Prefer the best-ranked existing row. Do not synthesize a merged identity.
    groups, kept = defaultdict(list), []
    for row in sorted(valid, key=ranking):
        name = (row['name'] or row['name_ne']).casefold()
        match = None
        if name:
            for existing in groups[name]:
                distance = distance_m(coordinates(row), coordinates(existing))
                if distance <= 200:
                    match = existing, distance
                    break
        if match:
            existing, distance = match
            duplicate_log.append({'removed_osm_id': row['osm_id'], 'retained_osm_id': existing['osm_id'],
                                  'name': row['name'] or row['name_ne'], 'distance_m': round(distance, 2),
                                  'category_conflict': row['category'] != existing['category'],
                                  'wikidata_conflict': bool(row['wikidata'] and existing['wikidata'] and row['wikidata'] != existing['wikidata'])})
        else:
            kept.append(row)
            if name:
                groups[name].append(row)
    kept.sort(key=lambda r: (r['hub'] == '', r['hub'], *ranking(r)))
    return kept, rejected, duplicate_log


def shortlist(rows):
    selected = []
    for hub in HUBS:
        candidates = sorted((r for r in rows if r['hub'] == hub), key=ranking)
        for rank, row in enumerate(candidates[:40], 1):
            flags = {k: bool(row[k].strip()) for k in ('wikidata', 'website', 'osm_opening_hours')}
            reason = (f'{hub} rank {rank}; priority {row["priority"]}/3; metadata {sum(flags.values())}/3; '
                      + ', '.join(f'{k}={"present" if value else "absent"}' for k, value in flags.items())
                      + '; ties: Wikidata, website, hours, name, OSM ID; manual verification pending')
            selected.append({**row, 'reason': reason})
    return selected


def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(input_path=INPUT, output_dir=ROOT):
    digest = hashlib.sha256(input_path.read_bytes()).hexdigest()
    with input_path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        rows = list(reader)
    if not rows:
        raise ValueError('Empty collection; do not publish a misleading clean dataset')
    required = {'osm_id', 'province', 'hub', 'priority', 'name', 'name_ne', 'category',
                'latitude', 'longitude', 'wikidata', 'website', 'osm_opening_hours', 'osm_fee', *MANUAL_COLUMNS}
    if not required <= set(fields):
        raise ValueError('Required columns missing')
    cleaned, rejected, duplicates = clean(rows)
    selected = shortlist(cleaned)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / 'attractions_nepal_clean.csv', cleaned, fields)
    write_csv(output_dir / 'shortlist_candidates.csv', selected, fields + ['reason'])
    report = {'attribution': ATTRIBUTION, 'input_sha256': digest, 'raw': stats(rows),
              'clean': stats(cleaned), 'shortlist_counts': dict(Counter(r['hub'] for r in selected)),
              'missing_provinces': [p for p in PROVINCES if not any(r['province'] == p for r in rows)],
              'coordinate_rejections': rejected, 'duplicates_removed': duplicates,
              'manual_columns_blank': all(not r[k] for r in cleaned for k in MANUAL_COLUMNS),
              'limitations': ['Bounding box is the requested screen, not a precise Nepal border polygon.',
                             'Way/relation centers are representative coordinates, not verified visitor entrances.',
                             'Same-name places within 200m are heuristic duplicates; conflicts are logged for review.',
                             'name:en preferred; Latin-script name fallback is preserved, not certified English.',
                             'Missing English/Latin names remain blank; no translation invented.',
                             'Shortlist prioritizes metadata completeness, not popularity or verified suitability.']}
    (output_dir / 'osm_attractions_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    lines = ['Gantavya360 OSM attractions report', ATTRIBUTION, '',
             'CSV inspection (before cleaning)', json.dumps(report['raw'], ensure_ascii=False, indent=2),
             '', 'Cleaning results', json.dumps(report['clean'], ensure_ascii=False, indent=2),
             f'Coordinate rejections: {len(rejected)}; same-name duplicates removed: {len(duplicates)}',
             'Shortlist: ' + json.dumps(report['shortlist_counts']),
             'Missing provinces: ' + (', '.join(report['missing_provinces']) or 'none'), '',
             'Problems and suggested next steps',
             '- Initial collection encountered primary-server 502 capacity errors and fallback HTML runtime errors.',
             '- OSM uses Bagamati Province; the original Bagmati regex missed it. Province IDs are now validated.',
             '- Review generic tourism=attraction, memorials, galleries and protected-area centroids for trip relevance.',
             '- Review missing English names and duplicate conflicts in the JSON audit; do not treat shortlisting as verification.',
             '- Confirm visitor entrances, access restrictions, fees, opening hours and visit durations manually.',
             '- A small hub shortlist is reported as-is; no rows are invented to reach 40.',
             *report['limitations']]
    (output_dir / 'osm_attractions_report.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (output_dir / 'OSM_ATTRIBUTION.txt').write_text(ATTRIBUTION + '\nhttps://www.openstreetmap.org/copyright\n', encoding='utf-8')
    if hashlib.sha256(input_path.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Input changed during cleaning')
    print(json.dumps({'raw': len(rows), 'clean': len(cleaned), 'duplicates_removed': len(duplicates),
                      'coordinate_rejections': len(rejected), 'shortlist': report['shortlist_counts']}, indent=2))
    return report


if __name__ == '__main__':
    run()
