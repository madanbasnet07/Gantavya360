# Core public APIs

All resources use `/api/v1/`, trailing slashes, integer database IDs for detail URLs, GET/HEAD/OPTIONS only. Stable source identifiers are returned separately. Lists return `{count, next, previous, results}`; details return a single object. Default page size 20, maximum 100; oversized requests are capped. Invalid parameter names, repeated parameters, nonpositive pagination, and unsafe ordering return 400; missing records return 404; writes return 405.

| Resource | Filters |
|---|---|
| provinces | verification_status |
| districts | province (source ID), verification_status |
| local-units | province, district (source IDs), local_unit (source ID), verification_status |
| destinations | province (ML province code), verification_status |
| destination-tags | destination (external ID) |
| attractions | planning_region, category, verification_status |
| admission-fees | attraction (KV/PK ID), visitor_class, status |
| opening-hours, access-rules | attraction, status |
| transport/routes | origin, destination (substring), status |
| transport/fares | route (external ID), verification_status |
| sources | search by publisher |
| evidence | entity_type, entity_id, verification_quality |

Search supports destination names/tags, geographical names, attraction names and destination tags. Ordering permits id plus applicable name/source_id/external_id/origin/destination fields; prefix `-` for descending. Unsupported geographic relationships are not inferred: destinations do not currently have district/local-unit relationships.

Examples: `/api/v1/destinations/?search=lake&province=3&page_size=10`, `/api/v1/admission-fees/?attraction=KV001`, `/api/v1/evidence/?entity_type=attraction&entity_id=KV001`.

Example quality fields: `{"amount_npr": null, "status": "reported"}`. Decimal prices are strings when known. Empty opening schedules are not interpreted as unrestricted access. Sources omit internal restrictions/notes; evidence omits free-form notes and arbitrary observed payloads. FK names use select_related (paginated fees require two database queries). Lists do not nest unbounded children.

Database inspection confirmed 515 destinations: 508 unverified and seven review_required. Review IDs/names: 156/227 Kulekhani Dam, 199/288 Bhimsen Temple, 484 Jauljibi, Dharchula, 485 Kali River, 486 Om Parbat. Catalog browsing retains review records with their statuses; this is not a recommendation inference endpoint. No record is promoted to verified. OpeningHour and DestinationTag tables may be empty because Phase 8 did not populate them. Upstream evidence completeness and readiness validation remain limitations; API reads do not repair imports.

Tests from repository root: `.\.venv\Scripts\python.exe -m unittest discover -s tests`. Backend: `cd backend; ..\.venv\Scripts\python.exe manage.py test --noinput`. Results: 88 existing tests and nine backend tests passed; system and migration checks passed.
