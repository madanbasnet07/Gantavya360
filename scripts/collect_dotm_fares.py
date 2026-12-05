from pathlib import Path
from datetime import datetime, timezone
from io import StringIO

import json
import pandas as pd

from playwright.sync_api import sync_playwright


# ==========================================================
# CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

OUTPUT_DIR = BASE_DIR / "datasets" / "raw"

URL = "https://dotm.gov.np/pages/find-rental-rates/"

OUTPUT_PATH = (
    OUTPUT_DIR / "nepal_passenger_bus_fares_dotm_raw.csv"
)

METADATA_PATH = (
    OUTPUT_DIR / "dotm_passenger_bus_metadata.json"
)

PARTIAL_PATH = (
    OUTPUT_DIR / "nepal_passenger_bus_fares_dotm_partial.csv"
)

ROWS_PER_PAGE = 100
MAX_PAGES = 100

EXPECTED_COLUMNS = [
    "ID",
    "Origin",
    "Destination",
    "Route Details",
    "Distance",
    "Prev. Fare",
    "Normal Fare",
    "Deluxe",
    "Super Deluxe"
]


# ==========================================================
# EXTRACT PASSENGER BUS TABLE
# ==========================================================

def get_passenger_table(page):

    tables = pd.read_html(
        StringIO(page.content())
    )

    for df in tables:

        df.columns = [
            str(column).strip()
            for column in df.columns
        ]

        if all(
            column in df.columns
            for column in EXPECTED_COLUMNS
        ):

            df = df[EXPECTED_COLUMNS].copy()

            ids = pd.to_numeric(
                df["ID"],
                errors="coerce"
            )

            df = df.loc[ids.notna()].copy()

            df["ID"] = ids.loc[
                ids.notna()
            ].astype(int)

            return df.reset_index(drop=True)

    raise RuntimeError(
        "Passenger bus table not found."
    )


# ==========================================================
# WAIT FOR INITIAL DATA
# ==========================================================

def wait_for_records(page):

    page.wait_for_function(
        r"""
        () => Array.from(
            document.querySelectorAll("table tbody tr")
        ).some(row => {

            const cell = row.querySelector("td");

            return cell &&
                /^\d+$/.test(cell.innerText.trim());

        })
        """,
        timeout=120000
    )


# ==========================================================
# FIND PAGINATION BUTTON
# ==========================================================

def find_next_button(page):

    candidates = page.get_by_text(
        "Next",
        exact=True
    )

    visible_buttons = []

    for index in range(candidates.count()):

        button = candidates.nth(index)

        if button.is_visible():

            visible_buttons.append(button)

    if len(visible_buttons) > 1:

        raise RuntimeError(
            "Multiple visible Next buttons found."
        )

    if not visible_buttons:

        return None

    return visible_buttons[0]


# ==========================================================
# CHECK WHETHER BUTTON IS DISABLED
# ==========================================================

def button_disabled(button):

    return button.evaluate(
        """
        element =>

            element.disabled === true ||

            element.hasAttribute("disabled") ||

            element.getAttribute("aria-disabled") === "true" ||

            element.classList.contains("disabled")
        """
    )


# ==========================================================
# WAIT FOR NEXT PAGE
# ==========================================================

def wait_for_next_page(page, previous_ids):

    for attempt in range(60):

        page.wait_for_timeout(500)

        try:

            df = get_passenger_table(page)

        except (ValueError, RuntimeError):

            continue

        if df.empty:

            continue

        current_ids = df["ID"].tolist()

        if current_ids != previous_ids:

            return df

    raise RuntimeError(
        "Passenger bus table did not change after pagination."
    )


# ==========================================================
# MAIN DATA COLLECTION
# ==========================================================

def collect_fares():

    print("=" * 65)
    print("GANTAVYA360 - DOTM FARE COLLECTION V4")
    print("=" * 65)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    collected_tables = []
    seen_ids = set()
    last_page_reached = False

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        page = browser.new_page()

        try:

            print("\nOpening DoTM website...")

            page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=90000
            )

            print("Waiting for fare records...")

            wait_for_records(page)

            print("Fare records detected.")

            # Keep all categories available.
            # Identify passenger data by its columns.

            print("\nSetting 100 rows per page...")

            page.locator(
                "#rowsPerPage"
            ).select_option(
                label=str(ROWS_PER_PAGE)
            )

            page.wait_for_timeout(3000)

            current_df = get_passenger_table(page)

            if len(current_df) != ROWS_PER_PAGE:

                raise RuntimeError(
                    "Expected 100 records on the first page, "
                    f"but received {len(current_df)}."
                )

            print("Rows per page:", ROWS_PER_PAGE)


            # ==============================================
            # COLLECT ALL PASSENGER PAGES
            # ==============================================

            for page_number in range(
                1, MAX_PAGES + 1
            ):

                df = current_df.copy()

                if df.empty:

                    raise RuntimeError(
                        "Empty passenger bus table."
                    )

                current_ids = set(
                    df["ID"].tolist()
                )

                if len(current_ids) != len(df):

                    raise RuntimeError(
                        "Duplicate IDs found within page."
                    )

                if seen_ids.intersection(current_ids):

                    raise RuntimeError(
                        "Repeated IDs found across pages."
                    )

                seen_ids.update(current_ids)

                collected_tables.append(df)

                print("\n" + "-" * 65)

                print("Page:", page_number)

                print("Records collected:", len(df))

                print("First ID:", df["ID"].iloc[0])

                print("Last ID:", df["ID"].iloc[-1])

                print("Running total:", len(seen_ids))

                next_button = find_next_button(page)

                if next_button is None:

                    if len(df) < ROWS_PER_PAGE:

                        last_page_reached = True

                        print("\nFinal short page reached.")

                        break

                    print("\nAvailable pagination buttons:")

                    buttons = page.locator(
                        "button.page-btn"
                    )

                    for index in range(buttons.count()):

                        button = buttons.nth(index)

                        print(
                            button.text_content(),
                            "Visible:",
                            button.is_visible()
                        )

                    raise RuntimeError(
                        "Next button missing on a full page."
                    )

                if button_disabled(next_button):

                    last_page_reached = True

                    print("\nLast page reached.")

                    break

                if page_number == MAX_PAGES:

                    raise RuntimeError(
                        "Maximum page safety limit reached."
                    )

                previous_ids = df["ID"].tolist()

                print("Opening next page...")

                next_button.click(timeout=15000)

                current_df = wait_for_next_page(
                    page,
                    previous_ids
                )


            # ==============================================
            # VALIDATE COMPLETE DATASET
            # ==============================================

            if not last_page_reached:

                raise RuntimeError(
                    "Last page could not be confirmed."
                )

            final_df = pd.concat(
                collected_tables,
                ignore_index=True
            )

            final_df = final_df.sort_values(
                "ID"
            ).reset_index(drop=True)

            duplicate_ids = int(
                final_df["ID"].duplicated().sum()
            )

            if duplicate_ids > 0:

                raise RuntimeError(
                    "Duplicate route IDs detected."
                )

            missing_ids = sorted(
                set(
                    range(
                        int(final_df["ID"].min()),
                        int(final_df["ID"].max()) + 1
                    )
                ) - set(final_df["ID"])
            )

            print("\n" + "=" * 65)
            print("DATA VALIDATION")
            print("=" * 65)

            print("Total records:", len(final_df))

            print(
                "Total pages:",
                len(collected_tables)
            )

            print(
                "Duplicate IDs:",
                duplicate_ids
            )

            print(
                "Missing IDs within range:",
                missing_ids
            )

            print(
                "Unique origins:",
                final_df["Origin"].nunique()
            )

            print(
                "Unique destinations:",
                final_df["Destination"].nunique()
            )

            print("\nMissing values:")

            print(
                final_df.isna().sum().to_string()
            )

            print("\nFirst five records:")

            print(
                final_df.head().to_string(index=False)
            )

            print("\nLast five records:")

            print(
                final_df.tail().to_string(index=False)
            )


            # ==============================================
            # SAVE COMPLETE DATASET
            # ==============================================

            final_df.to_csv(
                OUTPUT_PATH,
                index=False,
                encoding="utf-8-sig"
            )

            metadata = {

                "publisher":
                    "Department of Transport Management, Nepal",

                "source_url": URL,

                "collected_at": datetime.now(
                    timezone.utc
                ).isoformat(),

                "category": "Passenger Bus",

                "currency": "NPR",

                "collection_method":
                    "Playwright browser pagination",

                "total_records": len(final_df),

                "pages_collected": len(collected_tables),

                "duplicate_ids": duplicate_ids,

                "missing_ids_within_range": missing_ids,

                "last_page_reached": last_page_reached,

                "independent_total_verified": False,

                "fare_effective_date": None,

                "filename": OUTPUT_PATH.name

            }

            METADATA_PATH.write_text(
                json.dumps(
                    metadata,
                    indent=4,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            print("\nDataset saved to:")

            print(OUTPUT_PATH)

            print("\nMetadata saved to:")

            print(METADATA_PATH)

            print("\n" + "=" * 65)

            print("DOTM FARE COLLECTION COMPLETED")

            print("=" * 65)


        # ==============================================
        # PRESERVE PARTIAL DATA IF AN ERROR OCCURS
        # ==============================================

        except Exception as error:

            print("\nCOLLECTION ERROR:")

            print(error)

            if collected_tables:

                partial_df = pd.concat(
                    collected_tables,
                    ignore_index=True
                )

                partial_df.to_csv(
                    PARTIAL_PATH,
                    index=False,
                    encoding="utf-8-sig"
                )

                print("\nPartial records saved:")

                print(len(partial_df))

                print(PARTIAL_PATH)

            screenshot_path = (
                OUTPUT_DIR / "dotm_collection_error.png"
            )

            try:

                page.screenshot(
                    path=str(screenshot_path),
                    full_page=True
                )

                print("\nDiagnostic screenshot saved:")

                print(screenshot_path)

            except Exception:

                print("Could not save diagnostic screenshot.")

            raise SystemExit(1)

        finally:

            browser.close()


if __name__ == "__main__":

    collect_fares()