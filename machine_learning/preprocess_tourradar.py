import csv
import re
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    BASE_DIR / "datasets/raw/nepal_trekking_tourradar_raw.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "datasets/processed/nepal_trekking_tourradar_cleaned.csv"
)

PREFIX = "ao-serp-tour-card__"

FIELDS = {
    "source_url": PREFIX + "hero-image-container href",
    "trek_name": PREFIX + "title-link",
    "category": PREFIX + "tags-item",
    "agency": PREFIX + "values-link 5",
    "agency_url": PREFIX + "values-link href 4",
    "duration_days": PREFIX + "values-content",
    "price_usd": PREFIX + "detail-value",
    "original_price_usd": PREFIX + "detail-title--crossed-out",
    "discount_percent": PREFIX + "discount-pill",
    "rating": "scout-component-rating__score",
    "review_count": "scout-component-rating__count",
    "start_end_location_raw": PREFIX + "values-content 8",
    "price_basis_raw": PREFIX + "accommodation-type-text",
    "flight_tag_raw": "js-ao-serp-tour-tags__tag",
}


def parse(value, pattern, cast=float):

    if not value:
        return ""

    match = re.fullmatch(pattern, value.strip())

    if not match:
        raise ValueError(f"Unexpected format: {value!r}")

    return cast(match.group(1).replace(",", ""))


def clean_dataset():

    print("=" * 60)
    print("GANTAVYA360 - TOURRADAR DATA PREPROCESSING")
    print("=" * 60)

    with INPUT_PATH.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        missing = set(FIELDS.values()) - set(
            reader.fieldnames or []
        )

        if missing:
            raise ValueError(
                f"Missing columns: {sorted(missing)}"
            )

        raw = list(reader)

    groups = {}
    counts = Counter()

    for row in raw:

        item = {
            key: (row[value] or "").strip()
            for key, value in FIELDS.items()
        }

        match = re.fullmatch(
            r"https://www\.tourradar\.com/t/(\d+)/?",
            item["source_url"]
        )

        if not match:
            raise ValueError(
                f"Invalid URL: {item['source_url']}"
            )

        tour_id = match.group(1)

        item["source_url"] = (
            f"https://www.tourradar.com/t/{tour_id}"
        )

        item["duration_days"] = parse(
            item["duration_days"],
            r"(\d+) days?",
            int
        )

        for key in (
            "price_usd",
            "original_price_usd"
        ):

            item[key] = parse(
                item[key],
                r"\$([\d,]+(?:\.\d+)?)"
            )

        item["discount_percent"] = parse(
            item["discount_percent"],
            r"(\d+)% off",
            int
        )

        item["rating"] = parse(
            item["rating"],
            r"(\d+(?:\.\d+)?)"
        )

        item["review_count"] = parse(
            item["review_count"],
            r"\(([\d,]+) reviews?\)",
            int
        )

        if (
            not item["trek_name"]
            or not item["agency"]
            or not item["duration_days"]
            or not item["price_usd"]
        ):

            raise ValueError(
                f"Missing required field: {tour_id}"
            )

        if (
            item["duration_days"] <= 0
            or item["price_usd"] <= 0
            or item["rating"] == ""
            or not 0 <= item["rating"] <= 5
        ):

            raise ValueError(
                f"Invalid value: {tour_id}"
            )

        if tour_id in groups and item != groups[tour_id]:

            raise ValueError(
                f"Conflicting duplicate: {tour_id}"
            )

        groups[tour_id] = item
        counts[tour_id] += 1

    cleaned = []

    for tour_id, item in groups.items():

        cleaned.append({

            "tour_id": tour_id,

            **item,

            "source_repeat_count": counts[tour_id],

            "scope_review_status": (
                "candidate"
                if item["category"] == "Hiking & Trekking"
                else "review_required"
            ),

            "currency_basis":
                "USD inferred from listing screenshot",

            "price_type":
                "advertised_from_price",

            "price_unit":
                "per person; verify individually",

            "max_altitude_m": "",

            "difficulty": "",

            "accommodation": "",

            "best_season": "",

            "reuse_permission": "pending",

            "verification_status": "unverified"
        })

    if not cleaned:
        raise ValueError("No records found.")

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_PATH.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(cleaned[0])
        )

        writer.writeheader()
        writer.writerows(cleaned)

    print("\nRaw rows:", len(raw))

    print("Unique packages:", len(cleaned))

    print(
        "Repeated rows removed:",
        len(raw) - len(cleaned)
    )

    print("\nCategories:")

    categories = Counter(
        row["category"] for row in cleaned
    )

    for category, count in categories.items():

        print(category, ":", count)

    print(
        "\nUnique operators:",
        len({row["agency"] for row in cleaned})
    )

    print(
        "Minimum price:",
        min(row["price_usd"] for row in cleaned)
    )

    print(
        "Maximum price:",
        max(row["price_usd"] for row in cleaned)
    )

    print(
        "Minimum duration:",
        min(row["duration_days"] for row in cleaned)
    )

    print(
        "Maximum duration:",
        max(row["duration_days"] for row in cleaned)
    )

    print("\nSaved:", OUTPUT_PATH)

    print("\nAcademic reuse permission pending.")
    print("Dataset prepared for quality review only.")

    print("\n" + "=" * 60)
    print("TOURRADAR PREPROCESSING COMPLETED")
    print("=" * 60)


if __name__ == "__main__":

    clean_dataset()