import hashlib
import sys
from functools import lru_cache
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from machine_learning.recommender.recommendation_engine import RecommendationEngine
MODEL = ROOT / 'machine_learning/models/combined_recommender_model.joblib'
DATASET = ROOT / 'datasets/processed/nepal_destinations_cleaned.csv'
MODEL_SHA256 = 'd48cda99dfed613ed1a27ae00f83ea3839a06ec33f86d668232beda5de178295'

@lru_cache(maxsize=1)
def load_engine(model_digest, dataset_digest):
    if model_digest != MODEL_SHA256:
        raise ValueError('Model fingerprint mismatch')
    engine = RecommendationEngine(MODEL)
    if engine.bundle['dataset_hash'] != dataset_digest:
        raise ValueError('Dataset mismatch')
    return engine

def get_engine():
    engine = load_engine(hashlib.sha256(MODEL.read_bytes()).hexdigest(), hashlib.sha256(DATASET.read_bytes()).hexdigest())
    from destinations.models import Destination
    rows = {r.external_id:r for r in Destination.objects.all()}
    for _, expected in engine.df.iterrows():
        actual = rows.get(str(int(expected['destination_id'])))
        if actual is None or actual.verification_status != expected['verification_status'] or actual.name != expected['destination_name'] or actual.province_name != expected['province_name'] or any(getattr(actual, f) != expected[f] for f in engine.features) or ', '.join(actual.tags) != expected['tags']:
            raise ValueError('Database and model differ')
    return engine
