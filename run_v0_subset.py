#!/usr/bin/env python3
"""
Run V0 comparison for a small subset of properties only.

Usage:
  python3 run_v0_subset.py P003 P004

This:
- Uses existing extracted data in Content_Extraction
- Compares Amber vs all available competitors for the given properties
- Writes results into the appropriate V0 sheets
"""

import os
import sys
from typing import List, Dict, Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if not os.getenv("SPREADSHEET_NAME"):
    os.environ["SPREADSHEET_NAME"] = "Property_Comparison_Data_DEV"

from v0_property_comparison import V0PropertyComparison  # type: ignore
from src.sheets_manager import SheetsManager  # type: ignore
from src.utils.logger import setup_logger  # type: ignore


logger = setup_logger("V0Subset")


def run_v0_subset(property_ids: List[str]) -> None:
    property_ids = [pid.strip() for pid in property_ids if pid.strip()]
    if not property_ids:
        print("No Property_IDs provided.")
        return

    sheets = SheetsManager()
    comparator = V0PropertyComparison()

    logger.info("\n" + "=" * 80)
    logger.info(f"V0 COMPARISON SUBSET")
    logger.info("=" * 80)
    logger.info(f"Properties: {property_ids}")

    # Build property_links for these IDs (Amber URL)
    input_df = sheets.read_sheet("Input_Properties")
    if input_df is None or len(input_df) == 0:
        logger.error("Input_Properties sheet is empty or missing")
        return

    property_links: Dict[str, str] = {}
    existing_ids = set(input_df["Property_ID"].astype(str).tolist())
    missing = [pid for pid in property_ids if pid not in existing_ids]
    if missing:
        logger.warning(f"These Property_IDs are not in Input_Properties: {missing}")

    for _, row in input_df.iterrows():
        pid = str(row.get("Property_ID", "")).strip()
        if pid in property_ids:
            property_links[pid] = row.get("Amber_URL", "")

    # Determine available competitors from Content_Extraction
    content_df = sheets.read_sheet("Content_Extraction")
    if content_df is None or len(content_df) == 0:
        logger.error("Content_Extraction sheet is empty; run extraction first")
        return

    all_platforms = content_df["Platform"].astype(str).str.lower().unique().tolist()
    competitors = [p for p in all_platforms if p != "amber"]
    if not competitors:
        logger.error("No competitor platforms found in Content_Extraction")
        return

    logger.info(f"Competitors found: {competitors}")

    # For each competitor, compare only the requested properties that have data
    for competitor in competitors:
        logger.info("\n" + "-" * 60)
        logger.info(f"Comparing subset against {competitor.upper()}")
        logger.info("-" * 60)

        comparisons: List[Dict[str, Any]] = []

        for pid in property_ids:
            # Check that both Amber and competitor have rows in Content_Extraction
            subset = content_df[content_df["Property_ID"] == pid]
            has_amber = len(subset[subset["Platform"].str.lower() == "amber"]) > 0
            has_comp = len(subset[subset["Platform"].str.lower() == competitor]) > 0
            if not (has_amber and has_comp):
                logger.info(f"  Skipping {pid} - Amber or {competitor} data missing in Content_Extraction")
                continue

            logger.info(f"  Comparing {pid} vs {competitor}...")
            cmp = comparator.compare_property(pid, competitor)
            if "error" not in cmp:
                comparisons.append(cmp)

        if comparisons:
            comparator.write_comparison_to_sheets(comparisons, property_links, competitor)
            logger.info(f"✅ Wrote {len(comparisons)} comparisons for {competitor}")
        else:
            logger.info(f"ℹ️ No successful comparisons for {competitor} in subset")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 run_v0_subset.py P003 [P004 ...]")
        sys.exit(1)
    run_v0_subset(sys.argv[1:])

