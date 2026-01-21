#!/usr/bin/env python3
"""
Run V0 comparison only for the first 5 ready properties.

This is a lightweight driver for focused testing:
- Uses existing extracted data in Content_Extraction
- Does NOT trigger scraping or extraction
- Delegates actual comparison + sheet writing to V0PropertyComparison
"""

import os
import sys

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Default to DEV spreadsheet for development/testing
if not os.getenv("SPREADSHEET_NAME"):
    os.environ["SPREADSHEET_NAME"] = "Property_Comparison_Data_DEV"

from src.sheets_manager import SheetsManager  # type: ignore
from v0_property_comparison import V0PropertyComparison  # type: ignore
from src.utils.logger import setup_logger  # type: ignore


logger = setup_logger("V0First5")


def run_v0_for_first_n(max_properties: int = 5):
    """Run V0 comparison for the first N ready properties."""
    logger.info("\n" + "=" * 80)
    logger.info(f"V0 COMPARISON FOR FIRST {max_properties} READY PROPERTIES")
    logger.info("=" * 80)

    sheets = SheetsManager()

    # 1) Find ready properties from Input_Properties (same readiness logic as compare_all_properties)
    input_df = sheets.read_sheet("Input_Properties")
    if input_df is None or len(input_df) == 0:
        logger.error("Input_Properties sheet is empty or missing")
        return

    status_series = input_df["Status"].fillna("").astype(str).str.upper().str.strip()
    ready_mask = status_series.isin(["DONE", "SCRAPED", "EXTRACTED"])
    scraped_df = input_df[ready_mask]

    if len(scraped_df) == 0:
        logger.error("No ready properties found with Status in [DONE, SCRAPED, EXTRACTED]")
        return

    # Take only the first N properties (by sheet order)
    scraped_df = scraped_df.head(max_properties)
    logger.info(f"Selected {len(scraped_df)} properties for focused V0 comparison")

    # Build property_links dict for these properties
    property_links = {}
    for _, row in scraped_df.iterrows():
        pid = row["Property_ID"]
        property_links[pid] = row.get("Amber_URL", "")

    # 2) Discover available competitors from Content_Extraction
    content_df = sheets.read_sheet("Content_Extraction")
    if content_df is None or len(content_df) == 0:
        logger.error("Content_Extraction sheet is empty; run extraction first")
        return

    all_platforms = content_df["Platform"].unique().tolist() if "Platform" in content_df.columns else []
    competitors = [p for p in all_platforms if str(p).lower() != "amber"]

    if not competitors:
        logger.error("No competitor platforms found in Content_Extraction")
        return

    logger.info(f"Found competitors for comparison: {competitors}")

    comparator = V0PropertyComparison()

    # 3) Compare each selected property against each competitor and write to sheets
    for competitor in competitors:
        logger.info("\n" + "-" * 60)
        logger.info(f"Comparing against {competitor.upper()} for first {len(scraped_df)} properties")
        logger.info("-" * 60)

        comparisons = []

        for _, row in scraped_df.iterrows():
            property_id = row["Property_ID"]

            # Ensure this property actually has data for this competitor in Content_Extraction
            prop_content = content_df[content_df["Property_ID"] == property_id]
            has_comp_data = len(prop_content[prop_content["Platform"] == competitor]) > 0

            if not has_comp_data:
                logger.info(f"  Skipping {property_id} - no {competitor} data in Content_Extraction")
                continue

            logger.info(f"  Comparing {property_id} vs {competitor}...")
            comparison = comparator.compare_property(property_id, competitor)
            if "error" not in comparison:
                comparisons.append(comparison)

        if comparisons:
            logger.info(f"\n✅ Compared {len(comparisons)} properties against {competitor}")
            comparator.write_comparison_to_sheets(comparisons, property_links, competitor)
        else:
            logger.info(f"\nℹ️ No successful comparisons for competitor {competitor}")


if __name__ == "__main__":
    # Default: 5 properties as per current testing plan
    run_v0_for_first_n(max_properties=5)

