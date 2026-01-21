#!/usr/bin/env python3
"""
Run Content Extraction (Step 1) for a small subset of properties only.

Usage:
  python3 run_extraction_subset.py P003
  python3 run_extraction_subset.py P001 P003 P005

This:
- Uses existing Raw_Scraped_Data
- Writes to Content_Extraction
- Does NOT touch other properties
"""

import os
import sys
from typing import List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if not os.getenv("SPREADSHEET_NAME"):
    os.environ["SPREADSHEET_NAME"] = "Property_Comparison_Data_DEV"

from run_extraction_step1 import ContentExtractor  # type: ignore
from src.sheets_manager import SheetsManager  # type: ignore
from src.utils.logger import setup_logger  # type: ignore


logger = setup_logger("ExtractionSubset")


def extract_subset(property_ids: List[str]) -> None:
    property_ids = [pid.strip() for pid in property_ids if pid.strip()]
    if not property_ids:
        print("No Property_IDs provided.")
        return

    logger.info("\n" + "=" * 80)
    logger.info(f"CONTENT EXTRACTION SUBSET (NO SCORING)")
    logger.info("=" * 80)
    logger.info(f"Properties: {property_ids}")

    sheets = SheetsManager()
    extractor = ContentExtractor(use_ai_validation=os.getenv("USE_AI_VALIDATION", "true").lower() == "true")

    input_df = sheets.read_sheet("Input_Properties")
    if input_df is None or len(input_df) == 0:
        logger.error("Input_Properties sheet is empty or missing")
        return

    # Filter to provided IDs that actually exist
    existing_ids = set(input_df["Property_ID"].astype(str).tolist())
    missing = [pid for pid in property_ids if pid not in existing_ids]
    if missing:
        logger.warning(f"These Property_IDs are not in Input_Properties: {missing}")

    to_process = [pid for pid in property_ids if pid in existing_ids]
    if not to_process:
        logger.error("None of the requested Property_IDs exist in Input_Properties")
        return

    stats = {"total": len(to_process), "success": 0, "failed": 0}

    import time

    for idx, pid in enumerate(to_process):
        try:
            if idx > 0:
                time.sleep(1)
            logger.info("\n" + "-" * 80)
            logger.info(f"Extracting subset property: {pid}")
            ok = extractor.extract_property_content(pid)
            if ok:
                stats["success"] += 1
            else:
                stats["failed"] += 1
        except Exception as e:
            logger.error(f"Error extracting {pid}: {e}")
            stats["failed"] += 1

    logger.info("\n" + "=" * 80)
    logger.info("CONTENT EXTRACTION SUBSET - Complete")
    logger.info("=" * 80)
    logger.info(f"Total: {stats['total']}")
    logger.info(f"✅ Success: {stats['success']}")
    logger.info(f"❌ Failed: {stats['failed']}")
    logger.info("=" * 80)


if __name__ == "__main__":
    # CLI args: list of property_ids
    if len(sys.argv) < 2:
        print("Usage: python3 run_extraction_subset.py P003 [P005 ...]")
        sys.exit(1)
    extract_subset(sys.argv[1:])

