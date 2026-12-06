import csv
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import UserPreference
from attractions.models import AccessRule, AdmissionFee, Attraction
from common.models import DataSource, EvidenceObservation
from destinations.models import Destination, DestinationTag
from geography.models import District, LocalUnit, Province
from transportation.models import FareObservation, TransportRoute

ROOT = Path(__file__).resolve().parents[4]


def read_csv(name):
    with name.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def parse_date(value):
    if not value:
        return None
    text = str(value).strip()
    try:
        return datetime.fromisoformat(text.replace('Z', '+00:00')).date()
    except ValueError:
        return date.fromisoformat(text[:10])


class Command(BaseCommand):
    help = 'Import preserved project datasets idempotently; use --dry-run to validate only.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **opts):
        self.stats = {}
        try:
            with transaction.atomic():
                self.import_geography()
                self.import_destinations()
                self.import_attractions()
                self.import_transport()
                if opts['dry_run']:
                    raise _DryRun()
        except _DryRun:
            pass
        for name, values in self.stats.items():
            self.stdout.write(f'{name}: ' + ', '.join(f'{k}={v}' for k, v in values.items()))

    def count(self, name, created=0, updated=0, unchanged=0, skipped=0, rejected=0):
        self.stats[name] = {'created': created, 'updated': updated, 'unchanged': unchanged, 'skipped': skipped, 'rejected': rejected}

    def import_geography(self):
        provinces = {}
        created = updated = unchanged = 0
        for row in read_csv(ROOT / 'datasets/processed/administrative/provinces.csv'):
            obj, made = Province.objects.update_or_create(source_id=row['source_id'], defaults={'name': row['name_en'], 'name_local': row.get('name_local',''), 'verification_status': row.get('verification_status',''), 'source_url': row.get('source_url','')})
            created += made; unchanged += not made; provinces[row['source_id']] = obj
        self.count('provinces', created, 0, unchanged)
        district_map = {}
        rows = read_csv(ROOT / 'datasets/processed/administrative/districts.csv'); created=updated=unchanged=0
        for row in rows:
            province = provinces.get(row.get('province_id'))
            if not province: continue
            obj, made = District.objects.update_or_create(source_id=row['source_id'], defaults={'province': province, 'name': row['name_en'], 'name_local': row.get('name_local',''), 'verification_status': row.get('verification_status',''), 'source_url': row.get('source_url','')})
            created += made; unchanged += not made; district_map[row['source_id']] = obj
        self.count('districts', created, 0, unchanged)
        rows = read_csv(ROOT / 'datasets/processed/administrative/local_units_candidates.csv'); created=updated=unchanged=skipped=0
        for row in rows:
            district = district_map.get(row.get('district_id'))
            if not district: skipped += 1; continue
            _, made = LocalUnit.objects.update_or_create(source_id=row['source_id'], defaults={'district': district, 'name': row['name_en'], 'name_local': row.get('name_local',''), 'verification_status': row.get('verification_status',''), 'source_url': row.get('source_url','')})
            created += made; unchanged += not made
        self.count('local_units', created, 0, unchanged, skipped)

    def import_destinations(self):
        created=unchanged=0
        provinces = {p.source_id: p for p in Province.objects.all()}
        for row in read_csv(ROOT / 'datasets/processed/nepal_destinations_cleaned.csv'):
            defaults = {'name': row['destination_name'], 'province': provinces.get(row.get('province_code')), 'province_code': row.get('province_code',''), 'province_name': row.get('province_name',''), 'verification_status': row.get('verification_status',''), 'tags': [x.strip() for x in row.get('tags','').split(',') if x.strip()]}
            for field in ('culture','adventure','wildlife','sightseeing','history'):
                defaults[field] = float(row[field]) if row.get(field, '') != '' else None
            destination, made = Destination.objects.update_or_create(external_id=row['destination_id'], defaults=defaults)
            for tag in defaults['tags']:
                DestinationTag.objects.get_or_create(destination=destination, tag=tag)
            created += made; unchanged += not made
        self.count('destinations', created, 0, unchanged)

    def source(self, url, publisher='Project dataset'):
        if not url: return None
        return DataSource.objects.get_or_create(url=url, defaults={'publisher': publisher})[0]

    def import_attractions(self):
        data = json.loads((ROOT / 'datasets/curated/attractions_registry.json').read_text(encoding='utf-8'))
        sources = {s['source_id']: self.source(s['url'], s.get('publisher','')) for s in data.get('sources', [])}
        created=unchanged=fees=rules=0
        for row in data['attractions']:
            defaults = {'name': row['name'], 'planning_region': row['planning_region'], 'category': row['category'], 'latitude': row.get('latitude'), 'longitude': row.get('longitude'), 'coordinate_status': row.get('coordinate_status','pending'), 'visit_duration_minutes': row.get('visit_duration_minutes'), 'visit_duration_status': row.get('visit_duration_status','pending'), 'itinerary_ready': bool(row.get('itinerary_ready', False)), 'verification_status': row.get('identity_region_status','pending')}
            obj, made = Attraction.objects.update_or_create(external_id=row['attraction_id'], defaults=defaults)
            registry_source = self.source('https://github.com/madanbasnet07/Gantavya360', 'Gantavya360 registry')
            snapshot, _ = EvidenceObservation.objects.get_or_create(source=registry_source, entity_type='attraction_snapshot', entity_id=obj.external_id, observed_fields=row, defaults={'verification_quality':'REPORTED','review_status':'PENDING'})
            obj.evidence.add(snapshot)
            hours = row.get('opening_hours_observation')
            if hours:
                from attractions.models import OpeningHour
                from datetime import time
                source = self.source(hours.get('source_url')) or registry_source
                observation, _ = EvidenceObservation.objects.get_or_create(source=source, entity_type='opening_hours', entity_id=obj.external_id, observed_fields=hours, defaults={'verification_quality':'REPORTED','review_status':'PENDING','observed_on':parse_date(hours.get('checked_on'))})
                obj.evidence.add(observation)
                def clock(value):
                    return time.fromisoformat(value) if value and value != '24:00' else None
                OpeningHour.objects.get_or_create(attraction=obj, source_observation=observation, defaults={'opens':clock(hours.get('opens')), 'closes':clock(hours.get('closes')), 'status':hours.get('status','reported')})
            created += made; unchanged += not made
            for evidence in row.get('evidence', []):
                source = sources.get(evidence.get('source_id'))
                if source:
                    obs, _ = EvidenceObservation.objects.get_or_create(source=source, entity_type='attraction', entity_id=obj.external_id, observed_fields={'verified_fields': evidence.get('verified_fields', [])}, defaults={'verification_quality':'VERIFIED', 'review_status':'REVIEWED', 'notes':evidence.get('note','')})
                    obj.evidence.add(obs)
            for note in row.get('access_observation', {}).get('note','').splitlines():
                if note.strip():
                    _, made_rule = AccessRule.objects.get_or_create(attraction=obj, rule_type='reported', text=note.strip(), defaults={'status': row.get('access_rules_status','PENDING')})
                    rules += made_rule
        for row in read_csv(ROOT / 'datasets/curated/attraction_fee_observations.csv'):
            attraction = Attraction.objects.filter(external_id=row['attraction_id']).first()
            if not attraction: continue
            for field, label in [('nepali_npr','NEPALI'),('saarc_npr','SAARC'),('bimstec_npr','BIMSTEC'),('chinese_npr','CHINESE'),('foreign_npr','FOREIGN')]:
                if row.get(field,'') == '': continue
                try: amount = Decimal(row[field])
                except InvalidOperation: continue
                _, made = AdmissionFee.objects.get_or_create(attraction=attraction, visitor_class=label, observed_on=row.get('checked_on') or None, source_url=row.get('source_url',''), defaults={'amount_npr': amount, 'status': row.get('status','PENDING'), 'notes': row.get('notes','')})
                fees += made
        self.count('attractions', created, 0, unchanged)
        self.count('attraction_fees', fees, 0, 0)
        self.count('access_rules', rules, 0, 0)

    def import_transport(self):
        created=unchanged=fares=0
        for row in read_csv(ROOT / 'datasets/processed/transport/dotm_fares_candidates.csv'):
            obj, made = TransportRoute.objects.update_or_create(external_id=row['route_id'], defaults={'origin':row['origin'], 'destination':row['destination'], 'distance_km': row.get('distance_km') or None, 'travel_time_minutes': row.get('travel_time_minutes') or None, 'currency':row.get('currency') or 'NPR', 'status':row.get('status') or 'REVIEW_REQUIRED', 'source_url':row.get('source_url',''), 'observed_on':parse_date(row.get('collected_at'))})
            created += made; unchanged += not made
            for field, label in [('normal_fare_npr','NORMAL'),('deluxe_fare_npr','DELUXE'),('super_deluxe_fare_npr','SUPER_DELUXE')]:
                if row.get(field,'') == '': continue
                _, made = FareObservation.objects.get_or_create(route=obj, fare_class=label, observed_on=parse_date(row.get('collected_at')), defaults={'amount_npr': Decimal(row[field]), 'fare_basis':row.get('fare_basis',''), 'effective_date':parse_date(row.get('fare_effective_date')), 'verification_status':row.get('verification_status','REVIEW_REQUIRED'), 'source_url':row.get('source_url','')})
                fares += made
        self.count('transport_routes', created, 0, unchanged)
        self.count('fare_observations', fares, 0, 0)


class _DryRun(Exception): pass
