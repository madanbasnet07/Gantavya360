"""Normalize historical hotel exports without inventing nightly rates or identities."""
import csv
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from datetime import date, datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'datasets/raw'
OUTPUT = ROOT / 'datasets/processed/hotels'
BOOKINGS = 'nepal_hotel_bookings_huggingface_raw.csv'
CATALOG = 'nepal_hotels_huggingface_raw.csv'
AMOUNT = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?'
MONEY = re.compile(rf'(NPR|USD|GBP|\$|£)\s*({AMOUNT})', re.I)
ACCOMMODATION = {'hotel', 'resort hotel', 'extended stay hotel', 'guest house',
                 'homestay', 'lodging', 'group accommodation', 'wellness hotel',
                 'bed & breakfast', 'lodge', 'cottage', 'youth hostel', 'villa',
                 'cottage rental', 'hostel', 'love hotel'}
NON_ACCOMMODATION = {'coffee shop', 'corporate campus', 'travel agent', 'restaurant',
                     'cafe', 'supermarket', 'adventure sports', 'training centre',
                     'logistics service'}


def tidy(value):
    value = ' '.join(unicodedata.normalize('NFC', value or '').split())
    return '' if value.casefold() in {'na', 'n/a', 'nan', 'null'} else value


def identity_key(name):
    # Preserve meaningful words such as Hotel; do not transliterate or strip accents.
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in tidy(name).casefold()).split())


def money(value):
    match = MONEY.fullmatch(tidy(value))
    if not match:
        return '', '', ''
    symbol, amount = match.groups()
    # Symbols alone do not certify a currency code.
    currency = symbol.upper() if symbol.upper() in {'NPR', 'USD', 'GBP'} else ''
    return float(amount.replace(',', '')), currency, symbol


def numeric(value, low, high):
    try:
        result = float(value)
        return result if math.isfinite(result) and low <= result <= high else ''
    except (ValueError, TypeError):
        return ''


def booking_context(url):
    try:
        parsed = urlsplit(tidy(url))
        if parsed.scheme not in {'http', 'https'} or parsed.hostname not in {'booking.com', 'www.booking.com'}:
            return '', {}, ['invalid_booking_url']
        if not re.fullmatch(r'/hotel/np/[a-zA-Z0-9._-]+\.html', parsed.path):
            return '', {}, ['invalid_booking_property_path']
        canonical = urlunsplit(('https', 'www.booking.com', parsed.path, '', ''))
        query = parse_qs(parsed.query)
        context, issues = {}, []
        for key in ('checkin', 'checkout', 'group_adults', 'group_children', 'no_rooms'):
            values = query.get(key, [])
            if len(values) != 1:
                context[key] = ''
                issues.append('missing_or_ambiguous_' + key)
            else:
                context[key] = values[0]
        try:
            nights = (date.fromisoformat(context['checkout']) - date.fromisoformat(context['checkin'])).days
            if nights <= 0:
                raise ValueError('Invalid stay length')
            context['nights'] = nights
        except ValueError:
            context['nights'] = ''
            issues.append('invalid_search_dates')
        for key in ('group_adults', 'group_children', 'no_rooms'):
            value = context[key]
            if not value.isdigit() or (key != 'group_children' and int(value) < 1):
                context[key] = ''
                issues.append('invalid_search_' + key)
            else:
                context[key] = int(value)
        return canonical, context, issues
    except ValueError:
        return '', {}, ['invalid_booking_url']


def base_row(source, number, raw, name):
    return {'record_id': f'{source}_{number:04d}', 'source_row': number,
            'name': tidy(name), 'name_key': identity_key(name),
            'verification_status': 'unverified', 'budget_ready': False,
            'price_basis': 'unknown', 'price_currentness': 'unverified',
            'raw_record_json': json.dumps(raw, ensure_ascii=False, sort_keys=True)}


def clean_bookings(records):
    output = []
    for number, raw in enumerate(records, 2):
        row = base_row('booking', number, raw, raw['Name'])
        canonical, context, issues = booking_context(raw['Hotel Url'])
        amount, currency, symbol = money(raw['Price(Nrs) '])
        if amount == '' or currency != 'NPR':
            issues.append('missing_or_unexpected_price')
        discount = tidy(raw['Discounted Price'])
        # Anchored patterns avoid selecting the original price as the current price.
        pair = re.fullmatch(rf'Original price (NPR\s*{AMOUNT})\. Current price (NPR\s*{AMOUNT})\.', discount)
        single = re.fullmatch(rf'Price (NPR\s*{AMOUNT})', discount)
        original = ''
        current = ''
        if pair:
            original = money(pair[1])[0]
            current = money(pair[2])[0]
        elif single:
            current = money(single[1])[0]
        elif discount:
            issues.append('unparsed_discount_text')
        if current != '' and current != amount:
            issues.append('current_price_disagreement')
        if original != '' and current != '' and current > original:
            issues.append('current_price_above_original')
        taxes = tidy(raw['Taxes'])
        extra = re.fullmatch(rf'\+(NPR\s*{AMOUNT}) taxes and fees', taxes)
        tax_status = ('included' if taxes == 'Includes taxes and fees' else
                      'additional_amount' if extra else 'additional_unspecified' if
                      taxes == 'Additional charges may apply' else 'unknown')
        distance = re.fullmatch(r'(\d+(?:\.\d+)?) (km|m) from downtown', tidy(raw['Distance']))
        distance_km = float(distance[1]) / (1000 if distance[2] == 'm' else 1) if distance else ''
        rating = numeric(raw['Rating'], 0, 10)
        if tidy(raw['Rating']) and rating == '':
            issues.append('invalid_rating')
        if not distance:
            issues.append('unparsed_distance')
        if not row['name']:
            issues.append('missing_name')
        row.update(property_url=canonical, city='', latitude='', longitude='',
                   advertised_amount=amount, currency=currency, currency_marker=symbol,
                   original_advertised_amount=original, discount_current_amount=current,
                   tax_status=tax_status, additional_tax_amount=money(extra[1])[0] if extra else '',
                   distance_to_unspecified_downtown_km=distance_km,
                   rating_source_value=rating, rating_scale='unconfirmed',
                   availability_message=tidy(raw['Occupancy']), room_capacity='',
                   room_description=tidy(raw['Room TypeBed Sizes']),
                   search_checkin=context.get('checkin', ''), search_checkout=context.get('checkout', ''),
                   search_nights=context.get('nights', ''), search_adults=context.get('group_adults', ''),
                   search_children=context.get('group_children', ''), search_rooms=context.get('no_rooms', ''),
                   review_reasons=';'.join(issues), status='review_required' if issues else 'candidate')
        output.append(row)
    # Repeated properties may be different offers. Retain all and flag for comparison.
    urls = Counter(r['property_url'] for r in output if r['property_url'])
    for row in output:
        row['property_record_count'] = urls.get(row['property_url'], 0)
    return output


def clean_catalog(records):
    output = []
    keys = Counter(identity_key(r['title']) for r in records)
    for number, raw in enumerate(records, 2):
        row = base_row('catalog', number, raw, raw['title'])
        issues = []
        amount, currency, symbol = money(raw['price'])
        if tidy(raw['price']) and amount == '':
            issues.append('unparsed_price')
        category = tidy(raw['category']).lower()
        scope = 'accommodation' if category in ACCOMMODATION else 'non_accommodation' if category in NON_ACCOMMODATION else 'uncertain'
        if scope == 'uncertain':
            issues.append('category_requires_review')
        if not row['name']:
            issues.append('missing_name')
        elif keys[row['name_key']] > 1:
            issues.append('name_shared_by_multiple_records')
        lat, lon = numeric(raw['latitude'], -90, 90), numeric(raw['longitude'], -180, 180)
        if lat == '' or lon == '':
            issues.append('invalid_or_missing_coordinates')
        elif not (26 <= lat <= 31 and 80 <= lon <= 89):
            issues.append('outside_broad_nepal_bounds')
        city = tidy(raw['city'])
        if not city:
            issues.append('missing_city')
        # Only spelling/case aliases; do not conflate historical administrative areas.
        city = {'pokhara municipality': 'Pokhara', 'begnastal': 'Begnastal'}.get(city.casefold(), city)
        rating = numeric(raw['google_maps_rating/5'], 0, 5)
        if tidy(raw['google_maps_rating/5']) and rating == '':
            issues.append('invalid_rating')
        row.update(category=category, accommodation_scope=scope, city=city,
                   city_key=identity_key(city), address=tidy(raw['address']), street=tidy(raw['street']),
                   latitude=lat, longitude=lon, phone=tidy(raw['phone']),
                   advertised_amount=amount, currency=currency, currency_marker=symbol,
                   currency_status='explicit_code' if currency else 'symbol_only_unconfirmed' if symbol else 'missing',
                   rating_source_value=rating, rating_scale=5,
                   review_reasons=';'.join(issues),
                   status='excluded' if scope == 'non_accommodation' else 'review_required' if issues else 'candidate')
        output.append(row)
    return output


def overlaps(bookings, catalog):
    matches = []
    for b in bookings:
        if not b['name_key']:
            continue
        for c in catalog:
            if not c['name_key'] or c['status'] == 'excluded':
                continue
            score = SequenceMatcher(None, b['name_key'], c['name_key'], autojunk=False).ratio()
            if score >= 0.90:
                matches.append({'booking_record_id': b['record_id'], 'catalog_record_id': c['record_id'],
                                'booking_name': b['name'], 'catalog_name': c['name'],
                                'catalog_city': c['city'], 'name_similarity': round(score, 4),
                                'match_method': 'exact_normalized_name' if b['name_key'] == c['name_key'] else 'name_similarity_at_least_0.90',
                                'identity_status': 'manual_review_required', 'merged': False})
    return matches


def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(raw_dir=RAW, output_dir=OUTPUT):
    records, hashes = {}, {}
    required = {BOOKINGS: {'Name', 'Hotel Url', 'Price(Nrs) ', 'Discounted Price', 'Taxes', 'Distance', 'Rating', 'Occupancy', 'Room TypeBed Sizes'},
                CATALOG: {'title', 'price', 'category', 'city', 'address', 'street', 'latitude', 'longitude', 'phone', 'google_maps_rating/5'}}
    for name in (BOOKINGS, CATALOG):
        path = raw_dir / name
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.DictReader(handle)
            if not required[name].issubset(reader.fieldnames or []):
                raise ValueError(f'Missing required columns: {name}')
            records[name] = list(reader)
        if not records[name]:
            raise ValueError(f'Empty input: {name}')
    bookings, catalog = clean_bookings(records[BOOKINGS]), clean_catalog(records[CATALOG])
    matches = overlaps(bookings, catalog)
    report = {'generated_at_utc': datetime.now(timezone.utc).isoformat(), 'raw_sha256': hashes,
              'booking_count': len(bookings), 'catalog_count': len(catalog),
              'booking_status_counts': dict(Counter(r['status'] for r in bookings)),
              'catalog_status_counts': dict(Counter(r['status'] for r in catalog)),
              'booking_issue_counts': dict(Counter(i for r in bookings for i in r['review_reasons'].split(';') if i)),
              'catalog_issue_counts': dict(Counter(i for r in catalog for i in r['review_reasons'].split(';') if i)),
              'catalog_currency_markers': dict(Counter(r['currency_marker'] or 'missing' for r in catalog)),
              'booking_tax_statuses': dict(Counter(r['tax_status'] for r in bookings)),
              'overlap_pairs': len(matches), 'overlap_methods': dict(Counter(r['match_method'] for r in matches)),
              'budget_ready_count': 0,
              'provenance_status': 'Hugging Face indicated by filenames; repository URLs, versions and collection dates not supplied',
              'reuse_status': 'Owner reports permission for needed official data; applicability to these third-party exports unconfirmed',
              'limitations': ['Search dates/party size are URL context, not proof of the displayed price basis.',
                             'No nightly, per-person or current rates inferred; no currency conversion performed.',
                             'Dollar and pound symbols retained without certified currency codes.',
                             'Booking city and coordinates absent; no catalog location copied across unverified matches.',
                             'Candidate means structurally parsed, not verified or budget-ready.',
                             'Name similarity suggests review only; no hotel identities automatically merged.']}
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in [('bookings', bookings), ('catalog', catalog)]:
        write_csv(output_dir / f'{name}_all.csv', rows, list(rows[0]))
        for status in ('candidate', 'review_required', 'excluded'):
            write_csv(output_dir / f'{name}_{status}.csv', [r for r in rows if r['status'] == status], list(rows[0]))
    match_fields = ['booking_record_id', 'catalog_record_id', 'booking_name', 'catalog_name', 'catalog_city',
                    'name_similarity', 'match_method', 'identity_status', 'merged']
    write_csv(output_dir / 'identity_overlap_review.csv', matches, match_fields)
    (output_dir / 'validation_report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for name, digest in hashes.items():
        if hashlib.sha256((raw_dir / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f'Raw input changed: {name}')
    return report


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
