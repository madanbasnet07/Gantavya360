# Recommendation API

Guest POST `/api/v1/recommendations/` accepts five required numeric scores (0–5): culture, adventure, wildlife, sightseeing, history. Optional keywords default to empty (maximum 500 characters), province defaults to `All Nepal` (use saved-model province names), top_k defaults to 5 (1–20). All-zero profiles and unknown provinces return 400.

Example request:
```json
{"culture":1,"adventure":5,"wildlife":2,"sightseeing":5,"history":0,"keywords":"hiking mountains","top_k":5}
```

Response has `model_version` and `results`. Each result includes rank, destination_id, destination_name, province, tags, numeric_similarity, text_similarity, combined_score, reasons, interest_profile, verification_status and model_version. Scores represent similarity, never prediction accuracy or probability.

The unchanged trusted local RecommendationEngine retains its provisional 70% numerical/30% TF-IDF weighting and numerical-only fallback for empty/unknown keywords. The service pins the artifact SHA-256 before deserialization, verifies the dataset hash against the bundle, caches engine loading per fingerprint, and compares eligible database records to model names, features, tags, provinces and verification statuses before inference. Missing/mismatched artifacts return a generic 503. No user-supplied model paths are accepted. No retraining performed.

Run backend tests from backend with `..\.venv\Scripts\python.exe manage.py test --noinput`; run existing tests from root with `.\.venv\Scripts\python.exe -m unittest discover -s tests`.

Limitations: candidate data remains unverified. The seven review-required destinations remain stored but outside the saved engine. Reported attraction schedules remain non-operational; 24:00 is retained in evidence with a null typed closing time, never converted into a verified midnight closing.
