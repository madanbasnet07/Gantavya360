"""
Fetch NOTABLE tourist attractions for all of Nepal from OpenStreetMap
(Overpass API), province by province, and save a filtered CSV.

Filter rules (to avoid thousands of minor entries):
  - Inside the Kathmandu Valley / Pokhara hubs: keep all named attractions
  - Elsewhere: keep only places that have a Wikidata ID or a website
  - National parks, protected areas and nature reserves: always keep
  - Peaks, waterfalls, caves: keep only with a Wikidata ID or website

Run:  pip install requests
      python fetch_attractions_nepal_filtered.py

Data: (c) OpenStreetMap contributors (ODbL). Credit them on your site.
"""
import csv
import argparse
import json
import hashlib
import math
import unicodedata
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'datasets/raw/osm_overpass'
ATTRIBUTION = '(c) OpenStreetMap contributors (ODbL)'
# OSM Nepal/Boundaries/Provinces; checked against live tags before collecting.
RELATIONS = dict(zip(('Koshi', 'Madhesh', 'Bagmati', 'Gandaki', 'Lumbini', 'Karnali', 'Sudurpashchim'),
                     (10489132, 10489318, 10489317, 10489605, 10493722, 10493723, 10488187)))
MANUAL_COLUMNS = ['district', 'local_unit', 'opening_time', 'closing_time', 'closed_days',
                  'visit_duration_min', 'fee_nepali_npr', 'fee_saarc_npr', 'fee_foreign_npr',
                  'best_season', 'source_url', 'verified_on']

PROVINCES = {
    "Koshi": "Koshi|Province No. 1",
    "Madhesh": "Madhesh|Province No. 2",
    "Bagmati": "Bagmati",
    "Gandaki": "Gandaki",
    "Lumbini": "Lumbini",
    "Karnali": "Karnali",
    "Sudurpashchim": "Sudurpashchim|Sudur Paschim|Far.?Western",
}

# (south, west, north, east)
HUBS = {
    "Kathmandu Valley": (27.55, 85.20, 27.82, 85.55),
    "Pokhara": (28.12, 83.90, 28.32, 84.10),
}

ENDPOINTS = [
    "https://maps.vk.com/osm/tools/overpass/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]

HEADERS = {"User-Agent": "Gantavya360-Research/1.0 (student project)"}
OUTPUT = "attractions_nepal_filtered.csv"

PROTECTED_KEYS = ("national_park", "protected_area")


def build_query(relation_id):
    return f"""
[out:json][timeout:240];
area({3600000000 + relation_id})->.p;
(
  nwr["tourism"~"^(attraction|museum|viewpoint|zoo|gallery|theme_park)$"](area.p);
  nwr["historic"~"^(monument|temple|archaeological_site|memorial|castle|ruins)$"](area.p);
  nwr["natural"~"^(peak|waterfall|cave_entrance)$"](area.p);
  nwr["boundary"~"^(national_park|protected_area)$"](area.p);
  nwr["leisure"="nature_reserve"](area.p);
);
out center tags;
"""


def valid_payload(payload):
    if not isinstance(payload, dict) or payload.get('remark') or not isinstance(payload.get('elements'), list):
        raise ValueError('Missing elements or Overpass runtime remark; refusing partial result')
    return payload


def english_name(tags):
    explicit = tags.get('name:en', '').strip()
    if explicit:
        return explicit
    fallback = tags.get('name', '').strip()
    return fallback if fallback and all(not ch.isalpha() or 'LATIN' in unicodedata.name(ch, '') for ch in fallback) else ''


def fetch_province(province, split=False, refresh=False):
    query = build_query(RELATIONS[province])
    if not split or ((CACHE / (province + '.json')).exists() and not refresh):
        return fetch(query, province, refresh=refresh)
    selectors = [line.strip() for line in query.splitlines() if line.strip().startswith('nwr[')]
    chunks, elements = [], {}
    for index, selector in enumerate(selectors):
        small = f'[out:json][timeout:90];area({3600000000 + RELATIONS[province]})->.p;{selector}\nout center tags;'
        print(f'  Category chunk {index + 1}/{len(selectors)}', flush=True)
        payload = fetch(small, f'{province}_chunk_{index}', refresh=refresh)
        if payload is None:
            return None
        chunks.append({k: payload.get(k) for k in ('_endpoint', '_collected_at', 'osm3s')})
        for element in payload['elements']:
            elements[(element['type'], element['id'])] = element
    combined = {'elements': list(elements.values()), '_query_sha256': hashlib.sha256(query.encode()).hexdigest(),
                '_endpoint': 'category_chunks', '_collected_at': datetime.now(timezone.utc).isoformat(),
                '_chunks': chunks, '_attribution': ATTRIBUTION}
    (CACHE / (province + '.json')).write_text(json.dumps(combined, ensure_ascii=False), encoding='utf-8')
    return combined


def retry_delay(value, minimum):
    try:
        return max(minimum, float(value))
    except (TypeError, ValueError):
        try:
            return max(minimum, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return minimum


def fetch(query, cache_name, delay=15, refresh=False):
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / (cache_name + '.json')
    digest = hashlib.sha256(query.encode()).hexdigest()
    if path.exists() and not refresh:
        cached = json.loads(path.read_text(encoding='utf-8'))
        if cached.get('_query_sha256') == digest:
            return valid_payload(cached)
    for url in ENDPOINTS:
        for attempt in range(3):
            wait = max(delay, 30 * 2 ** attempt)
            try:
                time.sleep(delay)
                # Smaller resource reservations can be admitted when a server is busy.
                request_query = query.replace('[timeout:240]', f'[timeout:{(240, 120, 60)[attempt]}]')
                r = requests.post(url, data={"data": request_query}, headers=HEADERS, timeout=(20, 300))
                if r.status_code == 200:
                    payload = valid_payload(r.json())
                    payload.update(_query_sha256=digest, _endpoint=url,
                                   _collected_at=datetime.now(timezone.utc).isoformat(), _attribution=ATTRIBUTION,
                                   _request_query=request_query)
                    temporary = path.with_suffix('.tmp')
                    temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
                    temporary.replace(path)
                    return payload
                if r.status_code in (400, 401, 403, 404):
                    print(f'  Non-retryable HTTP {r.status_code}: {url}', flush=True)
                    break
                wait = retry_delay(r.headers.get('Retry-After'), wait)
                print(f"  {url} returned {r.status_code}, retrying...")
            except (requests.RequestException, ValueError) as err:
                print(f"  {url} error: {err}")
            print(f'  Backing off {wait:g}s', flush=True)
            time.sleep(wait)
    return None


def category(tags):
    allowed = {'boundary': PROTECTED_KEYS, 'leisure': ('nature_reserve',),
               'natural': ('peak', 'waterfall', 'cave_entrance'),
               'historic': ('monument', 'temple', 'archaeological_site', 'memorial', 'castle', 'ruins'),
               'tourism': ('attraction', 'museum', 'viewpoint', 'zoo', 'gallery', 'theme_park')}
    for key, values in allowed.items():
        if tags.get(key) in values:
            return f"{key}={tags[key]}"
    return ""


def hub_of(lat, lon):
    if lat is None or lon is None or not math.isfinite(lat) or not math.isfinite(lon):
        return ""
    for name, (s, w, n, e) in HUBS.items():
        if s <= lat <= n and w <= lon <= e:
            return name
    return ""


def keep(tags, hub, has_wikidata, has_website):
    """Decide whether a record is worth keeping."""
    if tags.get("boundary") in PROTECTED_KEYS or tags.get("leisure") == "nature_reserve":
        return True
    if tags.get("natural") in ("peak", "waterfall", "cave_entrance"):
        return has_wikidata or has_website
    if hub:
        return True
    return has_wikidata or has_website


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh', action='store_true', help='Fetch again instead of using matching cached queries')
    parser.add_argument('--endpoint', help='Try this Overpass interpreter first')
    parser.add_argument('--split', action='store_true', help='Use smaller per-category queries for uncached provinces')
    args = parser.parse_args()
    if args.endpoint:
        ENDPOINTS[:] = [args.endpoint] + [u for u in ENDPOINTS if u != args.endpoint]
    discovery = fetch('[out:json][timeout:60];rel(id:' + ','.join(map(str, RELATIONS.values())) + ');out tags;', 'provinces', refresh=args.refresh)
    if discovery is None:
        raise SystemExit('Province discovery failed; no CSV published. Cached work is retained.')
    found = {e['id']: e.get('tags', {}) for e in discovery['elements'] if e.get('type') == 'relation'}
    for index, (province, rid) in enumerate(RELATIONS.items(), 1):
        tags = found.get(rid, {})
        if tags.get('admin_level') != '4' or tags.get('boundary') != 'administrative' or tags.get('ISO3166-2') != f'NP-P{index}':
            raise SystemExit(f'Province boundary validation failed: {province}: {tags}')
        print(f"Province verified: {province}: OSM name:en={tags.get('name:en', '')}", flush=True)
    rows, seen, failed, manifest = [], set(), [], {}

    for province, regex in PROVINCES.items():
        print(f"Fetching {province}...")
        payload = fetch_province(province, split=args.split, refresh=args.refresh)
        if payload is None:
            print(f"  FAILED: {province}")
            failed.append(province)
            continue
        elements = payload['elements']
        if not elements:
            failed.append(province)
            print('  0 results despite verified boundary; marked incomplete.')
            continue

        added = 0
        for el in elements:
            tags = el.get("tags", {})
            source_name = tags.get("name:en") or tags.get("name")
            if not source_name:
                continue
            # Never translate/invent an English name. Retain Latin-script fallback labels.
            name = english_name(tags)
            uid = f"{el['type']}/{el['id']}"
            if uid in seen:
                continue
            seen.add(uid)

            c = el.get("center", el)
            lat, lon = c.get("lat"), c.get("lon")
            wikidata = tags.get("wikidata", "")
            website = tags.get("website") or tags.get("contact:website", "")
            hub = hub_of(lat, lon)

            if not keep(tags, hub, bool(wikidata), bool(website)):
                continue

            priority = 1 + bool(wikidata) + bool(website)  # 1 (low) to 3 (high)
            rows.append({
                "osm_id": uid,
                "province": province,
                "hub": hub,
                "priority": priority,
                "name": name,
                "name_ne": tags.get("name:ne", ""),
                "category": category(tags),
                "latitude": lat,
                "longitude": lon,
                "elevation_m": tags.get("ele", ""),
                "wikidata": wikidata,
                "website": website,
                "osm_opening_hours": tags.get("opening_hours", ""),
                "osm_fee": tags.get("fee", ""),
                "osm_description": tags.get("description", ""),
                # ---- fill these manually ----
                "district": "",
                "local_unit": "",
                "opening_time": "",
                "closing_time": "",
                "closed_days": "",
                "visit_duration_min": "",
                "fee_nepali_npr": "",
                "fee_saarc_npr": "",
                "fee_foreign_npr": "",
                "best_season": "",
                "source_url": "",
                "verified_on": "",
                "keep": "",
            })
            added += 1
        print(f"  {added} kept, {len(rows)} total")
        manifest[province] = {'relation_id': RELATIONS[province],
                              'osm_name_en': found[RELATIONS[province]].get('name:en', ''),
                              'elements_returned': len(elements), 'rows_kept': added,
                              'endpoint': payload.get('_endpoint'),
                              'collected_at': payload.get('_collected_at'),
                              'osm_base_timestamp': payload.get('osm3s', {}).get('timestamp_osm_base')}
        if payload.get('_chunks'):
            manifest[province]['chunks'] = payload['_chunks']
        # fetch() enforces the delay even between province requests.

    if not rows or failed:
        raise SystemExit(f'Collection incomplete; missing provinces: {failed}. No final CSV published; rerun to resume caches.')

    # Hubs first, then highest priority, then name
    rows.sort(key=lambda r: (r["hub"] == "", r["hub"], -r["priority"], r["name"]))

    output = ROOT / OUTPUT
    with output.with_suffix('.tmp').open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    output.with_suffix('.tmp').replace(output)
    (ROOT / 'osm_collection_manifest.json').write_text(json.dumps(
        {'attribution': ATTRIBUTION, 'provinces': manifest, 'failed_provinces': failed},
        indent=2) + '\n', encoding='utf-8')
    (ROOT / 'OSM_ATTRIBUTION.txt').write_text(ATTRIBUTION + '\nhttps://www.openstreetmap.org/copyright\n', encoding='utf-8')

    in_hubs = sum(1 for r in rows if r["hub"])
    print(f"Saved {len(rows)} records to {OUTPUT} ({in_hubs} inside the two hubs)")
    if failed:
        print("Re-run later for failed provinces:", ", ".join(failed))


if __name__ == "__main__":
    main()
